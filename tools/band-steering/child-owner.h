#ifndef WR_BAND_CHILD_OWNER_H
#define WR_BAND_CHILD_OWNER_H
#include <sys/types.h>
/* Only a PID obtained when this caller spawned the actual steering daemon.
 * SIGCHLD is blocked only during bounded observation and its mask restored.
 * Caller must preserve status if the generic reaper runs before this call.
 * ECHILD/missing PID never proves radio OFF.
 * Zero means this specific child exited normally with daemon status 0:
 * both driver OFF acknowledgements. Never-enabled completion uses status 3.
 * Timeout keeps the PID for subsequent observation; no SIGKILL fallback. */
int wr_band_child_stop(pid_t *owned_pid, unsigned timeout_ms);
/* Register exactly one spawned daemon while SIGCHLD is blocked, before
 * restoring the pre-fork mask. The reaper records its waitpid status. */
int wr_band_child_track(pid_t pid);
void wr_band_child_reaped(pid_t pid, int status);
/* Fixed executable and argument list; success means spawned, not ready/active.
 * Caller must then await service/driver readiness and handle exec failure. */
int wr_band_child_spawn(pid_t *, const char *radio2g, const char *radio5g);
/* One bounded observation of our tracked live child and its authenticated
 * ACTIVE phase. Failure never discards ownership or proves driver OFF. */
int wr_band_child_ready(pid_t owned_pid);
/* Spawn and await ACTIVE from the tracked child. On failure preserve its PID
 * and exit record for verified stop/cleanup. Caller must not alter profiles
 * until cleanup confirms OFF. Maximum time is timeout_ms plus one 2s query. */
/* The daemon may spend 10 s querying both drivers and 5 s enabling them.
 * Allow one 2 s control observation interval after those phases. */
#define WR_BAND_START_TIMEOUT_MS 17000U
int wr_band_child_start_verified(pid_t *, const char *, const char *, unsigned timeout_ms);
/* Requires no existing owned child. Spawn fixed --quiesce and observe normal
 * exit0 (both OFF acknowledgements), without signalling the new process.
 * Timeout preserves ownership for later cleanup. No shell or SIGKILL. */
int wr_band_child_quiesce(pid_t *, const char *, const char *);
#endif
