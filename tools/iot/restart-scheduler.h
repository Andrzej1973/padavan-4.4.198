#ifndef WR_IOT_RESTART_SCHEDULER_H
#define WR_IOT_RESTART_SCHEDULER_H
#include <stdint.h>
/* PID1 process-context only. One stable private resume owner, no mailbox input.
 * This module alone installs no RC main-loop or restart entrypoint hook. */
int wr_iot_restart_scheduler_begin(const unsigned char *,unsigned long long);
/* Process context: fresh nonblocking entropy/monotonic identity only after
 * physical RELEASE. Refusal never invokes the restore owner. A failed begin
 * can retain ownership; inspect pending rather than retrying with another ID. */
int wr_iot_restart_scheduler_begin_fresh(void);
int wr_iot_restart_scheduler_pending(void);
int wr_iot_restart_scheduler_step(void);
int wr_iot_restart_scheduler_shutdown(const char *,unsigned long long);
enum wr_iot_restart_retirement {
 WR_RESTART_NOT_RETIRED, WR_RESTART_COMPLETED,
 WR_RESTART_CANCELLED, WR_RESTART_SHUTDOWN_HANDOFF
};
/* Any nonzero result releases the scheduler context; only COMPLETED
 * confirms that the radio restart finished successfully. */
int wr_iot_restart_scheduler_retire(void);
/* Return the captured physical ticket once, only on retirement. */
int wr_iot_restart_scheduler_retire_ticket(uint64_t *ticket);
/* Before acquiring a new physical fence: reuse idle storage, or retire only
 * a consumed terminal owner using the complete resource/admission verifier.
 * off_admission=1 only for a validated new physical OFF intent: it may discard
 * a fully released unsuccessful tail without claiming restart completion. */
int wr_iot_restart_scheduler_prepare(int off_admission);
int wr_iot_restart_scheduler_unowned(void);
#endif
