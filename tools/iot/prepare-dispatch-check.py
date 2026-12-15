#!/usr/bin/env python3
"""Extract actual RC dispatch; injected mailbox/backend do not prove IPC."""
import argparse
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('server',type=Path)
p.add_argument('output',type=Path)
a=p.parse_args()
source=a.server.read_text(encoding='utf-8')
anchor='int wr_iot_rc_dispatch(void)'
if source.count(anchor)!=1:
    raise SystemExit('RC dispatch missing or duplicated')
function=source[source.index('static struct {'):].strip()
shutdown=(Path(__file__).with_name('rc-shutdown-admission.h')).read_text(encoding='utf-8')
records=Path(__file__).with_name('control-record.h').read_text()
declarations=records[records.index('enum wr_iot_result_state {'):records.index('struct wr_iot_control_request {')]
channel=Path(__file__).with_name('control-channel.h').read_text()
hook_start=channel.index('struct wr_iot_save_backend_hooks {')
hooks=channel[hook_start:channel.index('};',hook_start)+2]
a.output.write_text(r'''#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#include <syslog.h>
#include <unistd.h>
'''+shutdown+r'''
struct wr_iot_rc_shutdown_admission wr_iot_rc_shutdown;
#define WR_IOT_CONTROL_DIRECTORY "fixture"
'''+declarations+r'''
struct wr_iot_request {int enabled;};
struct wr_iot_control_request {char id[33];unsigned long long created;struct wr_iot_request request;enum wr_iot_operation operation;};
struct wr_iot_control_result {char id[33];enum wr_iot_result_state state;unsigned long long created,observed;};
'''+hooks+r'''
struct wr_iot_mailbox {int open;};
static struct wr_iot_control_request queued;
static struct wr_iot_control_result result;
static int opens,locked,claim=1,executions,finishes,fail_open,emit_shutdown;
static volatile sig_atomic_t shutdown_delivered;
static int expected_shutdown,fail_finish,continuations,applied_route_ready,applied_route_calls;
static enum wr_iot_result_state outcome;
static unsigned long long now=20;
static void shutdown_test(int sig){
 assert(sig==expected_shutdown);
 if(wr_iot_rc_shutdown_note(sig))return;
 shutdown_delivered++;
}
static unsigned long long wr_iot_control_now(void){return now;}
static void wr_iot_mailbox_init(struct wr_iot_mailbox *m){m->open=0;}
static int wr_iot_mailbox_open(struct wr_iot_mailbox *m,const char *path,int create){
 assert(!m->open&&!locked&&!create&&!strcmp(path,"fixture"));
 if(++opens==fail_open)return 0;
 m->open=locked=1;return 1;
}
static void wr_iot_mailbox_close(struct wr_iot_mailbox *m){assert(m->open&&locked);m->open=locked=0;}
static int wr_iot_mailbox_claim(struct wr_iot_mailbox *m,unsigned long long time,struct wr_iot_control_request *out){
 assert(m->open&&locked&&time==now);if(!claim)return 0;
 *out=queued;return 1;
}
static int wr_iot_mailbox_result(struct wr_iot_mailbox *m,struct wr_iot_control_result *out){
 assert(m->open&&locked);*out=result;return 1;
}
static int wr_iot_mailbox_finish(struct wr_iot_mailbox *m,const char *id,enum wr_iot_result_state state,unsigned long long time){
 assert(m->open&&locked&&time==now&&!strcmp(id,queued.id));
 if(fail_finish)return 0;
 result.state=state;finishes++;return 1;
}
static int wr_iot_mailbox_finish_continued(struct wr_iot_mailbox *m,const char *id,
 unsigned long long created,pid_t owner,enum wr_iot_result_state state,unsigned long long time){
 assert(created==queued.created&&owner==getpid());
 return wr_iot_mailbox_finish(m,id,state,time);
}
static enum wr_iot_result_state wr_iot_activation_execute(const struct wr_iot_control_request *request){
 assert(!locked&&!strcmp(request->id,queued.id)&&request->created==queued.created);
 assert(request->request.enabled==queued.request.enabled);executions++;
 if(emit_shutdown){
  int sig=emit_shutdown;
  emit_shutdown=0;
  assert(raise(sig)==0);
#ifdef SIGPWR
  if(sig==SIGPWR){
   assert(shutdown_delivered==1&&!wr_iot_rc_shutdown.pending);
  }else
#endif
   assert(!shutdown_delivered&&wr_iot_rc_shutdown.pending==sig);
  assert(signal(sig,shutdown_test)!=SIG_ERR);
 }
 return outcome;
}
static enum wr_iot_result_state wr_iot_activation_continue(const char *id,unsigned long long created){assert(id&&created);continuations++;return outcome;}
/* Queue-only backend boundary. The actual backend/normal/physical composition
 * separately proves radio-route arming; this actor only controls publication. */
static int wr_iot_rc_backend_applied_route(const char *id,unsigned long long created){
 assert(!locked&&wr_iot_rc_shutdown.active==1&&id&&
        !strcmp(id,queued.id)&&created==queued.created);
 applied_route_calls++;return applied_route_ready;
}
/* Configuration is exercised by the actual shared-server composition. */
static enum wr_iot_result_state wr_iot_rc_config_execute(const struct wr_iot_control_request *r)
{(void)r;assert(0);return WR_IOT_RESULT_RECOVERY;}
static enum wr_iot_result_state wr_iot_rc_config_continue(const char *id,unsigned long long created)
{(void)id;(void)created;assert(0);return WR_IOT_RESULT_RECOVERY;}
static int wr_iot_rc_config_terminal_ready(const struct wr_iot_control_result *r)
{(void)r;assert(0);return 0;}
'''+function+r'''
static void reset(void){
 /* Each scenario begins only after its explicit test-only recovery release. */
 assert(!wr_iot_rc_shutdown.active&&!wr_iot_rc_shutdown.pending);
 memset(&wr_iot_continuation,0,sizeof(wr_iot_continuation));
 fail_finish=continuations=0;
 applied_route_ready=1;applied_route_calls=0;
 memset(&queued,0,sizeof(queued));memset(queued.id,'a',32);
 queued.created=10;queued.request.enabled=1;memset(&result,0,sizeof(result));
 memcpy(result.id,queued.id,33);result.created=queued.created;result.state=WR_IOT_RESULT_RUNNING;
 opens=locked=executions=finishes=fail_open=shutdown_delivered=emit_shutdown=0;claim=1;now=20;
 outcome=WR_IOT_RESULT_APPLIED;
}
int main(void){
 int i;
 expected_shutdown=SIGTERM;
 assert(signal(SIGTERM,shutdown_test)!=SIG_ERR);
 reset();emit_shutdown=SIGTERM;
 assert(wr_iot_rc_dispatch()&&executions==1&&finishes==1&&!locked);
 assert(shutdown_delivered==1&&!wr_iot_rc_shutdown.active&&!wr_iot_rc_shutdown.pending);
 assert(result.state==WR_IOT_RESULT_APPLIED);
 for(i=0;i<2;i++){
  assert(signal(SIGTERM,shutdown_test)!=SIG_ERR);
  reset();applied_route_ready=0;emit_shutdown=i?SIGTERM:0;
  assert(wr_iot_rc_dispatch()&&executions==1&&applied_route_calls==1);
  assert(result.state==WR_IOT_RESULT_RECOVERY&&wr_iot_rc_pending());
  assert(wr_iot_continuation.terminal&&wr_iot_continuation.outcome==WR_IOT_RESULT_APPLIED);
  assert(wr_iot_rc_shutdown.active&&!shutdown_delivered);
  assert(wr_iot_rc_continue()&&applied_route_calls==2&&!continuations&&executions==1);
  assert(result.state==WR_IOT_RESULT_RECOVERY&&wr_iot_rc_pending());
  applied_route_ready=1;
  assert(wr_iot_rc_continue()&&applied_route_calls==3&&!continuations&&executions==1);
  assert(result.state==WR_IOT_RESULT_APPLIED&&!wr_iot_rc_pending());
  assert(shutdown_delivered==i&&!wr_iot_rc_shutdown.active&&!wr_iot_rc_shutdown.pending);
 }
#ifdef SIGQUIT
 expected_shutdown=SIGQUIT;
 assert(signal(SIGQUIT,shutdown_test)!=SIG_ERR);
 reset();emit_shutdown=SIGQUIT;
 assert(wr_iot_rc_dispatch()&&executions==1&&finishes==1&&!locked);
 assert(shutdown_delivered==1&&!wr_iot_rc_shutdown.active&&!wr_iot_rc_shutdown.pending);
#endif
#ifdef SIGPWR
 expected_shutdown=SIGPWR;
 assert(signal(SIGPWR,shutdown_test)!=SIG_ERR);
 reset();emit_shutdown=SIGPWR;
 assert(wr_iot_rc_dispatch()&&executions==1&&finishes==1&&!locked);
 assert(shutdown_delivered==1&&!wr_iot_rc_shutdown.active&&!wr_iot_rc_shutdown.pending);
#endif
 reset();outcome=WR_IOT_RESULT_REJECTED;assert(wr_iot_rc_dispatch());
 assert(result.state==WR_IOT_RESULT_REJECTED);
 reset();outcome=WR_IOT_RESULT_QUEUED;assert(wr_iot_rc_dispatch());
 assert(result.state==WR_IOT_RESULT_RECOVERY&&wr_iot_rc_shutdown.active);
 assert(!wr_iot_rc_dispatch()&&executions==1);
 assert(wr_iot_rc_shutdown_end()==0); /* Explicit test-only recovery. */
 expected_shutdown=SIGTERM;
 assert(signal(SIGTERM,shutdown_test)!=SIG_ERR);
 for(i=0;i<3;i++){
  reset();outcome=WR_IOT_RESULT_RECOVERY;emit_shutdown=SIGTERM;
  if(i==1)fail_open=2;
  if(i==2)fail_finish=1;
  assert(wr_iot_rc_dispatch()==(i==0));
  assert(executions==1&&!locked&&!shutdown_delivered);
  assert(wr_iot_rc_shutdown.active&&wr_iot_rc_shutdown.pending==SIGTERM);
  assert(!wr_iot_rc_dispatch()&&executions==1);
  assert(wr_iot_rc_shutdown_end()==SIGTERM); /* Test-only recovery proof. */
 }
 reset();outcome=WR_IOT_RESULT_RECOVERY;
 assert(wr_iot_rc_dispatch()&&executions==1);
 result.created++;assert(!wr_iot_rc_continue()&&!continuations);
 result.created--;result.id[0]='b';assert(!wr_iot_rc_continue()&&!continuations);
 result.id[0]='a';outcome=WR_IOT_RESULT_REJECTED;fail_finish=1;
 assert(!wr_iot_rc_continue()&&continuations==1&&wr_iot_rc_shutdown.active);
 /* Publication retry uses cached terminal proof, never executes backend twice. */
 outcome=WR_IOT_RESULT_RECOVERY;fail_finish=0;
 assert(wr_iot_rc_continue()&&continuations==1&&executions==1);
 assert(result.state==WR_IOT_RESULT_REJECTED&&!wr_iot_rc_shutdown.active);
 assert(!wr_iot_rc_continue()&&continuations==1);
 for(i=0;i<2;i++){
  assert(signal(SIGTERM,shutdown_test)!=SIG_ERR);
  reset();outcome=i?WR_IOT_RESULT_REJECTED:WR_IOT_RESULT_APPLIED;
  fail_finish=1;emit_shutdown=SIGTERM;
  assert(!wr_iot_rc_dispatch()&&executions==1&&wr_iot_rc_pending());
  assert(wr_iot_rc_shutdown.pending==SIGTERM&&!shutdown_delivered);
  fail_finish=0;outcome=WR_IOT_RESULT_RECOVERY;
  assert(wr_iot_rc_continue()&&!continuations&&executions==1&&!wr_iot_rc_pending());
  assert(result.state==(i?WR_IOT_RESULT_REJECTED:WR_IOT_RESULT_APPLIED)&&shutdown_delivered==1);
 }
 for(i=1;i<=2;i++){
  reset();fail_open=i;assert(!wr_iot_rc_dispatch()&&!finishes&&!locked);
  assert(executions==(i==2));
  if(i==2){
   assert(wr_iot_rc_pending()&&wr_iot_continuation.terminal);
   fail_open=0;outcome=WR_IOT_RESULT_RECOVERY;
   assert(wr_iot_rc_continue()&&!wr_iot_rc_pending()&&!continuations&&executions==1);
  }
 }
 reset();now=0;assert(!wr_iot_rc_dispatch()&&!opens&&!executions);
 reset();claim=0;assert(!wr_iot_rc_dispatch()&&!executions&&!finishes&&!locked);
 reset();claim=0;result.state=WR_IOT_RESULT_APPLIED;
 assert(wr_iot_rc_dispatch()&&!executions&&finishes==1&&!locked);
 assert(!shutdown_delivered&&!wr_iot_rc_shutdown.active&&!wr_iot_rc_shutdown.pending);
 puts("PASS actual RC dispatch: available shutdown signal paths, transaction envelope, uncertain recovery and no replay; injected IPC");
 return 0;
}
''',encoding='utf-8')
print('Prepared actual RC dispatch fixture with injected IPC and activation')
