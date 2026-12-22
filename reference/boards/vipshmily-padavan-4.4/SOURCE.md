# vipshmily/padavan-4.4 configuration reference

Source revision: [c25283e915a2a00a763774dd255b14aff997285e](https://github.com/vipshmily/padavan-4.4/tree/c25283e915a2a00a763774dd255b14aff997285e).

This snapshot preserves the complete upstream `trunk/configs/` tree and
README. `UPSTREAM-TREE.txt` records upstream Git modes and blob IDs for
all configuration paths. Existing upstream notices are preserved.

## Port candidates

- **MI-R3G:** MT7621, NAND, USB, MT7603E and MT7612E. Reuse the WR1200JS
  steering implementation after checking the exact radio configuration.
  Verify NAND partition offsets, loader format, EEPROM and recovery first.
- **K2P:** MT7621, MT7615E DBDC, no USB. The upstream releases supply TRX
  references. Verify the DBDC event ABI and isolated 2.4 GHz IoT path before
  wiring the Classic service and preparing the three profiles.
- **K2P-USB:** MT7615E DBDC with USB. Reuse the validated K2P radio work,
  then verify the variant's board identity, memory and USB service closure.

The snapshot is reference material. The active board catalogue and firmware
recipes stay in their existing locations.
