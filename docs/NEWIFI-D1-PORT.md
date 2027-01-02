# Lenovo Newifi D1 — порт на Linux 4.4.302

**Kernel baseline:** the canonical Builder registry selects Linux 4.4.302 for this board. Historical CI links below may point to the former `padavan-4.4.198` repository name; preserve them as evidence for those exact historical runs, not as the current build location.

Образи збирає [спільний workflow](../.github/workflows/mt7621-recipient-firmware.yml).
Він відтворює рецепт WR1200JS і прив'язує результат до плати за
[реєстром](../.internal/firmware/boards/boards.json). Тому склад служб, Classic, Band
Steering та 802.11v збігаються з відповідним профілем WR1200JS. Відмінності
обмежено обладнанням плати.

## Обладнання

| Властивість | Значення | Джерело |
|---|---|---|
| Флеш | SPI NOR 32 МіБ, межа TRX `0x1f30000` | SDK `configs/boards/NEWIFI` |
| Радіо | MT7603E і MT7612E, EEPROM `Factory+0x0` і `Factory+0x8000` | SDK, OpenWrt |
| Ethernet | WAN = PHY4, LAN1–LAN4 = PHY2, 1, 3, 0 | SDK, OpenWrt |
| USB | два порти | SDK |
| Кнопки | Reset GPIO 15, WPS GPIO 18 | SDK, OpenWrt |

Ідентифікатор продукту в SDK і назві TRX — `NEWIFI`.

Опис OpenWrt — [`mt7621_lenovo_newifi-d1.dts`, v24.10.5](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/dts/mt7621_lenovo_newifi-d1.dts).

## Межі перевірки

Run [№51631716220](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51631716220) успішно зібрав усі три профілі. [Розміри, SHA-256 і межі перевірок](evidence/MT7621-RECIPIENTS-2026-12-24.md).

CI перевіряє джерела, ефективний конфіг ядра, DTB, ROMFS і TRX. Приймання
завантажувачем, радіо, порти, кнопки, світлодіоди та USB на пристрої не
перевірено.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target the Lenovo Newifi D1 with 32 MiB SPI flash. The Newifi D2 and
Newifi Mini use different images.
Confirm the board and ensure you have a working recovery path before installing
any image.

- Standard provides the main and guest Wi-Fi networks.
- SQM adds CAKE, which starts disabled by default.
- IoT adds the isolated 2.4 GHz network. Apply changes and save the profile to
  storage. Reboot after IoT profile changes before changing the main or guest
  settings on the same radio.

[IoT instructions in English](WR1200JS-RA2-USER-GUIDE-EN.md) ·
[IoT instructions in Ukrainian](WR1200JS-RA2-USER-GUIDE-UK.md).

## Linux 4.4.302 image evidence

[CI build 69](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52184776105)
verified Standard, SQM and IoT from revision `163efc2bc20573f88d733cab46722d0f0d8f1fa5`.
The board ZIP and all entries in SHA256SUMS were verified locally.
The ZIP SHA-256 is `3df8f98ccd50b8c8f41057790c631394349bd131818505707747f8fb1178ddfd`.

## MAC addresses

The SDK read both the LAN and the WAN address from Factory `0xE006`, so both
interfaces had the same one. The port now reads LAN from `0xE000`, as
[OpenWrt](https://github.com/openwrt/openwrt/blob/3ea6125c501e3adc81227cc69fb9e28eec69f2b8/target/linux/ramips/dts/mt7621_lenovo_newifi-d1.dts)
does. After the upgrade the LAN address of the router changes. Not tested on hardware.
