/* ndo_open takeover (escape layer). An exhausted or still pending deferred
 * last-user close no longer latches ra0 closed: the next ndo_open joins both
 * callbacks and finishes the exact retained ticket inline.
 * Isolated candidate only; not runtime verified. */
/* ndo_open holds RTNL. Neither callback blocks on RTNL: the worker only
 * trylocks and the reaper joins the worker and returns a netdev hold, so
 * both joins below are bounded. The continuation then runs under RTNL, as
 * the vendor ndo_stop does. This function never releases RTNL. */
static void wr_iot_main_recovery_open_takeover(PRTMP_ADAPTER adapter)
{
 struct wr_iot_main_recovery_owner *owner;
 ULONG flags;
 int wanted, canceled, claimed, completed, rtnl_released = 0, result = 1;
 unsigned int phase, source, attempts, rtnl_misses;

 if (!adapter) return;
 owner = &adapter->wr_iot_main_recovery;
 RTMP_IRQ_LOCK(&adapter->wr_iot_transition_lock, flags);
 wanted = wr_iot_main_recovery_open_takeover_wanted(owner);
 RTMP_IRQ_UNLOCK(&adapter->wr_iot_transition_lock, flags);
 if (!wanted) return;
 cancel_delayed_work_sync(&adapter->wr_iot_main_recovery_reap_work);
 canceled = cancel_work_sync(&adapter->wr_iot_main_recovery_work);
 RTMP_IRQ_LOCK(&adapter->wr_iot_transition_lock, flags);
 if (canceled)
  wr_iot_main_recovery_canceled_before_run(owner, 1);
 claimed = wr_iot_main_recovery_claim_inline(owner, 1);
 RTMP_IRQ_UNLOCK(&adapter->wr_iot_transition_lock, flags);
 if (claimed)
  result = wr_iot_main_recovery_execute_mode(adapter, &rtnl_released, 1);
 completed = wr_iot_main_recovery_join_complete(adapter);
 RTMP_IRQ_LOCK(&adapter->wr_iot_transition_lock, flags);
 phase = owner->phase;
 source = owner->source;
 attempts = owner->attempts;
 rtnl_misses = owner->rtnl_misses;
 RTMP_IRQ_UNLOCK(&adapter->wr_iot_transition_lock, flags);
 printk(KERN_WARNING "MT7603 main recovery taken over by open: claimed=%d result=%d completed=%d phase=%u source=%u attempts=%u rtnl_misses=%u\n",
   claimed, result, completed, phase, source, attempts, rtnl_misses);
}
