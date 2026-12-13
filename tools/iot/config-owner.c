#include <string.h>
#include <syslog.h>
#include <unistd.h>
#include "config-owner.h"
#include "control-record.h"
#include "rc-shutdown-admission.h"
#include "service-guard.h"

static int identity(const struct wr_iot_config_owner *owner,const char *id,unsigned long long created)
{
 return owner&&owner->owner==getpid()&&owner->self==(uintptr_t)owner&&created&&
  memchr(owner->id,0,sizeof(owner->id))&&id&&wr_iot_control_id(id)&&
  owner->created==created&&!strcmp(owner->id,id);
}
static int held(const struct wr_iot_config_owner *owner)
{
 int fd;
 if(!owner->admitted||owner->token!=1||wr_iot_rc_shutdown.active!=1||
    wr_iot_rc_shutdown.radio_on_owned||wr_iot_rc_shutdown.radio_off_owned)return 0;
 fd=wr_iot_service_guard_dup();return fd>=0&&close(fd)==0;
}
static int begin(struct wr_iot_config_owner *owner,const char *id,
 unsigned long long created,const struct wr_iot_saved_config *config,int admitted,int deleting)
{
 int token,pending;struct wr_iot_config_backend baseline={0};
 const char *reason=NULL;
 if(!owner||!id||!wr_iot_control_id(id))return 0;
 /* Same refusals in the same order as before; only the reason is recorded.
  * The shutdown admission is still taken last and only when all others pass. */
 if(owner->owner||owner->self||owner->token||owner->admitted||owner->phase||
    owner->busy||owner->owns_admission)reason="RAM write owner still holds a previous request";
 else if(owner->store.owner||owner->store.self||owner->store.token||owner->store.phase)
  reason="RAM write store still holds a previous request";
 else if(!created||(!config&&!deleting))reason="RAM write request incomplete";
 else if(wr_iot_rc_shutdown.radio_on_owned)reason="RAM write blocked by radio ON ownership";
 else if(wr_iot_rc_shutdown.radio_off_owned)reason="RAM write blocked by radio OFF ownership";
 else if(admitted?wr_iot_rc_shutdown.active!=1:!wr_iot_rc_shutdown_begin())
  reason="RAM write admission unavailable";
 if(reason){
  syslog(LOG_NOTICE,"IoT configuration %s: %s",id,reason);
  return 0;
 }
 token=wr_iot_service_guard_enter(1);
 if(token!=1)reason="RAM write service guard unavailable";
 else if(!wr_iot_rc_config_backend_capture(&baseline))
  reason="RAM write could not confirm the current activation state";
 else if(deleting&&baseline.kind!=WR_IOT_CONFIG_BACKEND_IDLE&&
     baseline.kind!=WR_IOT_CONFIG_BACKEND_INITIAL_OFF&&
     baseline.kind!=WR_IOT_CONFIG_BACKEND_OFF&&
     baseline.kind!=WR_IOT_CONFIG_BACKEND_REBIND_OFF&&
     baseline.kind!=WR_IOT_CONFIG_BACKEND_ROLLED_BACK)
  reason="RAM delete requires an inactive network";
 if(reason){
  syslog(LOG_NOTICE,"IoT configuration %s: %s",id,reason);
  if(token==1)wr_iot_service_guard_leave(token);
  pending=admitted?0:wr_iot_rc_shutdown_end();
  if(pending)raise(pending);
  return 0;
 }
 /* Initialize at the final address: the nested journal binds its own address
  * and must never be copied from a temporary owner. */
 owner->owner=getpid();owner->self=(uintptr_t)owner;owner->token=token;owner->admitted=1;
 owner->owns_admission=!admitted;
 memcpy(owner->id,id,sizeof(owner->id));owner->created=created;owner->backend=baseline;
 owner->phase=WR_IOT_CONFIG_REJECTED;
 if(deleting?wr_iot_saved_store_begin_delete(&owner->store,id,created):
             wr_iot_saved_store_begin(&owner->store,id,created,config))owner->phase=WR_IOT_CONFIG_WRITING;
 else syslog(LOG_NOTICE,"IoT configuration %s: RAM store refused preparation before SET",id);
 return 1;
}
int wr_iot_config_owner_begin(struct wr_iot_config_owner *owner,const char *id,
 unsigned long long created,const struct wr_iot_saved_config *config)
{return begin(owner,id,created,config,0,0);}
int wr_iot_config_owner_begin_admitted(struct wr_iot_config_owner *owner,const char *id,
 unsigned long long created,const struct wr_iot_saved_config *config)
{return begin(owner,id,created,config,1,0);}
int wr_iot_config_owner_begin_delete_admitted(struct wr_iot_config_owner *owner,
 const char *id,unsigned long long created)
{return begin(owner,id,created,NULL,1,1);}
enum wr_iot_config_phase wr_iot_config_owner_step(struct wr_iot_config_owner *owner,
 const char *id,unsigned long long created,int cancel)
{
 enum wr_iot_saved_store_phase phase;
 const char *reason="backend changed before RAM write";
 if(!identity(owner,id,created)||owner->busy||!held(owner))return WR_IOT_CONFIG_RECOVERY;
 owner->busy=1;
 if(!wr_iot_rc_config_backend_current(&owner->backend))goto recovery;
 if(owner->phase==WR_IOT_CONFIG_REJECTED)goto done;
 if((cancel||wr_iot_rc_shutdown.pending)&&wr_iot_saved_store_cancel(&owner->store)){
  owner->phase=WR_IOT_CONFIG_REJECTED;goto done;
 }
 reason="RAM write cancelled before SET";
 if((cancel||wr_iot_rc_shutdown.pending)&&!owner->store.attempted)goto recovery;
 phase=wr_iot_saved_store_step(&owner->store);
 if(phase==WR_IOT_SAVED_NO_SPACE&&wr_iot_saved_store_cancel(&owner->store)){
  syslog(LOG_NOTICE,"IoT configuration %s: insufficient NVRAM space for RAM write",id);
  owner->phase=WR_IOT_CONFIG_REJECTED;goto done;
 }
 reason="RAM record readback not confirmed";
 if(phase!=WR_IOT_SAVED_RAM_READY)goto recovery;
 reason="backend changed after RAM write";
 if(!wr_iot_rc_config_backend_current(&owner->backend))goto recovery;
 owner->phase=WR_IOT_CONFIG_RAM_READY;goto done;
 recovery:
 if(owner->phase!=WR_IOT_CONFIG_RECOVERY)
  syslog(LOG_NOTICE,"IoT configuration %s: %s (store phase=%d attempted=%d)",
         id,reason,(int)owner->store.phase,owner->store.attempted);
 owner->phase=WR_IOT_CONFIG_RECOVERY;
 done:owner->busy=0;return owner->phase;
}
int wr_iot_config_owner_observed(struct wr_iot_config_owner *owner,const char *id,
 unsigned long long created)
{
 int token,ok=0;
 if(!identity(owner,id,created)||owner->busy)return 0;
 if(owner->phase==WR_IOT_CONFIG_REJECTED)return !owner->admitted||
  (held(owner)&&wr_iot_rc_config_backend_current(&owner->backend));
 if(owner->phase!=WR_IOT_CONFIG_RAM_READY&&owner->phase!=WR_IOT_CONFIG_RAM_COMMITTED)return 0;
 owner->busy=1;
 token=wr_iot_service_guard_enter(1);
 if(token==1){
  if(owner->phase==WR_IOT_CONFIG_RAM_READY)
   ok=held(owner)&&wr_iot_rc_config_backend_current(&owner->backend)&&
      wr_iot_saved_record_current(owner->store.desired);
  else ok=!owner->admitted&&wr_iot_saved_record_current(owner->expected);
 }
 if(token==1)wr_iot_service_guard_leave(token);
 owner->busy=0;return ok;
}
int wr_iot_config_owner_finish(struct wr_iot_config_owner *owner,const char *id,
 unsigned long long created)
{
 int token,pending,owns_admission;
 if(!identity(owner,id,created)||owner->busy||!held(owner))return 0;
 owner->busy=1;
 if(!wr_iot_rc_config_backend_current(&owner->backend))goto done;
 if(owner->phase==WR_IOT_CONFIG_RAM_READY){
  memcpy(owner->expected,owner->store.desired,sizeof(owner->expected));
  if(!wr_iot_saved_store_finish(&owner->store)){
   wr_iot_saved_wipe(owner->expected,sizeof(owner->expected));goto done;
  }
  owner->phase=WR_IOT_CONFIG_RAM_COMMITTED;
 }else if(owner->phase!=WR_IOT_CONFIG_REJECTED||owner->store.owner)goto done;
 token=owner->token;owns_admission=owner->owns_admission;
 owner->token=0;owner->admitted=0;owner->owns_admission=0;
 wr_iot_saved_wipe(&owner->backend,sizeof(owner->backend));
 owner->busy=0;wr_iot_service_guard_leave(token);
 pending=owns_admission?wr_iot_rc_shutdown_end():0;
 if(pending)raise(pending);
 return 1;
 done:owner->busy=0;return 0;
}
int wr_iot_config_owner_retire(struct wr_iot_config_owner *owner)
{
 if(!owner||owner->owner!=getpid()||owner->self!=(uintptr_t)owner||owner->busy||
    owner->admitted||owner->owns_admission||owner->token||owner->store.owner||owner->store.self||
    owner->store.token||owner->store.phase||
    (owner->phase!=WR_IOT_CONFIG_RAM_COMMITTED&&owner->phase!=WR_IOT_CONFIG_REJECTED))return 0;
 wr_iot_saved_wipe(owner,sizeof(*owner));return 1;
}
