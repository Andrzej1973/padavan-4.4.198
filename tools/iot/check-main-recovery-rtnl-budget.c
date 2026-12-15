/* Host contract for the main recovery escape (variant B).
 * Runs against the old header too: missing API or old behaviour is reported
 * as FAIL lines and a nonzero exit, never as a compile error. */
#include "main-open-recovery-owner.h"
#include "main-reopen-admission.h"
#include <stdio.h>

static int failures;
#define CHECK(cond, what) do { \
  if (cond) printf("ok    %s\n", what); \
  else { printf("FAIL  %s\n", what); failures++; } \
} while (0)

static void queued(struct wr_iot_main_recovery_owner *owner,
                   enum wr_iot_main_recovery_source source)
{
 wr_iot_main_recovery_init(owner);
 owner->device = (const void *)owner;
 owner->generation = 1; owner->open_token = 7;
 owner->source = source; owner->phase = WR_MAIN_OWNER_QUEUED;
 owner->deferred_owners = 1; owner->schedule_recorded = 1;
 owner->close_ticket_valid = source != WR_MAIN_RECOVERY_OPEN_ACQUIRED;
}

/* One reaper cycle as the reaper performs it: callback missed RTNL, join,
 * bounded requeue, accepted submission. */
static int rtnl_miss_cycle(struct wr_iot_main_recovery_owner *owner)
{
 if (!wr_iot_main_recovery_rtnl_unavailable(owner)) return 0;
 if (!wr_iot_main_recovery_requeue(owner, 3U, 1)) return 0;
 return wr_iot_main_recovery_schedule_result(owner, 1);
}

static void test_rtnl_miss_is_not_an_attempt(void)
{
 struct wr_iot_main_recovery_owner owner;
 unsigned int i;
 int requeued = 1;
 queued(&owner, WR_MAIN_RECOVERY_CLOSE_INCOMPLETE);
 CHECK(wr_iot_main_recovery_rtnl_unavailable(&owner) &&
       owner.phase == WR_MAIN_OWNER_RETAINED,
       "RTNL miss retains the owner");
 CHECK(owner.attempts == 0, "RTNL miss does not spend an execution attempt");
 /* Router log #1526: three misses at ~100 ms ended with attempts=3. */
 queued(&owner, WR_MAIN_RECOVERY_CLOSE_INCOMPLETE);
 for (i = 0; i < 3U && requeued; i++) requeued = rtnl_miss_cycle(&owner);
 CHECK(requeued, "three RTNL misses still allow a requeue (old code stops here)");
 CHECK(requeued && wr_iot_main_recovery_begin(&owner) &&
       owner.phase == WR_MAIN_OWNER_RUNNING && owner.attempts == 1,
       "after RTNL frees, the first real execution is attempt 1");
}

#ifdef WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES
static void test_rtnl_budget(void)
{
 struct wr_iot_main_recovery_owner owner;
 unsigned int i, total_ms = 0, cycles = 0;
 const unsigned int expected[] = {100, 200, 400, 800, 1600, 2000, 2000};
 int delays_ok = 1;
 for (i = 0; i < sizeof(expected) / sizeof(expected[0]); i++)
  delays_ok &= wr_iot_main_recovery_retry_delay_ms(i) == expected[i];
 CHECK(delays_ok, "reaper delay grows 100 ms -> 2 s cap");
 queued(&owner, WR_MAIN_RECOVERY_CLOSE_INCOMPLETE);
 while (wr_iot_main_recovery_rtnl_budget_left(&owner,
          WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES) && cycles < 1000U) {
  if (!rtnl_miss_cycle(&owner)) break;
  total_ms += wr_iot_main_recovery_retry_delay_ms(owner.rtnl_misses);
  cycles++;
 }
 CHECK(owner.rtnl_misses == WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES &&
       owner.attempts == 0,
       "budget is spent by RTNL misses only");
 CHECK(total_ms >= 30000U && total_ms <= 40000U,
       "RTNL budget covers about 30-40 s instead of ~0.3 s");
 CHECK(!wr_iot_main_recovery_rtnl_budget_left(&owner,
         WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES),
       "budget is bounded");
 CHECK(!wr_iot_main_recovery_allows_reopen(&owner, 0, 0, 0, 0),
       "reopen stays fenced while the owner is pending");
 owner.phase = WR_MAIN_OWNER_IDLE; owner.deferred_owners = 0;
 owner.device = 0; owner.generation = 0; owner.open_token = 0;
 owner.close_ticket_valid = 0; owner.attempts = 0;
 owner.schedule_recorded = 0;
 CHECK(!wr_iot_main_recovery_allows_reopen(&owner, 0, 0, 0, 0),
       "stale RTNL miss count also fences reopen");
 wr_iot_main_recovery_init(&owner);
 CHECK(owner.rtnl_misses == 0 &&
       wr_iot_main_recovery_allows_reopen(&owner, 0, 0, 0, 0),
       "init clears the RTNL budget");
}

static void test_open_takeover_contract(void)
{
 struct wr_iot_main_recovery_owner owner;
 queued(&owner, WR_MAIN_RECOVERY_CLOSE_INCOMPLETE);
 CHECK(wr_iot_main_recovery_open_takeover_wanted(&owner),
       "pending deferred close is offered to ndo_open");
 CHECK(!wr_iot_main_recovery_claim_inline(&owner, 1),
       "a still queued owner is not claimed before its work is canceled");
 CHECK(wr_iot_main_recovery_canceled_before_run(&owner, 1) &&
       !wr_iot_main_recovery_claim_inline(&owner, 0),
       "inline claim requires joined callbacks");
 CHECK(wr_iot_main_recovery_claim_inline(&owner, 1) &&
       owner.phase == WR_MAIN_OWNER_QUEUED && owner.schedule_recorded &&
       wr_iot_main_recovery_begin(&owner),
       "joined retained CLOSE_INCOMPLETE owner is claimed for one inline run");
 /* Exhausted owner from the router log: attempts=3, still claimable. */
 queued(&owner, WR_MAIN_RECOVERY_CLOSE_INCOMPLETE);
 owner.phase = WR_MAIN_OWNER_RETAINED; owner.attempts = 3;
 CHECK(wr_iot_main_recovery_claim_inline(&owner, 1),
       "exhausted owner is no longer a permanent latch");
 queued(&owner, WR_MAIN_RECOVERY_CLOSE_UNCERTAIN);
 owner.phase = WR_MAIN_OWNER_RETAINED;
 CHECK(!wr_iot_main_recovery_open_takeover_wanted(&owner) &&
       !wr_iot_main_recovery_claim_inline(&owner, 1),
       "stage-1 uncertain close is never replayed");
 queued(&owner, WR_MAIN_RECOVERY_OPEN_ACQUIRED);
 owner.phase = WR_MAIN_OWNER_RETAINED;
 CHECK(!wr_iot_main_recovery_claim_inline(&owner, 1),
       "acquired-open owner keeps its worker path");
 queued(&owner, WR_MAIN_RECOVERY_CLOSE_INCOMPLETE);
 owner.phase = WR_MAIN_OWNER_RETAINED;
 wr_iot_main_recovery_request_stop(&owner);
 CHECK(!wr_iot_main_recovery_open_takeover_wanted(&owner) &&
       !wr_iot_main_recovery_claim_inline(&owner, 1),
       "PCI removal stop request wins over ndo_open");
 queued(&owner, WR_MAIN_RECOVERY_CLOSE_INCOMPLETE);
 owner.phase = WR_MAIN_OWNER_RUNNING; owner.completed = 1;
 owner.module_pin_released = 1;
 CHECK(wr_iot_main_recovery_open_takeover_wanted(&owner) &&
       !wr_iot_main_recovery_claim_inline(&owner, 1),
       "completed owner awaiting reap is joined, not re-executed");
}
#endif

int main(void)
{
 test_rtnl_miss_is_not_an_attempt();
#ifdef WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES
 test_rtnl_budget();
 test_open_takeover_contract();
#else
 printf("FAIL  RTNL budget API missing (WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES)\n");
 printf("FAIL  ndo_open takeover API missing\n");
 failures += 2;
#endif
 if (failures) {
  printf("FAIL main recovery RTNL budget/takeover contract: %d failure(s)\n", failures);
  return 1;
 }
 puts("PASS main recovery RTNL budget/takeover contract: misses are not attempts, ~35 s bounded budget, exhausted owner claimable by ndo_open, uncertain/stopped owners excluded");
 return 0;
}
