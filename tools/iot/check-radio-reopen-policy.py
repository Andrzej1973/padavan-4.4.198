"""Default policy (radio-reopen-policy.h): no owned 2.4 GHz stop that ends in a reopen.

#1696 froze the router twice when the radio was turned on again after the owned
IoT physical stop. With the default WR_IOT_RADIO_REOPEN_ALLOWED=0 the actual
entries refuse an owned restart, an owned radio OFF and an eligible INITIAL
restart before any guard, entropy, physical claim or OFF owner; NATIVE routes
are unchanged. Physical/selector actors as in the sibling fixtures.
"""
from pathlib import Path
import ast,subprocess,tempfile
here=Path(__file__).resolve().parent
def code_of(name,var):
 source=(here/name).read_text()
 return next(ast.literal_eval(n.value) for n in ast.parse(source).body
  if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==var for t in n.targets))
entry=code_of('check-restart-entry.py','code').split('int main(void){',1)[0]
entry=entry.replace('int wr_iot_rc_radio_off_begin(const struct wr_iot_control_request*r,int reload){(void)r;(void)reload;assert(0);return 0;}',
 'static int off_calls;\nint wr_iot_rc_radio_off_begin(const struct wr_iot_control_request*r,int reload){(void)r;(void)reload;off_calls++;return 1;}')
entry+=r'''
int main(void){
 assert(!WR_IOT_RADIO_REOPEN_ALLOWED);
 /* Owned restart: refused before mode/guard/entropy and before the physical claim. */
 assert(wr_iot_restart_entry(1,1)==WR_RADIO_ENTRY_REFUSED&&!calls&&!reads&&!held);
 assert(wr_iot_restart_entry(1,0)==WR_RADIO_ENTRY_REFUSED&&!calls&&!reads&&!held);
 /* Not owned, radio off or invalid stay as before. */
 assert(wr_iot_restart_entry(0,1)==WR_RADIO_ENTRY_NATIVE&&!calls);
 owned=0;assert(wr_iot_restart_entry(1,1)==WR_RADIO_ENTRY_NATIVE&&!calls);owned=1;
 assert(wr_iot_restart_entry(1,2)==WR_RADIO_ENTRY_REFUSED&&!calls);
 /* Owned OFF: refused, the radio keeps running; no OFF owner is created. */
 assert(wr_iot_radio_off_entry(0,1)==WR_RADIO_ENTRY_REFUSED&&!off_calls&&!reads&&!held);
 owned=0;assert(wr_iot_radio_off_entry(0,1)==WR_RADIO_ENTRY_NATIVE&&!off_calls);owned=1;
 assert(wr_iot_radio_off_entry(1,1)==WR_RADIO_ENTRY_NATIVE&&!off_calls);
 return 0;
}
'''
initial=code_of('check-initial-restart-entry.py','body').split('int main(void){',1)[0]+r'''
int main(void){
 assert(!WR_IOT_RADIO_REOPEN_ALLOWED);
 /* Eligible never-opened restart: refused after selection, never claimed. */
 assert(wr_iot_initial_restart_entry(1,1)==WR_RADIO_ENTRY_REFUSED&&selects==1&&!claims);
 assert(wr_iot_initial_restart_entry(1,0)==WR_RADIO_ENTRY_REFUSED&&selects==2&&!claims);
 /* Native selection and an owned backend keep their routes. */
 selection=0;assert(wr_iot_initial_restart_entry(1,1)==WR_RADIO_ENTRY_NATIVE&&selects==3&&!claims);selection=1;
 owned=1;assert(wr_iot_initial_restart_entry(1,1)==WR_RADIO_ENTRY_NATIVE&&selects==3);owned=0;
 assert(wr_iot_initial_restart_entry(0,1)==WR_RADIO_ENTRY_NATIVE&&!claims);
 return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='wr-reopen-policy-') as d:
 for name,source in (('entry',entry),('initial',initial)):
  p=Path(d)/(name+'.c');p.write_text(source);b=Path(d)/name
  subprocess.run(['gcc','-std=gnu11','-Wall','-Wextra','-Werror','-O2','-fsanitize=address,undefined','-fno-pie','-no-pie','-I'+str(here),str(p),'-o',str(b)],check=True)
  subprocess.run([str(b)],check=True,timeout=10)
print('PASS default radio reopen policy: owned restart, owned radio OFF and eligible INITIAL restart refused before guard/entropy/claim; NATIVE and invalid routes unchanged; actors as sibling fixtures, no device claim')
