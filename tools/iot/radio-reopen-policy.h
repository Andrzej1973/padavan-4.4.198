#ifndef WR_IOT_RADIO_REOPEN_POLICY_H
#define WR_IOT_RADIO_REOPEN_POLICY_H
/* #1696 on WR1200JS: after the owned IoT physical stop ("MT7603 checked
 * radio-off"), turning the 2.4 GHz radio on again froze the whole router
 * twice (17.12.2026, docs/iot/WR1200JS-IOT-RESTART-GAPS.md). Until the driver
 * reopen is fixed, RC refuses every 2.4 GHz restart or radio OFF that would
 * take that stop and reopen. The radio keeps running; Main/Guest settings
 * saved by the WebUI apply at the next boot. Paths that were already NATIVE
 * (stock Padavan code) are unchanged. Fixtures that exercise the retained
 * owned paths define this as 1. */
#ifndef WR_IOT_RADIO_REOPEN_ALLOWED
#define WR_IOT_RADIO_REOPEN_ALLOWED 0
#endif
#endif
