#!/usr/bin/env python3
"""Let a device tree take the button level at boot as "released".

    prepare-button.py <kernel>

The SDK button driver needs the polarity of every button. With a wrong one a
short press resets the settings and a long press does nothing. The polled
driver already ignores the first level it reads; with the property
padavan,idle-is-released it also derives the polarity from that level.
"""
import sys
from pathlib import Path

ANCHOR = """		struct gpio_keys_button_data *bdata = &bdev->data[i];
		gpio_keys_polled_check_state(bdata);
"""
PATCHED = """		struct gpio_keys_button_data *bdata = &bdev->data[i];
#ifdef CONFIG_OF
		if (bdata->last_state == -1 && gpio_button_get_value(bdata) &&
		    of_property_read_bool(bdev->dev->of_node, "padavan,idle-is-released"))
			bdata->b->active_low ^= 1;
#endif
		gpio_keys_polled_check_state(bdata);
"""

path = Path(sys.argv[1]) / "drivers/gpio/gpio-button-hotplug.c"
source = path.read_text(encoding="utf-8")
if source.count(ANCHOR) != 1:
    raise SystemExit("Unexpected button poll loop in " + str(path))
path.write_text(source.replace(ANCHOR, PATCHED), encoding="utf-8", newline="\n")
print("PASS: button polarity can follow the level at boot")
