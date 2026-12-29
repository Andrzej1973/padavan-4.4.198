#!/usr/bin/env python3
"""Firmware upgrade page note: recovery per bootloader, with working links.

Upstream FW_n2 tells the user to run "ASUS Firmware Restoration" from a CD.
WR1200JS owners may instead have the Breed bootloader. The note becomes:
1. settings kept during the upgrade (FW_n1, unchanged);
2. bootloader with the ASUS rescue mode: link to the ASUS rescue-mode page,
   which also leads to the utility download;
3. Breed bootloader: how to open its web recovery, and a link to the Breed
   image kept in this repository (bootloaders/breed).

Source only; `--verify-image` checks the shipped dictionaries and page.

Neither note fits a router with the TP-Link bootloader, so `--tplink` replaces
both in the prepared source, and checks its own text with `--verify-image`.
"""
import argparse
from pathlib import Path

ASUS = 'https://www.asus.com/support/faq/1000814/'
BREED = ('https://github.com/Andrzej1973/padavan-classic-builder/tree/'
         'breed-mt7621-pbr-m1-r1337/bootloaders/breed')
LINK = '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>'

NOTES = {
    'EN': (
        'If the upgrade fails and the bootloader has the ASUS rescue mode, the router '
        'enters it automatically and the power LED blinks slowly. Restore the firmware '
        'with ' + LINK % (ASUS, 'ASUS Firmware Restoration') + '.',
        'With the Breed bootloader: hold Reset while switching the power on, release it '
        'after a few seconds, open http://192.168.1.1 and upload the firmware in the '
        'Breed web interface. ' + LINK % (BREED, 'Download Breed') + ' (MT7621, r1337).'),
    'UK': (
        'Якщо оновлення не вдалося, а завантажувач має аварійний режим ASUS, '
        'маршрутизатор переходить у нього автоматично, і індикатор живлення повільно '
        'блимає. Відновіть прошивку утилітою ' + LINK % (ASUS, 'ASUS Firmware Restoration') + '.',
        'Із завантажувачем Breed: утримуючи Reset, увімкніть живлення, відпустіть кнопку '
        'через кілька секунд, відкрийте http://192.168.1.1 і завантажте прошивку у '
        'веб-інтерфейсі Breed. ' + LINK % (BREED, 'Завантажити Breed') + ' (MT7621, r1337).'),
    'RU': (
        'Если обновление не удалось, а загрузчик имеет аварийный режим ASUS, '
        'маршрутизатор переходит в него автоматически, и индикатор питания медленно '
        'мигает. Восстановите прошивку утилитой ' + LINK % (ASUS, 'ASUS Firmware Restoration') + '.',
        'С загрузчиком Breed: удерживая Reset, включите питание, отпустите кнопку через '
        'несколько секунд, откройте http://192.168.1.1 и загрузите прошивку в '
        'веб-интерфейсе Breed. ' + LINK % (BREED, 'Скачать Breed') + ' (MT7621, r1337).'),
}
TPLINK_NOTES = {
    'EN': (
        'If the upgrade fails, use the TFTP recovery of the stock TP-Link bootloader: give the '
        'computer the address 192.168.0.66, serve tp_recovery.bin of this firmware by TFTP, '
        'hold Reset while switching the power on and release it after about 7 seconds.',
        'The upgrade takes only the .bin file for this router. No Breed bootloader is confirmed '
        'for it: do not replace the stock bootloader.'),
    'UK': (
        'Якщо оновлення не вдалося, скористайтеся TFTP-відновленням заводського завантажувача '
        'TP-Link: призначте комп’ютеру адресу 192.168.0.66, роздайте через TFTP файл '
        'tp_recovery.bin цієї прошивки, утримуючи Reset, увімкніть живлення й відпустіть кнопку '
        'приблизно через 7 секунд.',
        'Для оновлення підходить лише файл .bin для цього роутера. Перевіреного завантажувача '
        'Breed для нього немає: не замінюйте заводський завантажувач.'),
    'RU': (
        'Если обновление не удалось, используйте TFTP-восстановление заводского загрузчика '
        'TP-Link: назначьте компьютеру адрес 192.168.0.66, раздайте через TFTP файл '
        'tp_recovery.bin этой прошивки, удерживая Reset, включите питание и отпустите кнопку '
        'примерно через 7 секунд.',
        'Для обновления подходит только файл .bin для этого роутера. Проверенного загрузчика '
        'Breed для него нет: не заменяйте заводской загрузчик.'),
}
SOURCES = {'EN': 'EN.footer', 'UK': 'UK.dict', 'RU': 'RU.dict'}
PAGE_OLD = '                                            <li><#FW_n2#></li>\n'
PAGE_NEW = PAGE_OLD + '                                            <li><#FW_n3#></li>\n'


def rewrite(text, name, note2, note3):
    lines = text.split('\n')
    found = [i for i, line in enumerate(lines) if line.startswith('FW_n2=')]
    if len(found) != 1 or any(line.startswith('FW_n3=') for line in lines):
        raise SystemExit(name + ': expected one FW_n2 and no FW_n3; fresh source required')
    if not lines[found[0]].rstrip().endswith('Firmware Restoration utility on the CD to do system recovery.'
                                              if name == 'EN.footer' else 'ASUS Firmware Restoration.'):
        raise SystemExit(name + ': FW_n2 text changed; fresh source required')
    lines[found[0]] = 'FW_n2=' + note2
    lines.insert(found[0] + 1, 'FW_n3=' + note3)
    return '\n'.join(lines)


def apply(root):
    www = root / 'trunk/user/www'
    for language, filename in SOURCES.items():
        path = www / 'dict' / filename
        text = path.read_text(encoding='utf-8')
        path.write_text(rewrite(text, filename, *NOTES[language]), encoding='utf-8')
    page = www / 'n56u_ribbon_fixed/Advanced_FirmwareUpgrade_Content.asp'
    text = page.read_text(encoding='utf-8')
    if text.count(PAGE_OLD) != 1 or '<#FW_n3#>' in text:
        raise SystemExit('Firmware upgrade note list changed; fresh source required')
    page.write_text(text.replace(PAGE_OLD, PAGE_NEW), encoding='utf-8')
    print('Firmware recovery note: ASUS rescue mode and Breed links in EN/UK/RU')


def retarget(root):
    """Replace the notes of apply() by those for the TP-Link bootloader."""
    for language, filename in SOURCES.items():
        path = root / 'trunk/user/www/dict' / filename
        text = path.read_text(encoding='utf-8')
        for key, old, new in zip(('FW_n2=', 'FW_n3='), NOTES[language], TPLINK_NOTES[language]):
            if text.count(key + old + '\n') != 1:
                raise SystemExit(filename + ': the prepared recovery note changed')
            text = text.replace(key + old + '\n', key + new + '\n')
        path.write_text(text, encoding='utf-8')
    print('Firmware recovery note: TP-Link bootloader in EN/UK/RU')


def verify(root, notes=NOTES):
    www = root / 'trunk/romfs/www'
    for language in SOURCES:
        lines = (www / (language + '.dict')).read_text(encoding='utf-8').splitlines()
        for key, value in zip(('FW_n2', 'FW_n3'), notes[language]):
            if [line[len(key) + 1:] for line in lines if line.startswith(key + '=')] != [value]:
                raise SystemExit('Missing or changed %s in %s.dict' % (key, language))
    page = (www / 'Advanced_FirmwareUpgrade_Content.asp').read_text(encoding='utf-8')
    if page.count('<#FW_n3#>') != 1:
        raise SystemExit('Firmware upgrade page does not show FW_n3')
    print('PASS firmware recovery note in EN/UK/RU and on the upgrade page')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--verify-image', action='store_true')
    parser.add_argument('--tplink', action='store_true')
    args = parser.parse_args()
    if args.verify_image:
        verify(args.root, TPLINK_NOTES if args.tplink else NOTES)
    else:
        (retarget if args.tplink else apply)(args.root)


if __name__ == '__main__':
    main()
