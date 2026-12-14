"""Actual http-handler.inc + http-radio.inc: 2.4 GHz restart and radio state CGIs.

The restart CGI uses the view request checks (session, POST, form type, CSRF,
exact body); it notifies RC once and only when the 2.4 GHz radio is enabled.
notify_rc and NVRAM are actors. No target/device claim.
"""
from pathlib import Path
import subprocess,tempfile
here=Path(__file__).resolve().parent
source=(here/'check-http-handler.c').read_text().split('int main(void){',1)[0]
old='''static int nvram_get_int(const char *key){
 assert(!strcmp(key,"wr_iot_profile_t"));
 return 0;
}'''
assert source.count(old)==1
source=source.replace(old,'''static int radio_enabled=1;
static int nvram_get_int(const char *key){
 if(!strcmp(key,"rt_radio_x"))return radio_enabled;
 assert(!strncmp(key,"wr_iot_",7));
 return 0;
}''',1)
old='#include "http-handler.inc"\n'
assert source.count(old)==1
source=source.replace(old,old+'''static int notifies;static const char *notified;
static int notify_rc(const char *event){notifies++;notified=event;return 0;}
#define RCN_RESTART_WIFI2 "restart_wifi_rt"
#include "http-radio.inc"
''',1)
source+=r'''
static void radio_input(const char *body,int announced){
 FILE *fp=tmpfile();assert(fp);
 assert(fwrite(body,1,strlen(body),fp)==strlen(body));rewind(fp);
 wr_iot_http_apply_input("wr_iot_radio_restart.cgi",fp,announced,NULL);
 assert(!fclose(fp));
}
static void restart(const char *body){
 radio_input(body,(int)strlen(body));
 wr_iot_http_radio_restart_output("wr_iot_radio_restart.cgi",NULL);
 assert(!wr_iot_http_length&&!wr_iot_http_body[0]);
}
int main(void){
 const char *body="token=0123456789abcdef0123456789abcdef";
 strcpy(wr_iot_http_csrf,"0123456789abcdef0123456789abcdef");safe=post=1;
 restart(body);assert(notifies==1&&!strcmp(notified,"restart_wifi_rt")&&!strcmp(reply,"{\"accepted\":true}"));
 radio_enabled=0;restart(body);assert(notifies==1&&strstr(reply,"radio_off"));radio_enabled=1;
 safe=0;restart(body);assert(notifies==1&&strstr(reply,"invalid_request"));safe=1;
 post=0;restart(body);assert(notifies==1&&strstr(reply,"invalid_request"));post=1;
 mime="application/json";restart(body);assert(notifies==1&&strstr(reply,"invalid_request"));
 mime="application/x-www-form-urlencoded";
 wr_iot_http_csrf[0]='f';restart(body);assert(notifies==1&&strstr(reply,"invalid_request"));wr_iot_http_csrf[0]='0';
 restart("token=0123456789abcdef0123456789abcdef&token=0123456789abcdef0123456789abcdef");
 assert(notifies==1&&strstr(reply,"invalid_request"));
 wr_iot_http_radio_restart_output("",NULL);assert(notifies==1&&strstr(reply,"invalid_request")); /* body consumed */
 restart(body);assert(notifies==2);
 safe=0;wr_iot_http_radio_state_output("",NULL);assert(strstr(reply,"unsafe_request"));safe=1;
 wr_iot_http_radio_state_output("",NULL);
 assert(!strncmp(reply,"{\"main\":",8)&&strstr(reply,"\"iot\":false}")&&notifies==2);
 return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='wr-http-radio-') as d:
 p=Path(d)/'check.c';p.write_text(source);b=Path(d)/'check'
 subprocess.run(['gcc','-std=gnu11','-Wall','-Wextra','-Werror','-Wno-unused-function','-O2','-fsanitize=address,undefined','-I'+str(here),str(p),'-o',str(b)],check=True)
 subprocess.run([str(b)],check=True,timeout=10)
print('PASS IoT radio CGIs: restart notifies RC once per valid POST (session, form type, CSRF, exact body, consumed), refuses when the 2.4 GHz radio is disabled; state is read-only and session-checked; notify_rc/NVRAM actors')
