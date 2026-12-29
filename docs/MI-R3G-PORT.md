# Xiaomi Mi Router 3G (R3G) — порт на Linux 4.4.302

**Kernel baseline:** the canonical Builder registry selects Linux 4.4.302 for this board. Historical CI links below may point to the former `padavan-4.4.198` repository name; preserve them as evidence for those exact historical runs, not as the current build location.

Образи збирає [спільний workflow](../.github/workflows/mt7621-recipient-firmware.yml).
Він відтворює рецепт WR1200JS і прив'язує результат до плати за
[реєстром](../.internal/firmware/boards/boards.json). Тому склад служб, Classic, Band
Steering та 802.11v збігаються з відповідним профілем WR1200JS. Відмінності
обмежено обладнанням плати.

## Обладнання

| Властивість | Значення | Джерело |
|---|---|---|
| Флеш | NAND 128 МіБ, межа TRX `0x1400000` | SDK `configs/boards/MI-R3G` |
| Радіо | MT7603E і MT7612E, EEPROM `Factory+0x0` і `Factory+0x8000` | SDK, OpenWrt |
| Ethernet | WAN = PHY1, LAN1 = PHY3, LAN2 = PHY2 | SDK, OpenWrt |
| USB | один порт, живлення GPIO 12 | SDK, OpenWrt |
| Кнопка Reset | GPIO 18 | SDK, OpenWrt |

OpenWrt читає MAC LAN з `Factory+0xe006`, а WAN з `Factory+0xe000`. SDK Padavan
робить навпаки. Порядок SDK залишено без змін, його треба звірити на пристрої.
Цей профіль не підходить для R3G v2 з флешем SPI: для неї є
[окремий порт](MI-R3GV2-PORT.md).

Опис OpenWrt — [`mt7621_xiaomi_mi-router-3g.dts`, v24.10.5](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/dts/mt7621_xiaomi_mi-router-3g.dts).

## Межі перевірки

Run [№51631716220](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51631716220) успішно зібрав усі три профілі. [Розміри, SHA-256 і межі перевірок](evidence/MT7621-RECIPIENTS-2026-12-24.md).

CI перевіряє джерела, ефективний конфіг ядра, DTB, ROMFS і TRX. Приймання
завантажувачем, радіо, порти, кнопки, світлодіоди та USB на пристрої не
перевірено.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target the Xiaomi Mi Router 3G with 128 MiB NAND flash. They do not
fit the Mi Router 3G v2, which uses SPI flash.
Confirm the board and ensure you have a working recovery path before installing
any image.

- Standard provides the main and guest Wi-Fi networks.
- SQM adds CAKE, which starts disabled by default.
- IoT adds the isolated 2.4 GHz network. Apply changes and save the profile to
  storage. Reboot after IoT profile changes before changing the main or guest
  settings on the same radio.

[IoT instructions in English](WR1200JS-RA2-USER-GUIDE-EN.md) ·
[IoT instructions in Ukrainian](WR1200JS-RA2-USER-GUIDE-UK.md).
