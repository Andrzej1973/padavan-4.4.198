# WR1200JS Wi-Fi runtime snapshots — 2026-12-27

Read-only diagnostics over WG2 reported Linux 4.4.302, kernel build time
2026-12-25 16:08:46 UTC. Times below use the router clock. No router
settings were changed.

| Observation | Earlier sample | Follow-up |
|---|---:|---:|
| Uptime | 19 h 46 min | 19 h 54 min |
| Load averages | 0.00 / 0.01 / 0.02 | 0.03 / 0.02 / 0.02 |
| 2.4 GHz TX success (ra0) | 25,546 | 94,603 |
| 2.4 GHz RX success (ra0) | 2,232,482 | 2,344,705 |
| 5 GHz TX success (rai0) | 1,990 | 2,180 |
| 5 GHz RX success (rai0) | 74,713 | 75,502 |

The radio counters are cumulative. The two bands show activity, with
substantially greater growth on 2.4 GHz. The counters do not identify
stations or prove movement of a station across bands. IoT had zero
DHCP leases in both samples. The reachable-neighbor probe was unavailable.

Band Steering was enabled and its process was present on both snapshots
with apply state 5. The retained syslog includes its start message at
16:26:54 on December 26. No application-level steering event for a client
was evident in the retained matches. At 12:19:25 on December 27 the 2.4 GHz
driver logged an `Aid == Wcid` assertion from `ap_assoc.c`. This is an
association-path event and does not identify the source band, destination
band or whether association succeeded. The earlier DDNS error 48 also
remains in the retained log.

To verify roaming, capture an association record for the same anonymized
station on the source band and then on the destination band. A matching
steering decision or BTM response is needed to attribute the move to
Band Steering. Raw router identifiers and logs are omitted from this report.

## Owner observation

The owner reported one connected Wi-Fi client. The same client was
initially on 2.4 GHz and subsequently appeared on 5 GHz. This confirms
the observed direction of the transition. Its trigger is undetermined.

A follow-up read-only sample at 12:23:26 showed uptime 19 h 56 min and
load averages 0.00 / 0.01 / 0.01. Cumulative TX success was 105,021 on
2.4 GHz and 2,189 on 5 GHz. These are radio totals, so they do not
identify the station or establish a steering decision.

## Follow-up at 12:26

The owner identified the sole Wi-Fi client as a Redmi phone and reported
that it returned from 5 GHz to 2.4 GHz. At 12:26:05 the router uptime was
19 h 59 min and load averages were 0.01 / 0.01 / 0.01.

Since the previous sample, cumulative successful TX on 2.4 GHz increased
from 105,021 to 117,517 and remained at 2,189 on 5 GHz. The 2.4 GHz
driver reported RSSI of -64 / -67 dBm and last TX/RX rates of MCS7/MCS5
at 20 MHz. These counters corroborate activity on 2.4 GHz. Client
identity and transition direction come from the owner's observation.
The retained log matches showed no new BTM or steering decision for
this return to 2.4 GHz.

The owner's client list identifies the sole Wi-Fi station by hostname
`REDMI-Note-15`. The entry confirms the reported client identity.
It does not include the radio band or a transition timestamp.

## Owner-supplied syslog

The supplied capture contains 605 lines, starting on December 26 at
16:26:33 (router clock). SHA-256:
`6a9a3d9e4d5593e58f3d504c87fe1f6478027599a97c88f5a79fe4a1bfd8f3ea`.

On December 27 the hardware-offload log reported drops on 2.4 GHz
(`ra0`) at 12:19:19, on 5 GHz (`rai0`) at 12:19:26 and again on
`ra0` at 12:20:48. The previously observed 2.4 GHz association-path
assertion appears at 12:19:25. The sequence is consistent with the
bands observed by the owner. The drop records carry no station
identifier, so they neither identify the Redmi nor establish the
time of either reassociation. The log contains no matching station
association, BTM request/response or steering decision for this client.
The raw attachment remains local.

## Driver association table readback

A later SSH snapshot queried both primary radio interfaces with
`iwpriv get_mac_table`. The binary table exposed a count byte of 1 on
`ra0` (2.4 GHz) and an empty count prefix on `rai0` (5 GHz), consistent
with counts of 1 and 0. The driver returns a binary structure and iwpriv
prints it as a string, so the entry and station MAC were not readable.
This snapshot confirms the observed client distribution, without
independently identifying the station or recording a transition.

The owner subsequently confirmed that the Redmi remained the only
Wi-Fi client. Together with the driver counts (one on 2.4 GHz, zero on
5 GHz), this identifies the station on 2.4 GHz for this snapshot.
