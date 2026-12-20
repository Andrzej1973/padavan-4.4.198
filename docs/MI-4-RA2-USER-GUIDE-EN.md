# Xiaomi Mi Router 4 (R4) — isolated IoT Wi-Fi

**Not tested on hardware.** This guide describes the intended behavior of the R4 IoT profile based on build #39. Joining clients, persisting settings after reboot, and operation of the neighboring networks require device verification.

1. Open **Wireless → IoT (2.4 GHz)** in Classic. IoT is isolated from the main and guest Wi-Fi networks.
2. Set or clear **Enable IoT**. To change the network name, enter an SSID of up to 32 bytes. To replace the password, select the replacement option and enter 8–63 supported ASCII characters or 64 hexadecimal digits.
3. Press **Apply** and wait for the final status. This applies the profile to the current session. If IoT is OFF, the new SSID and password are used the next time it is enabled.
4. Press **Commit** and wait for confirmation. This saves the profile for the next boot.
5. Reconnect the client after changing the SSID or password. If the apply status is unknown, refresh the page and check the current state before retrying.

Save changes to the main or guest 2.4 GHz network and reboot to apply them while using the IoT profile. The corresponding build #39 code restricts restarting the shared radio while isolated ra2 is in use.
