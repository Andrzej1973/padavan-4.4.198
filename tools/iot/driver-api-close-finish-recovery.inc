/* Staged synchronous finish-to-recovery bridge. Caller holds RTNL and adapter
 * lifetime across both locked operations. No competing API enter/finish for
 * this registration can run between them. Never schedule another task's close.
 * Success also requires the synchronous extra netdev put when no recovery runs.
 * Return never proves RF/reopen safety; handoff reports -1/no transfer, 0/queued,
 * 1/retained. Neither outcome authorizes isolation or lifetime-owner retirement. */
/* Diagnostics only: one nonsecret kernel line per refused synchronous CLOSE.
 * Host fixtures evaluate the same arguments without printing. */
#ifdef __KERNEL__
#define wr_iot_close_finish_diag(...) printk(KERN_WARNING __VA_ARGS__)
#else
static inline void wr_iot_close_finish_diag(const char *format,...){(void)format;}
#endif
/* Copy the completion predicate inputs under the adapter lock, print after. */
static void wr_iot_driver_close_finish_report(RTMP_ADAPTER *ad,PNET_DEV dev,
 const char *stage,int linux_status,int handoff)
{
 const struct wr_iot_driver_close_owner *o=&ad->wr_iot_close_owner;
 const struct wr_iot_interface_ref *r;ULONG flags=0;
 unsigned int consumed,completed,uncertain,netdev_held,module_held,operation,vendor;
 unsigned long serial,epoch,radio_epoch,retired,radio_serial;int busy;
 int found=0,phase=-1,close_stage=-1,reason=-1,verified=-1;
 unsigned long close_serial=0;unsigned int close_vendor=0;
 RTMP_IRQ_LOCK(&ad->wr_iot_transition_lock,flags);
 consumed=o->consumed;completed=o->reference_completed;uncertain=o->uncertain;
 netdev_held=o->netdev_held;module_held=o->module_held;
 operation=(unsigned int)o->ticket.operation;serial=o->ticket.serial;epoch=o->ticket.epoch;
 radio_epoch=ad->wr_iot_transition.epoch;retired=ad->wr_iot_transition.retired_serial;
 radio_serial=ad->wr_iot_transition.serial;busy=(int)ad->wr_iot_transition.busy;
 vendor=VIRTUAL_IF_NUM(ad);
 r=wr_iot_registry_find(ad->wr_iot_interface_refs,WDEV_NUM_MAX+1,dev,o->generation);
 if(r){
  found=1;phase=(int)r->phase;close_stage=(int)r->close_stage;
  reason=(int)r->close_uncertain_reason;verified=(int)r->close_verified_stage;
  close_serial=r->close_serial;close_vendor=r->close_vendor_count;
 }
 RTMP_IRQ_UNLOCK(&ad->wr_iot_transition_lock,flags);
 wr_iot_close_finish_diag("MT7603 IoT CLOSE finish %s: status=%d handoff=%d consumed=%u "
  "completed=%u uncertain=%u holds=%u/%u op=%u ticket=%lu/%lu radio=%lu/%lu/%lu busy=%d "
  "record=%d phase=%d stage=%d reason=%d verified=%d record_serial=%lu vendor=%u/%u\n",
  stage,linux_status,handoff,consumed,completed,uncertain,netdev_held,module_held,
  operation,epoch,serial,radio_epoch,radio_serial,retired,busy,
  found,phase,close_stage,reason,verified,close_serial,close_vendor,vendor);
}
static INT wr_iot_driver_close_finish_recover(RTMP_ADAPTER *ad,PNET_DEV dev,
 const void *task,int linux_status,int *handoff)
{
 ULONG flags=0;int matched,completed;
 if(!handoff)return 0;
 *handoff=-1;
 if(!ad||!dev||!task||task!=current)return 0;
 RTMP_IRQ_LOCK(&ad->wr_iot_transition_lock,flags);
 matched=ad->wr_iot_close_owner.active&&ad->wr_iot_close_owner.task==task&&
  ad->wr_iot_close_owner.device==dev&&!ad->wr_iot_close_owner.reference_completed&&
  !ad->wr_iot_close_owner.uncertain;
 RTMP_IRQ_UNLOCK(&ad->wr_iot_transition_lock,flags);
 if(!matched){
  wr_iot_driver_close_finish_report(ad,dev,"owner mismatch",linux_status,*handoff);
  return 0;
 }
 completed=wr_iot_driver_close_request_finish(ad,dev,task,linux_status);
 if(completed){
  /* Return only our synchronous extra hold; never invent recovery receipt. */
  if(wr_iot_driver_close_synchronous_put(ad,dev)!=0){
   wr_iot_driver_close_finish_report(ad,dev,"synchronous put refused",linux_status,*handoff);
   return 0;
  }
 }else{
  *handoff=wr_iot_driver_close_recovery_submit(ad,dev);
  /* Match the existing MBSS handoff: a retained worker needs the bounded
   * retry/poll caller as well. Failure never reverses accepted ownership. */
  if(*handoff>=0&&wr_iot_mbss_poll_schedule(ad)!=0)*handoff=1;
  wr_iot_driver_close_finish_report(ad,dev,"reference not completed",linux_status,*handoff);
 }
 return completed;
}
