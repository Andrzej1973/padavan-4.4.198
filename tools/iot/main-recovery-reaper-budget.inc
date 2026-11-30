/* Budgeted main recovery reaper (escape layer; replaces the reviewed reaper).
 * RTNL misses are not execution attempts: they spend the separate
 * WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES budget with a growing delay.
 * Isolated candidate only; not runtime verified. */
VOID wr_iot_main_recovery_reap_work_fn(struct work_struct *work)
{
 PRTMP_ADAPTER adapter;
 struct wr_iot_main_recovery_owner *owner;
 ULONG flags;
 int reschedule = 0, accepted, warn_retained = 0;
 unsigned int phase = 0, source = 0, attempts = 0, failed_submissions = 0;
 unsigned int rtnl_misses = 0;
 if (!work) return;
 adapter = container_of(to_delayed_work(work), RTMP_ADAPTER,
                        wr_iot_main_recovery_reap_work);
 /* Join the main callback without canceling accepted recovery work.
  * The callback uses a nonblocking RTNL acquisition. */
 flush_work(&adapter->wr_iot_main_recovery_work);
 if (wr_iot_main_recovery_join_complete(adapter)) return;
 owner = &adapter->wr_iot_main_recovery;
 RTMP_IRQ_LOCK(&adapter->wr_iot_transition_lock, flags);
 if (!owner->stop_requested && owner->phase == WR_MAIN_OWNER_RETAINED &&
     wr_iot_main_recovery_rtnl_budget_left(owner,
       WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES) &&
     wr_iot_main_recovery_requeue(owner,
       WR_IOT_MAIN_RECOVERY_MAX_ATTEMPTS, 1)) {
  accepted = schedule_work(&adapter->wr_iot_main_recovery_work);
  wr_iot_main_recovery_schedule_result(owner, accepted);
 }
 if (!owner->stop_requested && owner->deferred_owners &&
     (owner->phase == WR_MAIN_OWNER_QUEUED ||
      owner->phase == WR_MAIN_OWNER_RETAINED) &&
     owner->attempts < WR_IOT_MAIN_RECOVERY_MAX_ATTEMPTS &&
     owner->failed_submissions < WR_IOT_MAIN_RECOVERY_MAX_ATTEMPTS -
                                 owner->attempts &&
     wr_iot_main_recovery_rtnl_budget_left(owner,
       WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES))
  reschedule = schedule_delayed_work(
    &adapter->wr_iot_main_recovery_reap_work,
    msecs_to_jiffies(wr_iot_main_recovery_retry_delay_ms(
      owner->rtnl_misses)) + 1);
 warn_retained = !reschedule && owner->deferred_owners &&
                 !owner->stop_requested;
 if (warn_retained) {
  phase = owner->phase;
  source = owner->source;
  attempts = owner->attempts;
  failed_submissions = owner->failed_submissions;
  rtnl_misses = owner->rtnl_misses;
 }
 RTMP_IRQ_UNLOCK(&adapter->wr_iot_transition_lock, flags);
 if (warn_retained)
  printk(KERN_WARNING "MT7603 main recovery reaper stopped with retained owner: phase=%u source=%u attempts=%u failed_submissions=%u rtnl_misses=%u; next ra0 open retries inline\n",
    phase, source, attempts, failed_submissions, rtnl_misses);
}
