# WR1200JS with the IoT network: changing 2.4 GHz Wi-Fi

For the WR1200JS Classic IoT image based on build #1704 (`58c7f218`). The procedure reflects this build. On #1704, a phone joined with the new password immediately after the change. Reconnection after reboot with the second password and checking the new Guest network name on the phone were still open. A standalone IoT SSID change and a password change while ra2 was off were also still open.
Ukrainian version: [WR1200JS-RA2-USER-GUIDE-UK.md](WR1200JS-RA2-USER-GUIDE-UK.md).

## Summary

| What you change | How it applies | Reboot |
|---|---|---|
| IoT network name or password | IoT page → Apply | not needed |
| IoT on or off | IoT page → Apply | not needed |
| IoT addresses | IoT page → Apply | not needed |
| Main 2.4 GHz network (name, password, channel…) | Apply on the 2.4 GHz page, then reboot the router | **needed** |
| Guest 2.4 GHz network | Apply on the Guest page, then reboot the router | **needed** |
| Band Steering | Apply, then reboot the router | **needed** |
| Anything on 5 GHz | as usual | not needed |

To keep IoT changes after a reboot, press **Commit** in the top bar of the IoT
page.

## IoT network

Open **Wireless → IoT (2.4 GHz)**.

### Change the name or password

1. Change the name (up to 32 bytes; a Cyrillic letter takes 2 bytes).
2. For a new password, choose to replace it and type it. The password is 8 to
   63 Latin letters, digits and symbols (no Cyrillic), or 64 hexadecimal
   characters. Otherwise the page refuses it and sends nothing.
3. Press **Apply**. The page shows steps `1/3`, `2/3`, `3/3`: store in RAM,
   IoT off, IoT on. Only the IoT network drops for a few seconds; Main, Guest
   and 5 GHz keep running.
4. Wait for "Applied. The IoT network is on." Reconnect IoT devices with the
   new name or password.
5. Press **Commit** at the top to keep the change after a reboot.

If IoT is off and you leave it off, the new name or password is only stored.
It takes effect when you turn IoT on.

### Turn on or off

Tick or untick "Enable IoT" and press Apply. Press Commit to keep the state
after a reboot.

## Main and Guest 2.4 GHz

With the IoT firmware the 2.4 GHz radio cannot safely be turned off and on
again: on #1696 that froze the whole router twice, including the internet and
the VPN. So the router does not restart the 2.4 GHz radio in this firmware.

What this means:

1. Change Main or Guest 2.4 GHz settings and press Apply. The settings are
   saved, but the radio keeps the old ones.
2. Reboot the router with the reboot button in the Web UI top bar. The new settings apply
   after the start.

The same holds for Band Steering and for turning the 2.4 GHz radio off (by
schedule or switch): until the reboot the radio keeps running as before. The
system log shows `2.4 GHz request path=… result=refused`.

## 5 GHz

Works as in stock Padavan: changes apply at once.

## If something goes wrong

- The IoT page says the request was not confirmed or the status is unknown: do
  not press Apply again. Reload the page and check the current state.
- IoT did not come back after a password change: reboot the router if the flash write was confirmed. It starts
  with the profile saved in flash.
- The router does not respond: power it off and on.
