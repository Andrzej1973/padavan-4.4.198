#define _GNU_SOURCE
#include <string.h>
#include <time.h>
#include <syslog.h>
#include "precreated-entropy.h"
#include "restart-scheduler.h"
#include "restart-resume.h"
#include "rc-shutdown-admission.h"
static struct wr_iot_restart_resume resume;
static uint64_t resume_ticket;
int wr_iot_restart_scheduler_begin(const unsigned char *id,unsigned long long created)
{
 struct wr_iot_rc_physical_intent intent={0};
 if(resume.owner||!id||!created||!wr_iot_rc_shutdown.active||wr_iot_rc_shutdown.pending||
    !wr_iot_rc_physical_restart_ready(&intent)||!intent.restart||!intent.radio_on)return 0;
 uint64_t ticket=wr_iot_rc_physical_restart_ticket();
 int started=wr_iot_restart_resume_begin(&resume,id,created);
 if(resume.owner)resume_ticket=ticket;
 return started;
}
int wr_iot_restart_scheduler_begin_fresh(void)
{
 struct wr_iot_rc_physical_intent intent={0};struct timespec now;
 unsigned char bytes[32]={0};unsigned i;unsigned nonzero=0;int result=0;
 if(resume.owner||!wr_iot_rc_shutdown.active||wr_iot_rc_shutdown.pending||
    !wr_iot_rc_physical_restart_ready(&intent)||!intent.restart||!intent.radio_on)return 0;
 if(clock_gettime(CLOCK_MONOTONIC,&now)||now.tv_sec<=0||
    wr_iot_precreated_entropy(NULL,bytes,sizeof(bytes))!=(int)sizeof(bytes))goto done;
 for(i=0;i<16;i++)nonzero|=bytes[i];
 if(!nonzero)goto done;
 result=wr_iot_restart_scheduler_begin(bytes,(unsigned long long)now.tv_sec);
 done:{volatile unsigned char*p=bytes;for(i=0;i<sizeof(bytes);i++)p[i]=0;}
 return result;
}
int wr_iot_restart_scheduler_pending(void)
{
 struct wr_iot_rc_physical_intent intent={0};
 /* Terminal owners remain scheduled until explicit retirement succeeds. */
 if(resume.owner){
  /* A released terminal has no live fence to drain. Do not starve the routed
   * shutdown consumer when a signal wins before retirement. */
  if(resume.phase==WR_RESUME_WAN&&resume.restore.phase==WR_RESTORE_FINISHED&&
     wr_iot_rc_shutdown.normal_route_requested&&!wr_iot_rc_shutdown.active&&
     !resume.busy&&!resume.restore.busy&&!resume.terminal.guard&&!resume.terminal.busy&&
     !resume.terminal.child&&!resume.terminal.fence.owner&&!resume.terminal.fence.level)return 0;
  if((resume.phase==WR_RESUME_DONE||resume.phase==WR_RESUME_CANCELLED)&&
     (wr_iot_rc_shutdown.pending||wr_iot_rc_shutdown.normal_route_requested||wr_iot_rc_shutdown.replay_signal))return 0;
  return 1;
 }
 /* Hold ordinary continuation across RELEASE -> begin, including entropy
  * refusal. A pending admission signal retains the physical owner here. */
 return wr_iot_rc_shutdown.active&&wr_iot_rc_physical_restart_ready(&intent)&&
        intent.restart&&intent.radio_on;
}
int wr_iot_restart_scheduler_step(void)
{
 sigset_t queued;unsigned char bytes[32];struct timespec now;
 struct wr_iot_control_request off={0};unsigned i;int admitted;
 static const char hex[]="0123456789abcdef";

 /* The outer physical fence masks normal shutdown signals. Observe them
  * without consuming the kernel pending signal or changing its mask. */
 if(wr_iot_rc_shutdown.active&&!sigpending(&queued)){
  if(sigismember(&queued,SIGTERM)==1)(void)wr_iot_rc_shutdown_note(SIGTERM);
#ifdef SIGQUIT
  else if(sigismember(&queued,SIGQUIT)==1)(void)wr_iot_rc_shutdown_note(SIGQUIT);
#endif
 }
 if(!resume.owner){
  if(wr_iot_rc_shutdown.pending){
   struct wr_iot_rc_physical_intent stopped={0};
   if(wr_iot_rc_physical_preresume_cancel())(void)wr_iot_rc_physical_take(&stopped);
  }else (void)wr_iot_restart_scheduler_begin_fresh();
  return 0;
 }
 if(wr_iot_rc_shutdown.pending&&
    ((resume.restore.phase==WR_RESTORE_HANDOFF&&(resume.phase==WR_RESUME_REBIND||resume.phase==WR_RESUME_FINISH))||
     (resume.phase==WR_RESUME_WAN&&resume.restore.phase==WR_RESTORE_FINISHED&&resume.terminal.owner==getpid()))){
  /* Failure retains the owned transaction; never progress ON after shutdown.
   * Generate OFF identity only in process context, before any OFF mutation. */
  if(clock_gettime(CLOCK_MONOTONIC,&now)||now.tv_sec<=0||
     (unsigned long long)now.tv_sec<resume.created||
     wr_iot_precreated_entropy(NULL,bytes,sizeof(bytes))!=(int)sizeof(bytes))return 0;
  for(i=0;i<16;i++){off.id[2*i]=hex[bytes[i]>>4];off.id[2*i+1]=hex[bytes[i]&15];}
  off.created=(unsigned long long)now.tv_sec;
  admitted=wr_iot_restart_resume_shutdown(&resume,&off);
  {volatile unsigned char*p=bytes;for(i=0;i<sizeof(bytes);i++)p[i]=0;}
  if(!admitted)return 0;
 }
 return wr_iot_restart_resume_step(&resume);
}
int wr_iot_restart_scheduler_shutdown(const char *id,unsigned long long created)
{
 struct wr_iot_control_request off={0};
 if(!id||strnlen(id,sizeof(off.id))!=32||!wr_iot_control_id(id)||!created)return 0;
 memcpy(off.id,id,sizeof(off.id));off.created=created;
 return wr_iot_restart_resume_shutdown(&resume,&off);
}
int wr_iot_restart_scheduler_retire_ticket(uint64_t *ticket)
{
 enum wr_iot_restart_resume_phase phase=resume.phase;
 if(ticket)*ticket=0;
 if(!wr_iot_restart_resume_retire(&resume))return WR_RESTART_NOT_RETIRED;
 if(ticket)*ticket=resume_ticket;
 resume_ticket=0;
 if(phase==WR_RESUME_DONE||phase==WR_RESUME_CANCELLED)
  syslog(LOG_NOTICE,"MT7603 RC recovery retirement: restart=%s",
         phase==WR_RESUME_DONE?"completed":"cancelled");
 if(phase==WR_RESUME_DONE)return WR_RESTART_COMPLETED;
 if(phase==WR_RESUME_CANCELLED)return WR_RESTART_CANCELLED;
 return WR_RESTART_SHUTDOWN_HANDOFF;
}

int wr_iot_restart_scheduler_retire(void)
{
 return wr_iot_restart_scheduler_retire_ticket(NULL);
}

int wr_iot_restart_scheduler_prepare(int off_admission)
{
 if((off_admission!=0&&off_admission!=1)||wr_iot_rc_shutdown.active||wr_iot_rc_shutdown.pending)return 0;
 if(!resume.owner)return resume.phase==WR_RESUME_IDLE&&!resume.busy;
 int retired=off_admission?wr_iot_restart_resume_retire_for_off(&resume):wr_iot_restart_resume_retire(&resume);
 if(retired)resume_ticket=0;
 return retired;
}

int wr_iot_restart_scheduler_unowned(void)
{return !resume.owner&&!resume.busy&&resume.phase==WR_RESUME_IDLE;}
