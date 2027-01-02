# Xiaomi Mi Router 4C (R4CM) with the Breed bootloader

Builder ID `mi-4c-breed`, product ID `MI-4C-BREED`. The router and the software
are those of [`mi-4c`](MI-4C-PORT.md); the flash layout is the one of Breed.
Padavan 3.4 has the same two variants, `XIAOMI/MI-4C` and `XIAOMI-U-Boot/MI-4C`.

| | `mi-4c-breed` | `mi-4c` |
| --- | --- | --- |
| Bootloader | Breed, layout Reference (`公版`) | stock Xiaomi |
| Firmware starts at | `0x50000` | `0x160000` |
| Largest image | `0xf70000` (16 187 392) bytes | `0xe50000` (15 007 744) bytes |
| Factory (calibration) | `0x40000` | `0x30000` |

The product IDs differ so that the update page of one variant refuses the
image of the other. [Breed research and test results](MI-4C-BREED.md)

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images are only for Xiaomi Mi Router 4C (R4CM) with 16 MiB flash and
Breed. Do not use them with the stock bootloader or on Mi Router 4, 4A or 4Q.
An earlier candidate did not start on a tester's router.

- In Breed, save the full flash and the EEPROM first. They hold the calibration
  and the MAC addresses of this one router; keep the copies private and never
  use another router's copy.
- On the firmware page of Breed select the layout Reference (`公版`, `0x50000`)
  and upload the `.trx` file. Do not select a bootloader file.
- This layout keeps the calibration at `0x40000`, while the stock flash has it at
  `0x30000`. Breed writes the file of its EEPROM field to `0x40000`. Use the
  65 536 bytes at `0x30000` of the full flash copy that was made on this same
  router while it still had the stock firmware.
- Standard provides the main and guest 2.4 GHz networks.
- SQM adds CAKE, which starts disabled by default.
- The router has no 5 GHz radio and no USB port, so Classic has no Band
  Steering, 5 GHz, printer or storage settings.
- If the firmware does not start, hold Reset while switching the power on and
  open Breed at `http://192.168.1.1/`. In a report name the Breed version, the
  text of its `Flash` line and the selected layout.
