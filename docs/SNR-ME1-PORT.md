# SNR-CPE-ME1 — аудит порту Linux 4.4.198

**Стан** — початковий аудит джерел. **NOT TESTED ON HARDWARE**.
Робоча гілка `codex/snr-me1-port` від `c81a09c720`. Порт розпочато
після публікації трьох профілів ASUS RT-AC1200GU.

## Плата та джерела

- Nilabsent Padavan 3.4 має профіль `SNR/SNR-ME1` з MT7621, MT7603E на 2,4 ГГц і MT7610E на 5 ГГц. Донор вимагає single MAC mode, один USB і прапорець `BOARD_SNRME1`. Профіль містить власні board.h, board.mk, kernel config і таблицю розділів. [Маніфест донора](../reference/boards/nilabsent-padavan-ng/SOURCE.json)
- OpenWrt v24.10.5 підтверджує MT7603EN на PCIe0 та MT7610EN на PCIe1, GPIO 14 для Reset, GPIO 13 для USB LED і GPIO 17 для живлення USB. У Factory калібрування лежить за `0x0` і `0x8000`, MAC LAN і WAN за `0xe000` і `0xe006`. У DTS WAN під'єднано до PHY4 через GMAC1. Потрібно звірити з single MAC mode та перевірити відповідність нумерації портів у Linux 4.4.198. [DTS OpenWrt v24.10.5](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/dts/mt7621_snr_snr-cpe-me1.dts)
- Донор Padavan виділяє 16 МіБ адресного простору у таблиці розділів, хоча його конфіг ядра має `CONFIG_RT2880_FLASH_32M=y`. OpenWrt описує SPI NOR GD25Q128 на 16 МіБ. За Padavan-розміткою Bootloader і Factory мають бути захищені, Firmware починається з `0x50000` і має межу `0xf70000`, останні `0x40000` залишаються під Storage. Потрібно звірити ємність, середовище U-Boot, точний формат штатного образу та допустимі межі запису. [Дані плати](https://deviwiki.com/wiki/NAG_SNR-CPE-ME1)

## Реалізація та перевірки

1. Створити окремі board.h, board.mk, DTS, Kconfig і конфіг збірки. Звірити джерела MAC і калібрування, обидва радіодрайвери, режим комутатора та USB.
2. Зібрати Classic Standard, SQM із заводським OFF та ізольований IoT, якщо це підтверджують можливості драйвера MT7603E. Перевірити паритет служб WR1200JS. Підтвердити Band Steering на обох драйверах, включно з MT7610E, перш ніж додати його до образу.
3. Підключити незалежний рецепт із `workflow_call` та окремим `ccache` для кожного профілю. Перевірити ідентичність моделі, розмітку, CRC, ROMFS, контрольні суми, спільну ревізію та ZIP у Router firmware bundle. [Правила для портів](PORT-BUILD-REGRESSION-RULES.md)
4. Після програмної перевірки опублікувати окремий pre-release із SHA-256 та позначкою **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**. Приймання штатним завантажувачем і робота пристрою залишаються неперевіреними.
