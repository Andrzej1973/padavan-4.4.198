# ASUS RT-N56U B1 port

The development recipe uses the WR1200JS Classic Standard, SQM and IoT
profiles on Linux 4.4.302. The recipient workflow compiles with ccache
and verifies the image and its service reports. B1 is selectable in
the recipient workflow. The shared firmware bundle admits it after
candidate verification.

B1 has an MT7621, 16 MiB SPI NOR, two USB 2.0 ports, and MT7603E/MT7612E
radios. The Padavan layout reserves the last 256 KiB for Storage and
limits firmware at offset 0x50000 to 0xf70000 bytes. The EEPROM offsets
relative to Factory are 0x0 and 0x8000. Wired WAN uses Factory 0x4 and
LAN uses 0x8004. WAN uses PHY port 4 and LAN ports are 3, 2, 1, 0.
The [pinned Padavan donor](../reference/boards/asus-rt-n56u/SOURCE.json)
provides the board parameters and the
[OpenWrt B1 device tree](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/dts/mt7621_asus_rt-n56u-b1.dts)
corroborates the hardware mapping.

Check the decoded DTB, both radio modules and Band Steering, USB
control and services, model ID, flash limits and checksums for all
three images. Stock bootloader acceptance and runtime wiring require
physical validation.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

- **Standard:** main and guest Wi-Fi.
- **SQM:** CAKE is OFF by default. Configure bandwidth and explicitly enable SQM in the Classic traffic settings if needed.
- **IoT:** open **Wireless → IoT (2.4 GHz)**. Set the desired state, SSID or password and choose **Apply**. Wait for the result, then choose **Commit** to persist the profile. Reconnect clients after credentials change. When editing main or guest settings on the shared 2.4 GHz radio, save them and reboot to apply. If the IoT status is unknown, refresh and check the current state before retrying.

Verify the package against SHA256SUMS before selecting the model and profile. Stock loader acceptance and installation remain unverified.

Check the hardware label for **RT-N56U B1** before choosing an image.
