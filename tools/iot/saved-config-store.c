#include <stdio.h> /* Vendor rc.h/shared declarations use FILE. */
#include <string.h>
#include <syslog.h>
#include <unistd.h>
#include "rc.h"
#include "control-record.h"
#include "rc-shutdown-admission.h"
#include "service-guard.h"
#include "saved-config-store.h"
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
#include "wr-band-settings-snapshot.h"
#endif

/* Installation requires the existing Band Steering _nvram_getall ENOSPC
 * transform. An unpatched native dump can silently omit tuples and must not
 * certify absence. Use the existing owned, wiped snapshot implementation. */
/* Nonsecret reason for the latest read_record_budget refusal; diagnostics only. */
static const char *budget_refusal;
static int read_record_budget(char record[WR_IOT_SAVED_CONFIG_MAX],int *present,
 const char *replacement,int *fits)
{
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
 struct wr_band_settings_snapshot snapshot={0};
 struct wr_iot_saved_config checked={0};const char *value;int ok=0;
 size_t used=0,projected;
 budget_refusal="NVRAM space constants invalid";
 if(WR_IOT_NATIVE_NVRAM_SPACE<=WR_IOT_NATIVE_NVRAM_HEADER_BYTES+2||
    WR_IOT_NATIVE_NVRAM_SPACE>0x20000)return 0;
 budget_refusal="NVRAM snapshot capture failed";
 if(wr_band_snapshot_capture(&snapshot,0x20000,nvram_getall))return 0;
 budget_refusal=NULL;
 value=wr_band_snapshot_get(&snapshot,WR_IOT_SAVED_CONFIG_KEY);
 if(!value){record[0]=0;*present=0;ok=1;goto budget;}
 budget_refusal="existing saved record unreadable";
 if(!wr_iot_request_copy(record,WR_IOT_SAVED_CONFIG_MAX,value)||
    !wr_iot_saved_config_decode(&checked,record,strlen(record)))goto done;
 budget_refusal=NULL;
 *present=1;ok=1;
 budget:
 if(replacement&&fits){
  while(used<snapshot.capacity&&snapshot.data[used])used+=strlen(snapshot.data+used)+1;
  projected=used;
  if(*present)projected-=strlen(WR_IOT_SAVED_CONFIG_KEY)+strlen(record)+2;
  projected+=strlen(WR_IOT_SAVED_CONFIG_KEY)+strlen(replacement)+2;
  *fits=projected<=(size_t)WR_IOT_NATIVE_NVRAM_SPACE-WR_IOT_NATIVE_NVRAM_HEADER_BYTES-2;
 }
 done:wr_band_snapshot_release(&snapshot);
 wr_iot_saved_wipe(&checked,sizeof(checked));return ok;
#else
 (void)record;(void)present;(void)replacement;(void)fits;
 budget_refusal="saved configuration snapshot not prepared";return 0;
#endif
}
static int read_record(char record[WR_IOT_SAVED_CONFIG_MAX],int *present)
{return read_record_budget(record,present,NULL,NULL);}
static int admitted(void)
{
 return wr_iot_rc_shutdown.active==1&&!wr_iot_rc_shutdown.radio_on_owned&&
        !wr_iot_rc_shutdown.radio_off_owned;
}
static int owned(const struct wr_iot_saved_store *store)
{
 int fd;
 if(!store||store->owner!=getpid()||store->self!=(uintptr_t)store||
    store->token!=1||store->phase<WR_IOT_SAVED_PREPARED||
    store->phase>WR_IOT_SAVED_NO_SPACE||!store->created||
    !memchr(store->id,0,sizeof(store->id))||!wr_iot_control_id(store->id)||
    !memchr(store->prior,0,sizeof(store->prior))||
    !memchr(store->desired,0,sizeof(store->desired))||
    (store->prior_present!=0&&store->prior_present!=1)||
    (store->attempted!=0&&store->attempted!=1)||
    !admitted())return 0;
 fd=wr_iot_service_guard_dup();return fd>=0&&close(fd)==0;
}
static int same_prior(const struct wr_iot_saved_store *store,const char *record,int present)
{return present==store->prior_present&&!strcmp(store->prior,record);}
static void release(struct wr_iot_saved_store *store)
{
 int token=store->token;
 wr_iot_saved_wipe(store,sizeof(*store));wr_iot_service_guard_leave(token);
}
static int begin(struct wr_iot_saved_store *store,const char *id,
 unsigned long long created,const struct wr_iot_saved_config *config,int deleting)
{
 struct wr_iot_saved_store candidate={0};int ok=0,fits=0;
 const char *reason="store busy, admission or request invalid";
 if(!store||store->owner||store->self||store->token||store->phase||
    !id||!wr_iot_control_id(id)||!created||(!config&&!deleting)||!admitted()||
    wr_iot_rc_shutdown.pending){
  if(id&&wr_iot_control_id(id))
   syslog(LOG_NOTICE,"IoT configuration %s: RAM store preparation refused: %s",id,reason);
  return 0;
 }
 reason="profile encoding failed";
 if(!deleting&&!wr_iot_saved_config_encode(candidate.desired,sizeof(candidate.desired),config))goto done;
 reason="service guard unavailable";
 candidate.token=wr_iot_service_guard_enter(1);if(candidate.token!=1)goto done;
 reason="admission changed or shutdown pending";
 if(!admitted()||wr_iot_rc_shutdown.pending)goto done;
 if(!read_record_budget(candidate.prior,&candidate.prior_present,deleting?NULL:candidate.desired,&fits)){
  reason=budget_refusal?budget_refusal:"NVRAM record read failed";goto done;
 }
 if(!deleting&&!fits&&(!candidate.prior_present||strcmp(candidate.prior,candidate.desired))){
  syslog(LOG_NOTICE,"IoT configuration %s: insufficient NVRAM space during RAM write preparation",id);
  reason=NULL;goto done;
 }
 candidate.owner=getpid();candidate.self=(uintptr_t)store;
 memcpy(candidate.id,id,sizeof(candidate.id));candidate.created=created;
 candidate.phase=WR_IOT_SAVED_PREPARED;*store=candidate;candidate.token=0;ok=1;
 done:if(!ok&&reason)
  syslog(LOG_NOTICE,"IoT configuration %s: RAM store preparation refused: %s",id,reason);
 if(candidate.token==1)wr_iot_service_guard_leave(candidate.token);
 wr_iot_saved_wipe(&candidate,sizeof(candidate));return ok;
}
int wr_iot_saved_store_begin(struct wr_iot_saved_store *store,const char *id,
 unsigned long long created,const struct wr_iot_saved_config *config)
{return begin(store,id,created,config,0);}
int wr_iot_saved_store_begin_delete(struct wr_iot_saved_store *store,const char *id,
 unsigned long long created)
{return begin(store,id,created,NULL,1);}
static int same_desired(const struct wr_iot_saved_store *store,const char *record,int present)
{return store->desired[0]?present&&!strcmp(record,store->desired):!present;}
enum wr_iot_saved_store_phase wr_iot_saved_store_step(struct wr_iot_saved_store *store)
{
 char record[WR_IOT_SAVED_CONFIG_MAX]={0};int present=0,result,fits=0;
 enum wr_iot_saved_store_phase phase=WR_IOT_SAVED_UNCERTAIN;
 if(!owned(store))return phase;
 if(!read_record_budget(record,&present,store->desired[0]?store->desired:NULL,&fits))goto done;
 if(store->phase==WR_IOT_SAVED_CONFLICT||store->phase==WR_IOT_SAVED_NO_SPACE){phase=store->phase;goto done;}
 if(store->attempted||store->phase==WR_IOT_SAVED_RAM_READY){
  if(same_desired(store,record,present))store->phase=WR_IOT_SAVED_RAM_READY;
  else if(!same_prior(store,record,present))store->phase=WR_IOT_SAVED_CONFLICT;
  phase=store->phase;goto done;
 }
 if(!same_prior(store,record,present)){
  phase=store->phase=WR_IOT_SAVED_CONFLICT;goto done;
 }
 if(same_desired(store,record,present)){
  phase=store->phase=WR_IOT_SAVED_RAM_READY;goto done;
 }
 if(store->desired[0]&&!fits){phase=store->phase=WR_IOT_SAVED_NO_SPACE;goto done;}
 if(wr_iot_rc_shutdown.pending)goto done; /* No new SET during cancellation. */
 store->attempted=1;store->phase=WR_IOT_SAVED_UNCERTAIN;
 result=store->desired[0]?nvram_set(WR_IOT_SAVED_CONFIG_KEY,store->desired):
                         nvram_unset(WR_IOT_SAVED_CONFIG_KEY);
 /* SET is attempted once. An error can follow a completed mutation; later
  * steps only observe it and never replay SET or restore foreign data. */
 if(!read_record(record,&present))goto done;
 if(!same_desired(store,record,present)){
  if(!same_prior(store,record,present))store->phase=WR_IOT_SAVED_CONFLICT;
 }else if(result==0)store->phase=WR_IOT_SAVED_RAM_READY;
 phase=store->phase;
 done:wr_iot_saved_wipe(record,sizeof(record));return phase;
}
static int end(struct wr_iot_saved_store *store,int cancel)
{
 char record[WR_IOT_SAVED_CONFIG_MAX]={0};int present=0,ok=0;
 if(!owned(store))return 0;
 if(!cancel&&store->phase!=WR_IOT_SAVED_RAM_READY)return 0;
 if(!read_record(record,&present))goto done;
 if(cancel?!same_prior(store,record,present):!same_desired(store,record,present))goto done;
 release(store);ok=1;
 done:wr_iot_saved_wipe(record,sizeof(record));return ok;
}
int wr_iot_saved_store_finish(struct wr_iot_saved_store *store){return end(store,0);}
int wr_iot_saved_store_cancel(struct wr_iot_saved_store *store){return end(store,1);}
int wr_iot_saved_record_current(const char *expected)
{
 char record[WR_IOT_SAVED_CONFIG_MAX]={0};int present=0,fd,ok=0;
 if(!expected||!memchr(expected,0,WR_IOT_SAVED_CONFIG_MAX))return 0;
 fd=wr_iot_service_guard_dup();if(fd<0||close(fd))return 0;
 ok=read_record(record,&present)&&(expected[0]?present&&!strcmp(record,expected):!present);
 wr_iot_saved_wipe(record,sizeof(record));return ok;
}

int wr_iot_saved_config_capture(struct wr_iot_saved_config *config,int *present)
{
 char record[WR_IOT_SAVED_CONFIG_MAX]={0};
 struct wr_iot_saved_config candidate={0};int found=0,fd,ok=0;
 if(!config||!present)return 0;
 fd=wr_iot_service_guard_dup();if(fd<0||close(fd))return 0;
 if(!read_record(record,&found))goto done;
 if(found&&!wr_iot_saved_config_decode(&candidate,record,strlen(record)))goto done;
 if(found)*config=candidate;
 *present=found;ok=1;
 done:wr_iot_saved_wipe(record,sizeof(record));
 wr_iot_saved_wipe(&candidate,sizeof(candidate));return ok;
}

int wr_iot_generation_config_owned(const struct wr_iot_generation_config *pin)
{
 return pin&&pin->owner==getpid()&&pin->self==(uintptr_t)pin&&
  (pin->present==0||pin->present==1)&&pin->created&&
  memchr(pin->id,0,sizeof(pin->id))&&wr_iot_control_id(pin->id)&&
  memchr(pin->record,0,sizeof(pin->record))&&
  (pin->present?pin->record[0]!=0:pin->record[0]==0);
}
int wr_iot_generation_config_capture(struct wr_iot_generation_config *pin,
 const char *id,unsigned long long created,struct wr_iot_saved_config *out)
{
 struct wr_iot_generation_config candidate={0};
 struct wr_iot_saved_config config={0};int ok=0;
 if(!pin||pin->owner||pin->self||pin->present||pin->id[0]||pin->created||
    pin->record[0]||!id||!wr_iot_control_id(id)||!created||!out)return 0;
 if(!wr_iot_saved_config_capture(&config,&candidate.present))goto done;
 if(candidate.present&&!wr_iot_saved_config_encode(candidate.record,sizeof(candidate.record),&config))goto done;
 candidate.owner=getpid();candidate.self=(uintptr_t)pin;
 memcpy(candidate.id,id,sizeof(candidate.id));candidate.created=created;
 *pin=candidate;if(candidate.present)*out=config;ok=1;
 done:wr_iot_saved_wipe(&candidate,sizeof(candidate));
 wr_iot_saved_wipe(&config,sizeof(config));return ok;
}
int wr_iot_generation_config_current(const struct wr_iot_generation_config *pin,
 const char *id,unsigned long long created)
{
 char record[WR_IOT_SAVED_CONFIG_MAX]={0};int present=0,fd,ok=0;
 if(!wr_iot_generation_config_owned(pin)||!id||!wr_iot_control_id(id)||
    strcmp(pin->id,id)||pin->created!=created)return 0;
 fd=wr_iot_service_guard_dup();if(fd<0||close(fd))return 0;
 ok=read_record(record,&present)&&present==pin->present&&
  (!present||!strcmp(record,pin->record));
 wr_iot_saved_wipe(record,sizeof(record));return ok;
}
static const struct wr_iot_generation_config *generation_view;
int wr_iot_generation_config_release(struct wr_iot_generation_config *pin)
{
 if(!wr_iot_generation_config_owned(pin)||generation_view==pin)return 0;
 wr_iot_saved_wipe(pin,sizeof(*pin));return 1;
}

#include "generation-profile.h"
int wr_iot_generation_profile_enter(const struct wr_iot_generation_config *pin)
{
 if(generation_view||!wr_iot_generation_config_owned(pin)||
    !wr_iot_generation_config_current(pin,pin->id,pin->created))return 0;
 generation_view=pin;return 1;
}
int wr_iot_generation_profile_leave(const struct wr_iot_generation_config *pin)
{
 if(!pin||generation_view!=pin||!wr_iot_generation_config_owned(pin))return 0;
 generation_view=NULL;return 1;
}
int wr_iot_generation_profile_request(struct wr_iot_precreated_profile_request *out)
{
 const struct wr_iot_generation_config *pin=generation_view;
 struct wr_iot_saved_config config={0},second={0};
 struct wr_iot_precreated_profile_request candidate={0};int result=-1,token=0;
 if(!pin){
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
  int present=0,again=0;
  /* Initial generation has no admitted override yet. Read the same complete
   * desired record used by RC, without writing legacy loaded-profile keys.
   * A failed or changing snapshot must never become a legacy/factory fallback.
   * Generated ra2 remains closed; activation still proves its loaded profile. */
  if(!out)goto done;
  token=wr_iot_service_guard_enter(1);if(token!=1)goto done;
  if(!wr_iot_saved_config_capture(&config,&present)||
     !wr_iot_saved_config_capture(&second,&again)||present!=again||
     (present&&memcmp(&config,&second,sizeof(config))))goto done;
  if(!present){result=0;goto done;}
  goto selected;
#else
  return 0; /* Unprepared standard source preserves the weak legacy policy. */
#endif
 }
 if(!out||!wr_iot_generation_config_owned(pin)||
    !wr_iot_generation_config_current(pin,pin->id,pin->created))goto done;
 if(!pin->present){result=0;goto done;}
 if(!wr_iot_saved_config_decode(&config,pin->record,strlen(pin->record)))goto done;
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
 selected:
#endif
 candidate.requested_enabled=config.profile.enabled;candidate.provisioned=1;
 memcpy(candidate.ssid,config.profile.ssid,sizeof(candidate.ssid));
 memcpy(candidate.password,config.profile.password,sizeof(candidate.password));
 *out=candidate;result=1;
 done:if(token==1)wr_iot_service_guard_leave(token);
 wr_iot_saved_wipe(&second,sizeof(second));wr_iot_saved_wipe(&config,sizeof(config));
 wr_iot_saved_wipe(&candidate,sizeof(candidate));return result;
}
