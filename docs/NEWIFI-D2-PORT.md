# D-Team Newifi D2 — порт на Linux 4.4.302

**Kernel baseline:** the canonical Builder registry selects Linux 4.4.302 for this board. Historical CI links below may point to the former `padavan-4.4.198` repository name; preserve them as evidence for those exact historical runs, not as the current build location.

Образи збирає [спільний workflow](../.github/workflows/mt7621-recipient-firmware.yml).
Він відтворює рецепт WR1200JS і прив'язує результат до плати за
[реєстром](../.internal/firmware/boards/boards.json). Тому склад служб, Classic, Band
Steering та 802.11v збігаються з відповідним профілем WR1200JS. Відмінності
обмежено обладнанням плати.

## Обладнання

| Властивість | Значення | Джерело |
|---|---|---|
| Флеш | SPI NOR 32 МіБ, межа TRX `0x17b0000` | SDK `configs/boards/NEWIFI3` |
| Радіо | MT7603E і MT7612E, EEPROM `Factory+0x0` і `Factory+0x8000` | OpenWrt |
| Ethernet | WAN = PHY4, LAN1–LAN4 = PHY3, 2, 1, 0 | SDK, OpenWrt |
| USB | один порт | SDK |
| Кнопки | Reset GPIO 3, WPS GPIO 7 | SDK, OpenWrt |

Ідентифікатор продукту в SDK і назві TRX — `NEWIFI3`. Відмінності від конфігурації
ядра SDK записано в [реєстрі плат](../.internal/firmware/boards/boards.json): увімкнено
MACVLAN і WireGuard, а зміщення RF задано відносно Factory. Для флешу 32 МіБ
увімкнено виправлення перезавантаження `CONFIG_32M_REBOOT_FIXUP`.

Опис OpenWrt — [`mt7621_d-team_newifi-d2.dts`, v24.10.5](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/dts/mt7621_d-team_newifi-d2.dts).

## Межі перевірки

Run [№51631716220](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51631716220) успішно зібрав усі три профілі. [Розміри, SHA-256 і межі перевірок](evidence/MT7621-RECIPIENTS-2026-12-24.md).

CI перевіряє джерела, ефективний конфіг ядра, DTB, ROMFS і TRX. Приймання
завантажувачем, радіо, порти, кнопки, світлодіоди та USB на пристрої не
перевірено.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target the Newifi D2 with 32 MiB SPI flash. The Newifi D1 and Newifi
Mini use different images.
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

[CI build 70](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52184843003)
verified Standard, SQM and IoT from revision `ac46e6aa9a1e5c87524c12cb51ac1162887ef688`.
The TRX sizes were 13,701,301, 13,736,079 and 14,027,975 bytes, respectively.
The locally assembled ZIP passed SHA256SUMS verification. Its SHA-256 is
`0c38b07c977c63bbbf974b16e8f42540c7942f0b1f6083dbe6450dfa532596e8`.
