#!/usr/bin/env python3
"""Actual runner/admission/stage/snapshot/pre-OPEN rollback; netdev hooks injected."""
from pathlib import Path
import subprocess,sys,tempfile
here=Path(__file__).resolve().parent
prefix=(here/'check-start-rollback-composition.c').read_text().split('int main(void){',1)[0]
body=r'''
#include "start-runner.h"
#include <stdarg.h>
#include <syslog.h>
static char failed_id[33];
static int failed_phase, failure_logs, staging_logs;
static char staging_id[33], staging_cancellation[16];
void capture_network_syslog(int priority,const char *format,...)
{
 if(!strcmp(format,"IoT activation %s: staging failed before OPEN (admission cancellation=%s)")){
  va_list args;
  assert(priority==LOG_NOTICE);
  va_start(args,format);
  snprintf(staging_id,sizeof(staging_id),"%s",va_arg(args,const char *));
  snprintf(staging_cancellation,sizeof(staging_cancellation),"%s",va_arg(args,const char *));
  va_end(args);
  staging_logs++;
  return;
 }
 if(strcmp(format,"IoT activation %s: network preparation failed (phase=%d)"))return;
 assert(priority==LOG_NOTICE);
 va_list args;
 va_start(args,format);
 snprintf(failed_id,sizeof(failed_id),"%s",va_arg(args,const char *));
 failed_phase=va_arg(args,int);
 va_end(args);
 failure_logs++;
}
int wr_iot_start_network_step(struct wr_iot_start_network*n,struct wr_iot_start_admission*a,const struct wr_iot_request*r,const unsigned char*nonce){assert(a->staged&&r->enabled&&nonce);n->phase=WR_IOT_NET_RECOVERY;return 0;}
int wr_iot_open_controller_submit(struct wr_iot_open_controller*s,const char*id,const struct wr_iot_request*r){(void)s;(void)id;(void)r;assert(0);return 0;}
int wr_iot_start_commit_step(struct wr_iot_start_commit*s,struct wr_iot_start_admission*a,const struct wr_iot_start_network*n,const struct wr_iot_open_controller*o,const struct wr_iot_request*r){(void)s;(void)a;(void)n;(void)o;(void)r;assert(0);return 0;}
int wr_iot_start_close_step(struct wr_iot_start_close*c,const struct wr_iot_start_admission*a,const struct wr_iot_open_controller*o){(void)c;(void)a;(void)o;assert(0);return 0;}
int wr_iot_start_closed_rollback_step(struct wr_iot_start_network_rollback*b,struct wr_iot_start_network*n,struct wr_iot_start_admission*a,const struct wr_iot_open_controller*o,struct wr_iot_start_close*c){(void)b;(void)n;(void)a;(void)o;(void)c;assert(0);return 0;}
int wr_iot_precreated_stop_begin(struct wr_iot_precreated_stop*s,const struct wr_iot_driver_attempt*a){(void)s;(void)a;assert(0);return 0;}
int wr_iot_precreated_stop_step(struct wr_iot_precreated_stop*s){(void)s;assert(0);return 0;}
int main(void){
 assert(candidate_read(NULL,"wr_iot_enable"));
 struct wr_iot_control_request input={.id="01010101010101010101010101010101",.created=1,.request={.enabled=1,.ssid="IoT",.password="password123",.gateway="192.168.50.1",.mask="255.255.255.0",.first="192.168.50.20",.last="192.168.50.200"}};
 {
  struct wr_iot_start_runner s={0};
  reset();idle_reads=idle_busy_remaining=0;wr_iot_rc_shutdown.active=1;wr_iot_rc_shutdown.pending=0;
  assert(wr_iot_start_runner_begin(&s,&input,1,1,0));
  wr_iot_rc_shutdown.pending=SIGTERM;
  assert(wr_iot_start_runner_step(&s)==WR_IOT_RESULT_REJECTED);
  assert(staging_logs==1&&!strcmp(staging_id,input.id));
  assert(!strcmp(staging_cancellation,"confirmed"));
  assert(!depth&&!s.admission.snapshot.active&&s.open.phase==WR_IOT_OPEN_IDLE);
 }
 {
  struct wr_iot_start_runner s={0};
  reset();idle_reads=0;wr_iot_rc_shutdown.active=1;wr_iot_rc_shutdown.pending=0;
  assert(wr_iot_start_runner_begin(&s,&input,1,1,0));
  s.admission.snapshot.owner=getpid()+1;
  assert(wr_iot_start_runner_step(&s)==WR_IOT_RESULT_RECOVERY);
  assert(staging_logs==2&&!strcmp(staging_id,input.id));
  assert(!strcmp(staging_cancellation,"unconfirmed"));
  assert(depth==1&&s.admission.snapshot.active&&s.open.phase==WR_IOT_OPEN_IDLE);
  s.admission.snapshot.owner=getpid();
  assert(wr_iot_start_admission_cancel(&s.admission)&&!depth);
 }
 {
  struct wr_iot_start_runner s={0};char baseline[9][128];
  reset();idle_reads=idle_busy_remaining=0;failure_logs=0;
  wr_iot_rc_shutdown.active=1;wr_iot_rc_shutdown.pending=0;
  for(unsigned i=0;i<9;i++)strcpy(baseline[i],values[7+i].value);
  idle_busy_remaining=2;
  assert(wr_iot_start_runner_begin(&s,&input,1,1,0));
  assert(s.phase==WR_IOT_RUN_ADMISSION_RETRY&&idle_reads==1&&depth==0&&!writes);
  for(unsigned i=0;i<WR_IOT_START_ADMISSION_RETRY_TICKS;i++)
   assert(wr_iot_start_runner_step(&s)==WR_IOT_RESULT_RECOVERY);
  assert(s.phase==WR_IOT_RUN_ADMISSION_RETRY&&idle_reads==2&&depth==0&&!writes);
  for(unsigned i=0;i<WR_IOT_START_ADMISSION_RETRY_TICKS;i++)
   assert(wr_iot_start_runner_continue(&s,input.id,input.created)==WR_IOT_RESULT_RECOVERY);
  assert(s.phase==WR_IOT_RUN_STAGE&&idle_reads==4&&depth==1&&s.admission.snapshot.active&&!writes);
  assert(wr_iot_start_runner_continue(&s,input.id,input.created)==WR_IOT_RESULT_RECOVERY);
  assert(s.phase==WR_IOT_RUN_NETWORK&&s.admission.staged&&writes>0&&s.open.phase==WR_IOT_OPEN_IDLE);
  assert(wr_iot_start_runner_continue(&s,input.id,input.created)==WR_IOT_RESULT_RECOVERY);
  assert(failure_logs==1&&s.open.phase==WR_IOT_OPEN_IDLE);
  enum wr_iot_result_state result=WR_IOT_RESULT_RECOVERY;
  for(unsigned i=0;i<20&&result==WR_IOT_RESULT_RECOVERY;i++)
   result=wr_iot_start_runner_continue(&s,input.id,input.created);
  assert(result==WR_IOT_RESULT_REJECTED&&!depth&&!s.admission.snapshot.active&&s.open.phase==WR_IOT_OPEN_IDLE);
  for(unsigned i=0;i<9;i++)assert(!strcmp(baseline[i],values[7+i].value));
 }
 {
  struct wr_iot_start_runner s={0};
  reset();idle_reads=idle_busy_remaining=0;failure_logs=0;
  wr_iot_rc_shutdown.active=1;wr_iot_rc_shutdown.pending=0;
  idle_busy_remaining=WR_IOT_START_ADMISSION_MAX_ATTEMPTS;
  assert(wr_iot_start_runner_begin(&s,&input,1,1,0));
  for(unsigned i=0;i<WR_IOT_START_ADMISSION_MAX_ATTEMPTS*
                        WR_IOT_START_ADMISSION_RETRY_TICKS;i++)
   (void)wr_iot_start_runner_continue(&s,input.id,input.created);
  assert(s.phase==WR_IOT_RUN_REJECTED&&idle_reads==WR_IOT_START_ADMISSION_MAX_ATTEMPTS&&
         idle_busy_remaining==0&&!depth&&!s.admission.snapshot.active&&
         !s.admission.mutation_started&&s.open.phase==WR_IOT_OPEN_IDLE&&!writes);
 }
 for(int failure=0;failure<=16;failure++){
  struct wr_iot_start_runner s={0};reset();idle_reads=0;rollback_dns=0;abort_calls=0;
  wr_iot_rc_shutdown.active=1;wr_iot_rc_shutdown.pending=0;
  char baseline[9][128];for(unsigned i=0;i<9;i++)strcpy(baseline[i],values[7+i].value);
  assert(wr_iot_start_runner_begin(&s,&input,1,1,0)&&depth==1);
  fail_write=failure;assert(wr_iot_start_runner_step(&s)==WR_IOT_RESULT_RECOVERY);
  fail_write=0;
  if(!failure){
   assert(s.phase==WR_IOT_RUN_NETWORK);
   assert(wr_iot_start_runner_step(&s)==WR_IOT_RESULT_RECOVERY);
   assert(failure_logs==1&&!strcmp(failed_id,input.id)&&failed_phase==WR_IOT_NET_BRIDGE);
  }
  wr_iot_rc_shutdown.pending=SIGTERM;
  enum wr_iot_result_state result=WR_IOT_RESULT_RECOVERY;
  for(unsigned i=0;i<20&&result==WR_IOT_RESULT_RECOVERY;i++)result=wr_iot_start_runner_continue(&s,input.id,input.created);
  assert(result==WR_IOT_RESULT_REJECTED&&!depth&&!s.admission.snapshot.active&&s.open.phase==WR_IOT_OPEN_IDLE&&!abort_calls);
  for(unsigned i=0;i<9;i++)assert(!strcmp(baseline[i],values[7+i].value));
  assert(wr_iot_rc_shutdown.pending==SIGTERM);
 }
 for(int phase=WR_IOT_NET_QUARANTINE;phase<=WR_IOT_NET_READY;phase++){
  struct wr_iot_start_runner s={0};
  reset();idle_reads=idle_busy_remaining=0;rollback_dns=0;abort_calls=0;
  wr_iot_rc_shutdown.active=1;wr_iot_rc_shutdown.pending=0;
  failure_logs=0;
  assert(wr_iot_start_runner_begin(&s,&input,1,1,0));
  assert(wr_iot_start_runner_step(&s)==WR_IOT_RESULT_RECOVERY);
  assert(s.phase==WR_IOT_RUN_NETWORK);
  /* Inject the stage being attempted; the sequencer itself is tested separately. */
  s.network.phase=(enum wr_iot_start_network_phase)phase;
  assert(wr_iot_start_runner_step(&s)==WR_IOT_RESULT_RECOVERY);
  assert(s.network.phase==WR_IOT_NET_RECOVERY);
  assert(failure_logs==1&&!strcmp(failed_id,input.id)&&failed_phase==phase);
  enum wr_iot_result_state result=WR_IOT_RESULT_RECOVERY;
  for(unsigned i=0;i<20&&result==WR_IOT_RESULT_RECOVERY;i++)
   result=wr_iot_start_runner_continue(&s,input.id,input.created);
  assert(result==WR_IOT_RESULT_REJECTED&&!depth&&!s.admission.snapshot.active);
 }
 puts("PASS actual startup runner: transient EBUSY admission retried under the same request, bounded retry exhaustion, shutdown cancellation, 16 setter faults and pre-OPEN rollback; no duplicate OPEN or DNS abort");
}
'''
with tempfile.TemporaryDirectory(prefix='iot-runner-compose-') as d:
 subprocess.run([sys.executable,str(here/'prepare-request-stage-check.py'),d],check=True)
 unit=Path(d)/'check.c';unit.write_text(prefix+'\n#include "check-reopen-unused.h"\n'+body);binary=Path(d)/'check'
 runner=Path(d)/'runner.c'
 runner.write_text('#include <syslog.h>\nvoid capture_network_syslog(int,const char*,...);\n#define syslog capture_network_syslog\n#include "start-runner.c"\n')
 units=('start-network-rollback.c','start-admission.c','request-stage.c','request-snapshot.c','disable-services.c','disable-controller.c','profile.c')
 subprocess.run(['gcc','-std=gnu11','-Wall','-Wextra','-Werror','-O2','-fsanitize=address,undefined','-fno-pie','-no-pie','-I'+d,'-I'+str(here),str(unit),str(runner),*[str(here/n) for n in units],'-o',str(binary)],check=True)
 subprocess.run([str(binary)],check=True)
