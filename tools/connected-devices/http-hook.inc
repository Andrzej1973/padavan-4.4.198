#if defined(BOARD_WR1200JS)
#include <sys/time.h>
#include <arpa/inet.h>
#include <strings.h>
#include "wr-devices/source-collector.h"
#include "wr-devices/snapshot-cache.h"
#include "wr-devices/snapshot-json.h"
#include "wr-devices/roaming-history.h"
#include "wr-devices/roaming-json.h"
#include "wr-devices/action-runtime.h"
#include "wr-devices/action-json.h"
#include "wr-devices/rssi-json.h"
static struct wr_rssi_collector wr_device_http_rssi;
static int wr_device_http_rssi_initialized;
static unsigned long long wr_device_http_rssi_next;
static char wr_device_http_rssi_json[100000];
extern void wr_device_collect_rssi(struct wr_rssi_collector *,unsigned long long);
static char wr_device_http_action_json[65536];
static struct wr_action_runtime wr_device_http_actions;
#ifndef WR_DEVICE_SOURCE_PATH
#define WR_DEVICE_SOURCE_PATH "/tmp/static_ip.inf"
#endif
#ifndef WR_DEVICE_LOCK_PATH
#define WR_DEVICE_LOCK_PATH "/var/lock/networkmap.lock"
#endif
static struct wr_device_cache wr_device_http_cache;
static const char *wr_device_http_failure_stage="initialization";
static struct wr_roam_history wr_device_http_history;
static char wr_device_http_json[131072];
static struct wr_device_source_paths wr_device_http_paths={WR_DEVICE_SOURCE_PATH,WR_DEVICE_LOCK_PATH};
extern int wr_device_collect_radio(struct wr_device_snapshot *networkmap);
#ifdef WR_DEVICE_IOT_STATUS
static void wr_device_iot_addresses(struct wr_device_snapshot *snapshot)
{
 FILE *arp=fopen("/proc/net/arp","r");
 char line[256];
 unsigned int lines=0,i;
 for(i=0;i<snapshot->count;i++)
  if(!strcmp(wr_device_radio_role(&snapshot->records[i].radio),"iot"))
   snapshot->records[i].ip[0]=0;
 if(!arp)return;
 while(lines++<512&&fgets(line,sizeof(line),arp)){
  char ip[16],mac[18],device[16];
  unsigned int flags;
  struct in_addr binary;
  if(sscanf(line,"%15s %*x %x %17s %*s %15s",ip,&flags,mac,device)!=4||
     !(flags&2)||strcmp(device,"br-iot")||inet_pton(AF_INET,ip,&binary)!=1)continue;
  for(i=0;i<snapshot->count;i++){
   struct wr_device_record *record=&snapshot->records[i];
   if(!strcmp(wr_device_radio_role(&record->radio),"iot")&&
      !strcasecmp(record->mac,mac)&&!record->ip[0])
    strcpy(record->ip,ip);
  }
 }
 fclose(arp);
}
#endif
static int wr_device_http_collect(struct wr_device_snapshot *snapshot,void *context)
{
 wr_device_http_failure_stage="networkmap";
 if(!wr_device_networkmap_collect(snapshot,context))return 0;
 wr_device_http_failure_stage="radio";
 if(!wr_device_collect_radio(snapshot))return 0;
#ifdef WR_DEVICE_IOT_STATUS
 wr_device_iot_addresses(snapshot);
#endif
 wr_device_http_failure_stage="none";
 return 1;
}
static enum wr_device_cache_state wr_device_http_update(void)
{
 struct timeval wall;char epoch[65];uint64_t now;enum wr_device_cache_state state;
 if(!wr_device_http_cache.initialized){
  if(gettimeofday(&wall,NULL))return WR_DEVICE_UNAVAILABLE;
  snprintf(epoch,sizeof(epoch),"httpd-%ld-%ld-%ld",(long)getpid(),(long)wall.tv_sec,(long)wall.tv_usec);
  if(!wr_device_cache_init(&wr_device_http_cache,epoch))return WR_DEVICE_UNAVAILABLE;
 }
 now=(uint64_t)uptime()*1000;
 state=wr_device_cache_get(&wr_device_http_cache,now,wr_device_http_collect,&wr_device_http_paths);
 if(state==WR_DEVICE_CURRENT)
  wr_roam_observe(&wr_device_http_history,&wr_device_http_cache.snapshot,wr_device_http_cache.collected_at,1);
 else wr_roam_observe(&wr_device_http_history,NULL,now,0);
 return state;
}
#ifdef WR_DEVICE_IOT_STATUS
int wr_device_iot_station_ip(const char *mac,char ip[16])
{
 unsigned int i;
 if(wr_device_http_update()!=WR_DEVICE_CURRENT)return 0;
 for(i=0;i<wr_device_http_cache.snapshot.count;i++){
  const struct wr_device_record *record=&wr_device_http_cache.snapshot.records[i];
  if(!strcmp(record->mac,mac)&&record->ip[0]&&
     !strcmp(wr_device_radio_role(&record->radio),"iot")){
   memcpy(ip,record->ip,sizeof(record->ip));
   return 1;
  }
 }
 return 0;
}
#endif
void wr_device_background_close(void){wr_action_runtime_close(&wr_device_http_actions);}
void wr_device_background_tick(void){
 unsigned long long now=(unsigned long long)uptime()*1000;
 (void)wr_device_http_update();wr_action_runtime_tick(&wr_device_http_actions,now);
 if(!wr_device_http_rssi_initialized){wr_rssi_collector_init(&wr_device_http_rssi);wr_device_http_rssi_initialized=1;}
 /* httpd ticks on every select pass, i.e. per connection and per served file.
  * Synchronous driver queries keep the 5 s schedule of the other collectors. */
 if(now<wr_device_http_rssi_next)return;
 wr_device_http_rssi_next=now+5000;
 wr_device_collect_rssi(&wr_device_http_rssi,now);
}
static void do_wr_rssi_json(const char *url,FILE *stream)
{
 size_t length;(void)url;
 if(!wr_rssi_json(&wr_device_http_rssi,wr_device_http_rssi_json,sizeof(wr_device_http_rssi_json),&length)){
  fputs("{\"error\":\"rssi_unavailable\"}",stream);return;
 }
 fputs(wr_device_http_rssi_json,stream);
}
static void do_wr_roaming_json(const char *url,FILE *stream)
{
 size_t length,action_length;enum wr_device_cache_state state;(void)url;
 state=wr_device_http_update();
 if(!wr_device_http_cache.initialized || !wr_roam_json(&wr_device_http_history,
 wr_device_http_cache.epoch,wr_device_http_json,sizeof(wr_device_http_json),&length)){
  fputs("{\"error\":\"history_unavailable\"}",stream);return;
 }
 if(!wr_action_json(&wr_device_http_actions.log,wr_device_http_action_json,sizeof(wr_device_http_action_json),&action_length)){fputs("{\"error\":\"actions_unavailable\"}",stream);return;}
 /* A stale source does not erase history. Expose its current validity. */
 wr_device_http_json[length-1]=0;
 fprintf(stream,"%s,\"cacheState\":\"%s\",\"serverUptimeMs\":%llu,\"actions\":%s}",wr_device_http_json,
 state==WR_DEVICE_CURRENT?"current":state==WR_DEVICE_STALE?"stale":"unavailable",
 (unsigned long long)((uint64_t)uptime()*1000),wr_device_http_action_json);
}
static void do_wr_devices_json(const char *url,FILE *stream)
{
 uint64_t now,age;size_t length;enum wr_device_cache_state state;
 (void)url;
 state=wr_device_http_update();now=(uint64_t)uptime()*1000;
 if(state==WR_DEVICE_UNAVAILABLE){fprintf(stream,"{\"error\":\"source_unavailable\",\"stage\":\"%s\"}",wr_device_http_failure_stage);return;}
 if(!wr_device_snapshot_json(&wr_device_http_cache.snapshot,wr_device_http_cache.epoch,wr_device_http_cache.sequence,
                             wr_device_http_json,sizeof(wr_device_http_json),&length)||!length){fputs("{\"error\":\"snapshot_unavailable\"}",stream);return;}
 /* Append cache metadata to a successfully serialized object only. */
 wr_device_http_json[length-1]=0;age=now>=wr_device_http_cache.collected_at?now-wr_device_http_cache.collected_at:0;
 fprintf(stream,"%s,\"cacheState\":\"%s\",\"collectionAgeMs\":%llu,\"stage\":\"%s\",\"sourceUpdatedAt\":",wr_device_http_json,
         state==WR_DEVICE_STALE?"stale":"current",(unsigned long long)age,
         state==WR_DEVICE_STALE?wr_device_http_failure_stage:"none");
 if(wr_device_http_cache.snapshot.source_updated_at)fprintf(stream,"%llu",(unsigned long long)wr_device_http_cache.snapshot.source_updated_at);
 else fputs("null",stream);
 fputc('}',stream);
}
#endif
