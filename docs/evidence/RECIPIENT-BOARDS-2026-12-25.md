# Плати MT7620A і шість плат MT7621 з USB — 25 грудня 2026 року

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

Усі образи зібрано за рецептом WR1200JS у [PR №76](https://github.com/Andrzej1973/padavan-4.4.198/pull/76).
Плати MT7620A мають профілі Standard і SQM, плати MT7621 — ще й IoT.

| Плати | Ревізія | Run |
|---|---|---|
| Mi Mini, Newifi Mini, Mi 3 SPI | `55c44cd334e2e1f33a65ee9ba34c23e0339c5e2a` | [№51677130474](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51677130474) |
| Mi 3 NAND | `d749ba017419271709a9cecf2ee70db643d7a8ae` | [№51681056716](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51681056716) |
| Mi R3G | `55c44cd334e2e1f33a65ee9ba34c23e0339c5e2a` | [№51677226557](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51677226557) |
| Newifi D1 | `55c44cd334e2e1f33a65ee9ba34c23e0339c5e2a` | [№51677235649](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51677235649) |
| Newifi D2 | `55c44cd334e2e1f33a65ee9ba34c23e0339c5e2a` | [№51677244327](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51677244327) |
| A3004NS | `55c44cd334e2e1f33a65ee9ba34c23e0339c5e2a` | [№51677253100](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51677253100) |
| SNR-CPE-ME1 | `55c44cd334e2e1f33a65ee9ba34c23e0339c5e2a` | [№51677261794](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51677261794) |
| RT-AC1200GU | `55c44cd334e2e1f33a65ee9ba34c23e0339c5e2a` | [№51677271247](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51677271247) |

Run №51677130474 загалом позначено як невдалий: у ньому не скомпілювався
драйвер NAND для Mi 3. Його виправлено, результат Mi 3 — в окремому run.

## Образи

| Плата | Профіль | Розмір, байт | Частка розділу | SHA-256 TRX |
|---|---|---:|---:|---|
| [Xiaomi Mi WiFi Mini](../MI-MINI-PORT.md) | Standard | 12 958 206 | 80.1% | `9a80e05feebe1340142a4972caac56ea06c492b02a85439f71effaab9c140d8c` |
| [Xiaomi Mi WiFi Mini](../MI-MINI-PORT.md) | SQM | 12 993 610 | 80.3% | `2af213c40ed899c349ffd7859f5e0f88c13b7cde61ec23b9901ef6e5940f9b86` |
| [Newifi Mini](../NEWIFI-MINI-PORT.md) | Standard | 12 962 550 | 80.1% | `68e0243f6a7510060be8871d2e48c54094c2b6a94036500392a31eff59ebc3e5` |
| [Newifi Mini](../NEWIFI-MINI-PORT.md) | SQM | 12 997 866 | 80.3% | `2487e7d96074e0dc3ec8f28dc505f3449467b884e5df79b1219716dfc635d05f` |
| [Xiaomi Mi Router 3, SPI](../MI-3-SPI-PORT.md) | Standard | 12 958 254 | 80.1% | `0270e2809c01db260dc11ac14a6a8dff2e8d500bfde4cf5e1ddcdb728192b511` |
| [Xiaomi Mi Router 3, SPI](../MI-3-SPI-PORT.md) | SQM | 12 993 590 | 80.3% | `e3ca8d0eaac97c5c7915ec67fdd1a6cdcc3628ef97e661b895a1627204fe4afb` |
| [Xiaomi Mi Router 3, NAND](../MI-3-PORT.md) | Standard | 13 175 386 | 78.5% | `8ac05b3192af6e51e49eaadc3259998897522eff86d32c105cda5c1d8f94d6e7` |
| [Xiaomi Mi Router 3, NAND](../MI-3-PORT.md) | SQM | 13 210 022 | 78.7% | `4b0f91e71b656fa6eeeb24d229a023cf5155c3059b794bad99341e9dcb875977` |
| [Xiaomi Mi Router 3G](../MI-R3G-PORT.md) | Standard | 13 923 002 | 66.4% | `40727ca74fdf50725a8a62feb6dde2bbb08db6897ffe01e5a699fac9e88eb09b` |
| [Xiaomi Mi Router 3G](../MI-R3G-PORT.md) | SQM | 13 958 060 | 66.6% | `9f28123f68156cce9f544640e42594f4397f0fce0ddeb72954df8d66af6883c9` |
| [Xiaomi Mi Router 3G](../MI-R3G-PORT.md) | IoT | 14 277 576 | 68.1% | `58192aec2534a6fdb6546908d123e9de2bb31e2fb9f1ee38d6af969fd8d216b5` |
| [Lenovo Newifi D1](../NEWIFI-D1-PORT.md) | Standard | 13 755 445 | 42.1% | `214e41109271402e1da8ffdff199fa00283abcfb1777607c8a97110584fd63e9` |
| [Lenovo Newifi D1](../NEWIFI-D1-PORT.md) | SQM | 13 790 627 | 42.2% | `97c2ef5c45150ebbdb345b17596e383c6f3a5c5d3d45a7e344552627ac47697c` |
| [Lenovo Newifi D1](../NEWIFI-D1-PORT.md) | IoT | 14 081 359 | 43.1% | `f24e31e5a019a0a22af9ba028794381048f91d3237554bd27e8b5437141e3acc` |
| [D-Team Newifi D2](../NEWIFI-D2-PORT.md) | Standard | 13 690 942 | 55.1% | `0d0959f3a07059c2d54b38f577ee10612457ed3698cb9952eaaecc30dc5d5d84` |
| [D-Team Newifi D2](../NEWIFI-D2-PORT.md) | SQM | 13 726 220 | 55.3% | `ec290616104df3a433cdadc04741bf913503dec50c5dbb406a8718d7c07669ee` |
| [D-Team Newifi D2](../NEWIFI-D2-PORT.md) | IoT | 14 016 608 | 56.4% | `de072519dbcb4cc6fb024a65f4f7813e93a176bcdbf0a41ff4a5b9fd3daaa227` |
| [TOTOLINK A3004NS](../A3004NS-PORT.md) | Standard | 13 590 116 | 84.0% | `186d6fa5445caefddf7cf928fb86b57d2c5fe19c0b596038e5fddf3333f75c79` |
| [TOTOLINK A3004NS](../A3004NS-PORT.md) | SQM | 13 622 550 | 84.2% | `83eafa62067fdc3bbbbf75421b2859528acbb3c99220fbec0cad57108ef59e53` |
| [TOTOLINK A3004NS](../A3004NS-PORT.md) | IoT | 13 945 342 | 86.1% | `fbe423c75d582455fbb441e9be6512d25c8f9d76ca7042d2b8edba70e330c22f` |
| [SNR-CPE-ME1](../SNR-ME1-PORT.md) | Standard | 13 398 188 | 82.8% | `3c85b88233f90e7a2012c6f90366b000dca16998b79107016d4ad22729cb33b4` |
| [SNR-CPE-ME1](../SNR-ME1-PORT.md) | SQM | 13 443 282 | 83.0% | `498ed4591c96ca83fbb369f5f21333b11a6fc31147387c4cafb414dd5eb2aad0` |
| [SNR-CPE-ME1](../SNR-ME1-PORT.md) | IoT | 13 723 950 | 84.8% | `ad2b632f57c5ffcea10740d4370981e3a2616fd4456f49ecc71151148065b33f` |
| [ASUS RT-AC1200GU](../RT-AC1200GU-PORT.md) | Standard | 13 590 668 | 84.0% | `9bcdcdcdbebd2d2978491ce382e7c6b91463235dd347218cd0cf7540bb5df597` |
| [ASUS RT-AC1200GU](../RT-AC1200GU-PORT.md) | SQM | 13 622 814 | 84.2% | `70cae3fa533a057a9e764096dfe394fafda0680f7b28d0763047c8924c1ccc3c` |
| [ASUS RT-AC1200GU](../RT-AC1200GU-PORT.md) | IoT | 13 945 846 | 86.2% | `5458ced65791ca74cd5f1008b2111334575fa44f10f8f15aa0b4913fb5c4a429` |

## Реліз Mi Mini №100

ZIP релізу пізніше того ж дня замінено: [чинні контрольні суми](BUNDLE-2026-12-25.md). Нижче — перший ZIP.

[Реліз](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build100) зібрано з `main` на ревізії
`9c2e518986e8ec539b9953538663946a5fe6b804` у run [№51683420266](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51683420266).
Файл завантажено з релізу й звірено:

- ZIP, 25 901 503 байти: `0618d7f83dabe7c2310a5567a884530e99bf7d53ae78dd3a3c8faa48f609b85b`
- Standard TRX, 12 958 038 байт: `188aa1e999e6daf5d61ed7c06302a4a0eb27aee9f76bc2a59acedb0cd64a6274`
- SQM TRX, 12 993 466 байт: `a7ac059a71802800d082133cfcb41fa71186391480acc2d214732c70a39ef5d1`

## Що перевірено

- Контрольні суми, межі розділу, CRC заголовка й даних, повний вміст ROMFS.
- Ядро: NAT, файлові системи FAT, exFAT, ext4 і FUSE, Band Steering. CAKE є
  лише в SQM, складові IoT — лише в IoT.
- USB: xHCI на платах MT7621; EHCI та OHCI на MT7620A.
- Кожен образ окремо розпаковано поза CI і звірено з цим переліком.

Обробку пошкоджених блоків у драйвері NAND для Mi 3 перевірено на імітованому
чипі. Роботу з реальною мікросхемою, завантажувачем, радіо, портами й USB не
перевіряв ніхто.
