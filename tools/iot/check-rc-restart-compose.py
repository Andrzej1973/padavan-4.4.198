"""Actual RC ppoll runtime: composed 2.4 GHz restart (owned OFF, then saved ON).

Real rc-runtime.c and radio-off-owner.c; physical OFF, SDK followup, ON entry
and ON owner are actors. Checks the chain order, the band-steering ticket and
exactly one completion report for success, ON refusal, ON cancellation and a
failed OFF. No target/device claim.
"""
from pathlib import Path
import subprocess,tempfile
here=Path(__file__).resolve().parent
ns={'__file__':str(here/'check-rc-radio-off-composition.py')}
exec((here/'check-rc-radio-off-composition.py').read_text().split('prepared_code=(',1)[0],ns)
code=ns['code']
def once(text,old,new):
 assert text.count(old)==1,'anchor changed: '+old[:80]
 return text.replace(old,new,1)
# Drop the OFF-only scenario; this fixture drives its own composed sequence.
start=' struct wr_iot_control_request off={.id="11111111111111111111111111111111",.created=7};\n off_base=physical_steps;'
end=' assert(physical_steps==off_base+1&&policy_reads==2);notification=0;\n'
assert code.count(start)==1 and code.count(end)==1
head,rest=code.split(start,1);_,tail=rest.split(end,1)
code=head+'/* COMPOSE_SCENARIO */\n'+tail
code=('#define USE_WR_BAND_STEERING_PROFILE\n#define WR_IOT_RUNTIME_FIXTURE_EXTERNAL_ON_OWNER\n'
      '#define WR_IOT_RUNTIME_FIXTURE_EXTERNAL_ENTRY\n#define WR_IOT_RUNTIME_FIXTURE_EXTERNAL_TICKET\n')+code
# The followup reaches its final phase directly; a failed OFF is selectable.
code=once(code,'assert(s->owner==getpid()&&followup_begins==1);followup_steps++;s->phase=WR_OFF_FOLLOWUP_NETWORK_PENDING;return s->phase;}','assert(s->owner==getpid()&&followup_begins>=1);followup_steps++;s->phase=WR_OFF_FOLLOWUP_FINAL_PENDING;return s->phase;}')
code=once(code,'int wr_iot_rc_physical_off_failed(const char*i,unsigned long long t){(void)i;(void)t;return 0;}',
 'static int fail_off;\nint wr_iot_rc_physical_off_failed(const char*i,unsigned long long t){(void)i;(void)t;return fail_off&&off_terminal==-1;}')
code=once(code,'physical_pending=0;wr_iot_rc_shutdown.active=0;off_terminal=1;}}','physical_pending=0;wr_iot_rc_shutdown.active=0;off_terminal=fail_off?-1:1;}}')
code=once(code,'assert(!strcmp(i,"11111111111111111111111111111111")&&t==7);return off_terminal;}','assert(strlen(i)==32&&t==7);return off_terminal;}')
code=once(code,'int main(void){',r'''
static unsigned reports,report_ok;static uint64_t report_ticket,ticket_serial=90;
int wr_band_wifi_boot_pending(void){return 0;}
int wr_band_wifi_startup(void){assert(0);return -1;}
uint64_t wr_iot_rc_physical_failed_restart_ticket(void){return 0;}
void wr_band_wifi_restart_finished(uint64_t ticket,int completed){if(!ticket){assert(!completed);return;}reports++;report_ok+=completed;report_ticket=ticket;}
uint64_t wr_iot_rc_physical_restart_ticket_assign(void){assert(physical_pending&&wr_iot_rc_shutdown.active);return ++ticket_serial;}
static int on_owned,on_accept=1,on_entries,on_result,on_retires,on_entry_reload=-1;
enum wr_iot_radio_entry_result wr_iot_radio_on_entry(int on,int reload){
 struct wr_iot_physical_stop_request r={0};
 assert(on==1&&!wr_iot_rc_shutdown.radio_off_owned&&!radio_off_owner.owner&&!radio_off_followup.owner);
 assert(wr_iot_rc_radio_off_receipt(&r)&&r.action==WR_STOP_RELEASE);
 on_entries++;on_entry_reload=reload;
 if(!on_accept)return WR_RADIO_ENTRY_REFUSED;
 on_owned=1;wr_iot_rc_shutdown.radio_on_owned=1;return WR_RADIO_ENTRY_OWNED;
}
int wr_iot_radio_on_off_ready(void){return 0;}
int wr_iot_radio_on_pending(void){return on_owned;}
int wr_iot_radio_on_step(void){assert(on_owned);if(on_result==-1){on_owned=0;wr_iot_rc_shutdown.radio_on_owned=0;}return on_result;}
int wr_iot_radio_on_retire(void){assert(on_owned&&on_result==1);on_retires++;on_owned=0;wr_iot_rc_shutdown.radio_on_owned=0;return 1;}
static void compose_reset(void){
 radio_off_receipt_valid=0;memset(&radio_off_receipt,0,sizeof(radio_off_receipt));
 off_transport=off_terminal=0;physical_pending=0;on_result=0;
}
int main(void){
''')
code=once(code,'/* COMPOSE_SCENARIO */\n',r'''
 struct wr_iot_control_request off={.id="11111111111111111111111111111111",.created=7};
 off_base=physical_steps;policy_allowed=1;finish_allowed=1;
 int ordinary=steps,scheduled=resume_steps,before=0;
 /* 1. Success: OFF publishes its receipt, ON follows before any redispatch,
  *    ON retirement reports the composed ticket once as completed. */
 assert(!wr_iot_rc_restart_compose_begin(&off,2)&&!compose.owner&&!wr_iot_rc_shutdown.radio_off_owned);
 assert(wr_iot_rc_restart_compose_begin(&off,1));
 assert(compose.owner==getpid()&&compose.ticket==91&&compose.reload==1&&!compose.on&&radio_off_reload==0);
 assert(!wr_iot_rc_restart_compose_begin(&off,1)); /* one composed restart at a time */
 for(int tick=0;tick<12&&!on_entries;tick++)wr_iot_rc_wait(&empty,&notification,&alarm_flag);
 assert(on_entries==1&&on_entry_reload==1&&compose.on&&on_owned&&!reports&&!redispatches);
 assert(policy_reads&&radio_off_followup.phase==WR_OFF_FOLLOWUP_IDLE&&radio_off_redispatch);
 wr_iot_rc_wait(&empty,&notification,&alarm_flag); /* ON owns priority, still running */
 assert(on_owned&&!on_retires&&!reports&&!redispatches);
 on_result=1;wr_iot_rc_wait(&empty,&notification,&alarm_flag);
 assert(on_retires==1&&reports==1&&report_ok==1&&report_ticket==91&&!compose.owner&&!redispatches);
 wr_iot_rc_wait(&empty,&notification,&alarm_flag);
 assert(redispatches==1&&!radio_off_redispatch&&reports==1);
 assert(steps==ordinary&&resume_steps==scheduled);
 /* 2. Saved ON refused: one failed report; the OFF receipt stays for a later ON. */
 compose_reset();off_base=physical_steps;on_accept=0;before=on_entries;
 assert(wr_iot_rc_restart_compose_begin(&off,0)&&compose.ticket==92);
 for(int tick=0;tick<12&&on_entries==before;tick++)wr_iot_rc_wait(&empty,&notification,&alarm_flag);
 assert(on_entries==before+1&&on_entry_reload==0&&!compose.owner&&!on_owned);
 assert(reports==2&&report_ok==1&&report_ticket==92&&radio_off_receipt_valid);
 wr_iot_rc_wait(&empty,&notification,&alarm_flag);assert(redispatches==2&&reports==2);
 /* 3. ON cancelled by its owner (-1): one failed report, no retirement. */
 compose_reset();off_base=physical_steps;on_accept=1;before=on_entries;
 assert(wr_iot_rc_restart_compose_begin(&off,1)&&compose.ticket==93);
 for(int tick=0;tick<12&&on_entries==before;tick++)wr_iot_rc_wait(&empty,&notification,&alarm_flag);
 assert(compose.on&&on_owned);
 on_result=-1;wr_iot_rc_wait(&empty,&notification,&alarm_flag);
 assert(!on_owned&&!compose.owner&&on_retires==1&&reports==3&&report_ok==1&&report_ticket==93);
 wr_iot_rc_wait(&empty,&notification,&alarm_flag);
 /* 4. Failed OFF stays retained as before; the composed restart reports once. */
 compose_reset();off_base=physical_steps;fail_off=1;before=on_entries;
 assert(wr_iot_rc_restart_compose_begin(&off,1)&&compose.ticket==94);
 for(int tick=0;tick<12&&compose.owner;tick++)wr_iot_rc_wait(&empty,&notification,&alarm_flag);
 assert(!compose.owner&&radio_off_owner.result==-1&&radio_off_owner.owner&&on_entries==before);
 assert(reports==4&&report_ok==1&&report_ticket==94);
 for(int tick=0;tick<3;tick++)wr_iot_rc_wait(&empty,&notification,&alarm_flag);
 assert(reports==4&&radio_off_owner.owner);
 /* Leave the retained owner idle for the endpoint shutdown below. */
 memset(&radio_off_owner,0,sizeof(radio_off_owner));wr_iot_rc_shutdown.radio_off_owned=0;compose_reset();fail_off=0;
 pending=resume_pending=0;
''')
with tempfile.TemporaryDirectory(prefix='wr-rc-compose-') as d:
 p=Path(d)/'check.c';p.write_text(code);b=Path(d)/'check'
 (p.parent/'wr-band-wifi-lifecycle.h').write_text(
  '#include <stdint.h>\nint wr_band_wifi_boot_pending(void);\n'
  'int wr_band_wifi_startup(void);\n'
  'void wr_band_wifi_restart_finished(uint64_t,int);\n')
 subprocess.run(['gcc','-DWR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED=0','-std=gnu11','-Wall','-Wextra','-Werror','-O2','-fsanitize=address,undefined','-fno-pie','-no-pie','-I'+d,'-I'+str(here),str(p),str(here/'control-mailbox.c'),str(here/'status-endpoint.c'),str(here/'status-channel.c'),'-o',str(b)],check=True)
 subprocess.run([str(b)],check=True,timeout=15)
print('PASS actual RC composed restart: OFF (no reload) then saved ON with caller reload before redispatch; ticket reported once: completed after ON retirement, failed on ON refusal, ON cancellation and failed OFF (retained as before); physical/SDK/ON actors, no target/device claim')
