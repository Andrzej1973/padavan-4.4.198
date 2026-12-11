#!/usr/bin/env python3
"""Wire USB/IP into the existing authenticated General Apply path."""
import argparse
from pathlib import Path
import re

p = argparse.ArgumentParser()
p.add_argument('source', type=Path)
p.add_argument('--config', type=Path, required=True)
a = p.parse_args()
if 'CONFIG_FIRMWARE_INCLUDE_USBIP=y' not in a.config.read_text().splitlines():
    raise SystemExit(0)
root = a.source / 'trunk/user'
pending = {}

def insert(name, anchor, addition):
    path = root / name
    text = pending.get(path, path.read_text())
    if text.count(anchor) != 1:
        raise SystemExit('USB/IP Apply anchor changed: ' + name)
    pending[path] = text.replace(anchor, addition + anchor)

# The complete profile uses all 64 event bits, including ZRAM and Stubby.
# Share the existing USB service transaction instead of allocating a collision.
path = root / 'httpd/common.h'
common, count = re.subn(r'(^#define\s+EVT_RESTART_SPOOLER\s+)1$', r'\g<1>25', path.read_text(), flags=re.M)
if count != 1:
    raise SystemExit('USB/IP USB service wait anchor changed')
pending[path] = common
insert('httpd/variables.c', '\t\t\t{"iperf3_enable", "", NULL, EVM_RESTART_IPERF3},',
       '#endif\n#if defined(APP_USBIP)\n'
       '\t\t\t{"usbip_enable", "", NULL, EVM_RESTART_SPOOLER},\n'
       '\t\t\t{"usbip_restore", "", NULL, EVM_RESTART_SPOOLER},\n'
       '#endif\n#if defined(APP_IPERF3)\n')
insert('rc/rc.c', '\t\t\trestart_usb_printer_spoolers();',
       '#if defined(APP_USBIP)\n'
       '\t\t\tif (eval("/usr/sbin/wr-usbip", "reconcile") != 0)\n'
       '\t\t\t\tlogmessage("USB/IP", "Apply failed; inspect service state and wr-usbip log");\n'
       '#endif\n')
page = 'www/n56u_ribbon_fixed/Advanced_Printer_others.asp'
def classic_switch(key, label):
    return f"""                                        <tr><th><label for="{key}_fake"><#{label}#></label></th><td>
                                            <div class="main_itoggle"><div id="{key}_on_of">
                                                <input type="checkbox" id="{key}_fake" <% nvram_match_x("General", "{key}", "1", "value=1 checked"); %><% nvram_match_x("General", "{key}", "0", "value=0"); %>>
                                            </div></div>
                                            <div style="position: absolute; margin-left: -10000px;">
                                                <input type="radio" value="1" name="{key}" id="{key}_1" class="input" <% nvram_match_x("General", "{key}", "1", "checked"); %>/><#checkbox_Yes#>
                                                <input type="radio" value="0" name="{key}" id="{key}_0" class="input" <% nvram_match_x("General", "{key}", "0", "checked"); %>/><#checkbox_No#>
                                            </div>
                                            <p class="help-block"><#{label}Note#></p>
                                        </td></tr>
"""

insert(page, "\tinit_itoggle('lprd_enable');",
       "\tinit_itoggle('usbip_enable');\n\tinit_itoggle('usbip_restore');\n")
insert(page, '                                        <tr><th><#WRUSBIPCore#>',
       classic_switch('usbip_enable', 'WRUSBIPEnable') +
       classic_switch('usbip_restore', 'WRUSBIPRestore'))
for filename, title, note in [
    ('EN.footer', 'Enable USB/IP server', 'Saved request, separate from observed process state. Apply starts or stops the server. Automatic export requires the separate restore setting. LAN clients may access exported devices; no per-user authentication is provided.'),
    ('UK.dict', 'Увімкнути сервер USB/IP', 'Збережене налаштування, окреме від фактичного стану процесу. Застосувати запускає або зупиняє сервер. Автоматичний експорт потребує окремого налаштування відновлення. Клієнти LAN можуть отримати доступ до експортованих пристроїв; автентифікації користувачів немає.'),
    ('RU.dict', 'Включить сервер USB/IP', 'Сохранённая настройка, отдельно от фактического состояния процесса. Применить запускает или останавливает сервер. Автоматический экспорт требует отдельной настройки восстановления. Клиенты LAN могут получить доступ к экспортированным устройствам; аутентификации пользователей нет.'),
]:
    path = root / 'www/dict' / filename
    text = path.read_text()
    if 'WRUSBIPEnable=' in text:
        raise SystemExit('USB/IP Apply labels already present')
    pending[path] = text.rstrip('\n') + '\nWRUSBIPEnable=' + title + '\nWRUSBIPEnableNote=' + note + '\n'
for filename,title,note in [
    ('EN.footer','Restore saved USB/IP exports','Default off. With the server enabled, Apply and server startup attempt the saved exports after identity and safety checks. This is a requested setting, not proof of successful export. Disabling restore does not detach existing exports; use guarded Unbind. Storage and NVRAM flash saves are separate.'),
    ('UK.dict','Відновлювати збережений USB/IP-експорт','Типово вимкнено. Коли сервер увімкнений, Застосувати та запуск сервера пробують відновити збережений експорт після перевірок пристроїв і безпеки. Це бажане налаштування, а не підтвердження експорту. Вимкнення відновлення не від’єднує чинний експорт; використайте захищене від’єднання. Запис сховища та NVRAM у флеш виконується окремо.'),
    ('RU.dict','Восстанавливать сохранённый USB/IP-экспорт','По умолчанию выключено. При включённом сервере Применить и запуск сервера пытаются восстановить сохранённый экспорт после проверки устройств и безопасности. Это желаемая настройка, а не подтверждение экспорта. Отключение восстановления не отсоединяет текущий экспорт; используйте защищённое отсоединение. Запись хранилища и NVRAM во флеш выполняется отдельно.'),
]:
    path=root/'www/dict'/filename
    pending[path]+='WRUSBIPRestore='+title+'\nWRUSBIPRestoreNote='+note+'\n'
for path, text in pending.items():
    path.write_text(text)
print('Prepared USB/IP General Apply event and EN/UK/RU requested-state control')
