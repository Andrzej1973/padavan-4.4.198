#include <string.h>
#include <syslog.h>
#include "disable-services.h"
#include "dns-activation.h"
#include "quarantine.h"
int wr_iot_disable_services_begin(struct wr_iot_disable_services *s){
 if(!s||s->committed||s->settings.active||s->settings.token)return 0;
 return wr_iot_request_disable_take(&s->settings);
}
int wr_iot_disable_services_isolate(struct wr_iot_disable_services *s){
 if(!s||!wr_iot_request_disable_close_gates(&s->settings))return 0;
 return wr_iot_quarantine_reapply();
}
enum wr_iot_disable_stage {
 WR_IOT_DISABLE_GATES=1, WR_IOT_DISABLE_QUARANTINE,
 WR_IOT_DISABLE_DNS_PREPARE, WR_IOT_DISABLE_DNS_COMMIT
};
static int disable_failure(struct wr_iot_disable_services *s,
 enum wr_iot_disable_stage stage,const char *label,int result){
 if(s->last_failure_stage!=(int)stage||s->last_failure_result!=result){
  syslog(LOG_NOTICE,"IoT OFF services: %s failed (result=%d)",label,result);
  s->last_failure_stage=stage;
  s->last_failure_result=result;
 }
 return 0;
}
int wr_iot_disable_services_apply(struct wr_iot_disable_services *s){
 int result;
 if(!s)return 0;
 if(!wr_iot_request_disable_close_gates(&s->settings))
  return disable_failure(s,WR_IOT_DISABLE_GATES,"close gates",0);
 /* This is a receipt for this synchronous step, not a live health verdict.
  * The outer controller's OBSERVE must still verify all current resources. */
 if(s->committed)return 1;
 if(!wr_iot_disable_services_isolate(s))
  return disable_failure(s,WR_IOT_DISABLE_QUARANTINE,"reapply quarantine",0);
 result=wr_iot_dns_disable_prepare();
 if(result!=0)return disable_failure(s,WR_IOT_DISABLE_DNS_PREPARE,"DNS prepare",result);
 result=wr_iot_dns_disable_commit();
 if(result!=1)return disable_failure(s,WR_IOT_DISABLE_DNS_COMMIT,"DNS commit",result);
 s->last_failure_stage=s->last_failure_result=0;
 s->committed=1;return 1;
}
int wr_iot_disable_services_cancel(struct wr_iot_disable_services *s){
 if(!s||s->committed||!wr_iot_request_disable_cancel(&s->settings))return 0;
 memset(s,0,sizeof(*s));return 1;
}
int wr_iot_disable_services_finish(struct wr_iot_disable_services *s){
 if(!s||!s->committed||!wr_iot_request_disable_forget(&s->settings))return 0;
 if(!wr_iot_request_snapshot_finish(&s->settings))return 0;
 memset(s,0,sizeof(*s));return 1;
}
