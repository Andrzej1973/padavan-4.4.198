# IoT network (ra2) on the WR1200JS

For Padavan Classic with isolated 2.4 GHz IoT Wi-Fi and without CAKE/SQM. Open **Wireless → IoT (2.4 GHz)**.

## Turn IoT on or off, or change its SSID or password

1. Select **ON** or **OFF**. To rename the network, edit the SSID. To change the password, select the replacement option and enter the new password.
2. Click **Apply** and wait for the result. This updates the profile in RAM and applies it to the running system. For ON, the page should confirm that IoT is enabled. Changing the SSID or password can restart the shared 2.4 GHz radio and briefly disconnect clients on that band.
3. Click **Commit** and wait for confirmation that the IoT profile was written to flash and will take effect after reboot. The saved profile includes the selected ON or OFF state. If the save is unconfirmed, read the status again and resolve the result before rebooting.
4. Reboot the router and wait for management access to return. Wait for startup to finish before toggling or changing the main interface ra0 or the guest interface ra1.
5. Verify the selected state after startup. For **OFF**, the page should show IoT disabled and the SSID should be absent from the air. For **ON**, check that IoT is active. If a client is available, check that it can connect with the current password, receive a DHCP address and reach the Internet, and that access to the LAN and router management is blocked.

## Why a full reboot is required

ra0, ra1 and ra2 share the physical MT7603 radio. On build #1694, after ra2 was turned off, a new password was stored in RAM, and the ra1 SSID was changed, the rc service completed radio shutdown but refused restoration. The ORIGIN_CLOSE restoration path required IoT to be enabled and a resume flag that was absent with IoT off. The radio remained stopped until reboot. This explains the recorded incident on #1694. The owner reported that #1696 still requires a reboot after ra2 changes. [Radio restart investigation](https://github.com/Andrzej1973/padavan-4.4.198/blob/1e036a1c/docs/iot/WR1200JS-IOT-RESTART-GAPS.md)

A full boot initializes the driver again and loads the profile from flash. Once OFF has been saved and the router has restarted, ordinary ra0 and ra1 changes can use the normal Padavan Apply procedure while the ra2 profile remains off and unchanged.

## Verified on build #1696 (1e036a1c)

- **OFF.** The request reached phase 11. After a new boot, the log reported 'IoT boot: saved profile disabled'. ra2 remained DOWN and br-iot was absent.
- **ON.** On the first attempt, the router read the saved profile as disabled after reboot. The cause was undetermined. The repeat verified Apply, the flash save confirmation and a new boot ID separately. The log reported 'IoT boot: activation queued', then ra2 returned to br-iot with carrier=1. The IoT profile, network and firewall flags were active.
- **Management access.** After both successful cycles, ra0 had carrier=1 and SSH over WG2 was reachable. Closing ra2 during shutdown is consistent with normal service teardown. Check the final state after a new boot.
- **Test limits.** Persistence of ON and OFF was verified. The over-the-air SSID, client connection with a new password, DHCP, Internet access and isolation were not tested in this cycle.

**Editing both SSID and password on #1696.** The edit returned code 6 (stored_in_ram). After OFF reached phase 11, ra0, ra1 and ra2 remained DOWN. The UI reported no response to the IoT authorization request, and the flash write was unconfirmed. A full reboot restored ra0, ra2 and WG2 access. The old SSID remained in the web interface. Persistence of the new password was unverified. If this happens, read the operation status before repeating Apply. After recovery, check the SSID and, if a client is available, check connectivity without sharing the password.

**Repeat with OFF.** After Apply, the 2.4 GHz radio did not recover and Commit showed no confirmation. After reboot, the web interface showed the new SSID, ra2 remained off, and ra0 recovered. The new password was not verified.
