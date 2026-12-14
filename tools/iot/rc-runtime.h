#ifndef WR_IOT_RC_RUNTIME_H
#define WR_IOT_RC_RUNTIME_H
#include <signal.h>
struct wr_iot_rc_view_hooks {
 void (*init)(void);
 int (*ready_fd)(void);
 unsigned int (*delay_ms)(void);
 void (*step)(void);
};
int wr_iot_rc_runtime_register_view(const struct wr_iot_rc_view_hooks *);
/* Called only from PID1's existing main-loop wait, never a signal handler.
 * Existing SIGUSR1/SIGALRM flag handling stays in the vendor loop. */
struct wr_iot_control_request;
struct wr_iot_physical_stop_request;
/* Historical successful OFF receipt only, not current DOWN or ON permission. */
int wr_iot_rc_radio_off_receipt(struct wr_iot_physical_stop_request *);
/* Snapshot-prepared OFF profile file receipt, tied to exact physical receipt.
 * Caller retains service guard; no loaded-PMK or current DOWN assertion. */
int wr_iot_rc_radio_off_profile_current(const struct wr_iot_physical_stop_request *);
struct wr_iot_on_generation;
/* Pre-UP rollback only: caller has just proved fresh DOWN and RAM OFF under
 * the retained admission/guard. No physical receipt or loaded-key mutation. */
int wr_iot_rc_radio_on_rollback_receipt(const struct wr_iot_on_generation *);
/* Private process-context admission only; no stock/UI OFF entry binding.
 * Terminal owner retained for the future verified SDK follow-up consumer. */
int wr_iot_rc_radio_off_begin(const struct wr_iot_control_request *,int);
/* 2.4 GHz restart composed as owned OFF, then the saved-profile ON entry
 * after the OFF receipt. Carries the band-steering restart ticket; reports
 * completion once. Caller released its service guard. 1: owned. */
int wr_iot_rc_restart_compose_begin(const struct wr_iot_control_request *,int);
void wr_iot_rc_wait(const sigset_t *,const volatile int *,const volatile int *);
#endif
