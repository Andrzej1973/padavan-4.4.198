#!/usr/bin/env python3
"""Add Windows setup help to the Mi Mini Classic printer page."""
import argparse
from pathlib import Path


HELP = b"""
                                    <div class="alert alert-info" id="mi-mini-printer-windows-help">
                                        <strong><#MiMini_Printer_Title#></strong>
                                        <p><#MiMini_Printer_Windows#></p>
                                        <p><#MiMini_Printer_Sharing#></p>
                                        <p><a href="https://www.asus.com/event/network/Printer_Server/" target="_blank" rel="noopener noreferrer">ASUS Printer Setup Utility</a></p>
                                    </div>

"""


LABELS = {
    "EN.footer": (
        "USB printer setup in Windows",
        "Install the manufacturer's driver. Add a Standard TCP/IP Port using the router's LAN address. Use RAW (9100) or LPR according to the enabled service.",
        "Scanning and detailed printer status require compatible USB sharing. Compatibility with ASUS Printer Setup Utility is unverified.",
    ),
    "UK.dict": (
        "Налаштування USB-принтера у Windows",
        "Установіть драйвер виробника. Додайте стандартний порт TCP/IP з локальною адресою роутера. Виберіть RAW (9100) або LPR відповідно до ввімкненої служби.",
        "Для сканування й докладного стану принтера потрібен сумісний режим спільного доступу USB. Сумісність з ASUS Printer Setup Utility ще не перевірена.",
    ),
    "RU.dict": (
        "Настройка USB-принтера в Windows",
        "Установите драйвер производителя. Добавьте стандартный порт TCP/IP с локальным адресом роутера. Выберите RAW (9100) или LPR в соответствии с включённой службой.",
        "Для сканирования и подробного состояния принтера нужен совместимый режим общего доступа USB. Совместимость с ASUS Printer Setup Utility ещё не проверена.",
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path, help="prepared Mi Mini Padavan SDK root")
    args = parser.parse_args()
    page = args.sdk / "trunk/user/www/n56u_ribbon_fixed/Advanced_Printer_others.asp"
    source = page.read_bytes()
    if b'id="mi-mini-printer-windows-help"' in source:
        return

    # Insert immediately before the RAW/LPR controls, after the tab navigation.
    anchor = b'                                    <div id="tabMenu" class="submenuBlock"></div>'
    if source.count(anchor) != 1 or b'name="rawd_enable"' not in source:
        parser.error(f"unexpected Classic printer page layout: {page}")

    newline = b"\r\n" if anchor + b"\r\n" in source else b"\n"
    page.write_bytes(source.replace(anchor + newline, anchor + newline + HELP.replace(b"\n", newline), 1))
    for name, labels in LABELS.items():
        path = args.sdk / "trunk/user/www/dict" / name
        if path.is_file():
            with path.open("a", encoding="utf-8") as dictionary:
                dictionary.write("\n")
                for key, label in zip(("Title", "Windows", "Sharing"), labels):
                    dictionary.write(f"MiMini_Printer_{key}={label}\n")



if __name__ == "__main__":
    main()
