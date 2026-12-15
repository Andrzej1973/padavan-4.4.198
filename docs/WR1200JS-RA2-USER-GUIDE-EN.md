# IoT network (ra2) on the WR1200JS

This guide applies to Padavan Classic with isolated 2.4 GHz IoT Wi-Fi and without CAKE/SQM. Open **Wireless → IoT (2.4 GHz)**.

## Reboot after every ra2 change

On the current test firmware, every ra2 state or configuration change, including ON, OFF, SSID, and password, requires the full sequence: click **Apply**, wait for completion, click **Commit**, wait for the settings to be saved, then reboot the router. Wait for startup to finish before toggling ra0 or ra1 or changing their settings. After startup, verify the selected IoT state and test the new password if IoT is enabled.

The owner confirmed that the radio recovery issue after ra2 changes persists on the tested firmware. Turning ra2 off is itself a change: apply OFF, save the profile, and reboot. After that, while ra2 remains off and its settings are unchanged, ordinary ra0 and ra1 changes can use the normal Padavan Apply procedure without an additional reboot.

ra0 (main), ra1 (guest), and ra2 (IoT) are virtual interfaces on the same physical MT7603 2.4 GHz radio. A change to ra0 or ra1 can reinitialize the shared radio. On the router, operating ra0 or ra1 after a ra2 change without rebooting has been observed to cause a radio hang. The working hypothesis is that the next operation encounters inconsistent state between the Wi-Fi control service (rc) and the driver after the preceding change. The exact root cause is still unconfirmed.

**Commit** saves the profile to flash. A full reboot initializes the driver and radio again and loads the saved profile. The radio restart that can occur during **Apply** does not replace this step.

## Keep IoT off after reboot

1. Set IoT to **OFF**, then click **Apply**.
2. Wait for the change to finish applying.
3. Click **Commit** at the top of the page and wait for the settings to be saved.
4. Reboot the router. After it starts, check that the IoT page shows **OFF** and that the IoT SSID is absent from the list of available Wi-Fi networks.

**Apply** sets the desired state in RAM and starts applying it. **Commit** saves the profile with the **OFF** state to flash memory. At startup, the router reads that saved profile. When verifying the firmware on the router, also check that the ra2 interface is inactive and that the IoT SSID is no longer broadcast.

## Turn IoT on

Set IoT to **ON**, click **Apply**, and wait for the change to finish. Check that a device can connect to the IoT SSID. Click **Commit** and reboot the router.

## Change the SSID or password

Enter the new SSID, or select the option to replace the password and enter the new password. Click **Apply**. Changing the SSID or password restarts the 2.4 GHz radio, so clients on that band may briefly lose their connection. Once the restart finishes, connect an IoT device using the updated settings and click **Commit** and reboot the router.