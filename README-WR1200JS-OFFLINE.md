# Ізольована збірка WR1200JS Standard

Профіль Classic, Main/Guest, без ізольованого IoT та SQM. Ревізія overlay — `eb89aa66b24dcfbd2f54d390574eadcb3b9000a7`.

Структуру розділу залежностей взято за зразком [README nilabsent/padavan-ng](https://github.com/nilabsent/padavan-ng/blob/d2c5846299949c57a4e867284069900b561dd2a4/README.md). Перелік пакетів відповідає WR1200JS.

## Вхідні дані

- SDK `c25283e915a2a00a763774dd255b14aff997285e`, архів `../firmware-source-backup/padavan-4.4-c25283e-git-exact.tar`, SHA‑256 `d209008e97e3a50b6b02054578546df17c5e90f87116a793b739f94e18bf5008`.
- Донор `d2c5846299949c57a4e867284069900b561dd2a4`, архів `.scratch/nilabsent-d2c58462-wr1200js-donor.tar`, локальний SHA‑256 `105c3eaf95742e21e04ea5320175f0f2d3e71b549268167b9635e9b61ec8c5a2`.
- MIPS GCC 10.5.0, uClibc-ng 1.0.48, заголовки Linux 4.4.198. Архів і `result.json` у `.scratch/wr1200js-source-toolchain/`. SHA‑256 архіву `5a9254920f52954b2910ad968086135436e320bfb1360928cf96f4f0bf03870a`.
- Закріплені джерела з `sources/archives/`. Імена, призначення та SHA‑256 наведено в `configs/owned-build-dependencies.json` і `sources.lock.json`.
- Додаткові архіви в `.scratch/wr1200js-offline-wget/` копіюються в SDK за наведеними шляхами.

- `trunk/user/ndisc6/ndisc6-1.0.8.tar.bz2` — `1f2fb2dc1172770aa5a09d39738a44d8b753cc5e2e25e306ca78682f9fea0b4f`
- `trunk/user/privoxy/privoxy-4.2.0-stable-src.tar.gz` — `6f91267f81f626c416994db89ab62f4d09246eebf4754b81186e13a18ee9028f`
- `trunk/user/stubby/getdns-1.7.3.tar.gz` — `f1404ca250f02e37a118aa00cf0ec2cbe11896e060c6d369c6761baea7d55a2c`
- `trunk/libs/libyaml/yaml-0.2.5.tar.gz` — `c642ae9b75fee120b2d96c712538bd2cf283228d2337df2cf2988e3c02678ef4`

- `trunk/libs/libudev/eudev-9e7c4e744b9e7813af9acee64b5e8549ea1fbaa3.tar.gz` — SHA‑256 завантаженого архіву `00942d590301c1f18a744991f12e13f4dc146cfed737fa3409435ae155742580`, джерело — [закріплений коміт eudev](https://github.com/eudev-project/eudev/tree/9e7c4e744b9e7813af9acee64b5e8549ea1fbaa3).

- ZeroTierOne 1.16.2 — `fe29cd88886e4f58547ba7f740b2d73eb49ab222`. До ізоляції збірки підготувати `trunk/user/zerotier/ZeroTierOne-1.16.2` із доступною Git-метаданою. Для цього запуску використано локальне джерело `../firmware-source-backup/zerotier.git`. Рецепт перевіряє точний HEAD і запускає штатний `prepare-source.py`.

### Перевірка вкладених завантажень Standard #1566

Журнал [CI #1566](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46301768928) зафіксував завантаження wget чотирьох файлів, перелічених вище. SHA-256 локальних копій у підготовленому SDK збігаються з наведеними тут значеннями. У журналі CI всі чотири архіви отримали OK від sha256sum. getdns і Privoxy мають також надрукований очікуваний SHA-256, для libyaml і ndisc6 очікувані значення взято з рецептів. Усі чотири значення збігаються з локальними архівами.

- getdns 1.7.3 містить `LICENSE` та `COPYING`.
- libyaml 0.2.5 містить `License`.
- Privoxy 4.2.0 містить `LICENSE` та `LICENSE.GPLv3`.
- ndisc6 1.0.8 містить `COPYING`.
- eudev на закріпленій ревізії містить `COPYING`. Файл перевірено в архіві, SHA-256 якого збігається з CI.

Ці файли є джерелами для ліцензійної інвентаризації. Перевірка повного комплекту для розповсюдження та відтворюваності CI залишається відкритою.

[CI #1568](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46391483227) запущено на df64e7f9 з профілем Standard у режимі «Лише звіти». У цій ревізії CI спершу готує джерела й пакети із доступом до мережі, а потім компілює через unshare --net. Результат запуску ще відкритий. Самодостатність усієї збірки, включно з підготовкою, цим запуском не перевіряється.

### Підготовка вкладених архівів без мережі

У локальному реєстрі [wr1200js-nested-source-archives.json](configs/wr1200js-nested-source-archives.json) зафіксовано десять архівів. У каталозі комплекту мають бути файли з точними іменами з поля `filename`. Для вже підготовленого SDK запустити з кореня репозиторію:

```sh
python3 -B tools/prepare-owned-build-dependencies.py "$sdk" "$dependency_cache" \
  --wr1200js-nested-bundle "$nested_bundle"
```

`sdk` — корінь SDK із підкаталогом `trunk`, `dependency_cache` — каталог кешу архівів, `nested_bundle` — каталог комплекту. Скрипт звіряє SHA-256, встановлює архіви в каталоги рецептів і відмовляється за відсутності або пошкодження файла. Локально перевірено встановлення всіх десяти вкладених архівів без виклику завантажувача. Повна компіляція з цим розширеним комплектом і його використання в CI ще відкриті.

### Архіви з реєстру проєкту

- `trunk/libs/mbedtls/mbedtls-2.28.8.tar.gz` — `4fef7de0d8d542510d726d643350acb3cdb9dc76ad45611b59c9aa08372b4213`
- `trunk/libs/libqrencode/libqrencode-715e29fd4cd71b6e452ae0f4e36d917b43122ce8.tar.gz` — `7777a49d6b838347ccc35dadd78e47bcf3962536da1b047ccd06a432cf796db9`
- `trunk/libs/libpcre2/pcre2-10.49.tar.bz2` — `53c156e1ba416a20da8e65395daa132da0d80e76910424caca3fcdae7831d384`
- `trunk/user/amneziawg/amneziawg-tools-ee0f0a9aa34ff0a0da4b3433b9512781cfe02843.tar.gz` — `22438f231d39ea27e4bdc69707ec3103357f3cecc9ad3eecba18a61e5b39c9b9`
- `trunk/user/wireguard-tools/wireguard-tools-1.0.20210914.tar.xz` — `942ed32d1d6631932c82ff86c91ae8428d4c90bfec231a14ebdf6c29f068e60b`

### Інвентар архівів SDK

Локальний інвентар охоплює 33 імена з команд завантаження в журналах Standard і SQM. Кілька імен зустрічаються за різними шляхами. Цілісність відносно SDK і контрольні суми зафіксовано в `.scratch/wr1200js-offline-archive-digests.json`.

Архів WireGuard у підготовленому дереві відповідає контрольній сумі проєкту. Під час підготовки він замінює архів з базового SDK.

## Підготовка Ubuntu 24.04

Перелік зі скрипта CI `tools/install-wr1200js-build-deps.sh`. Локальний хост повідомляє Ubuntu 24.04.5 LTS. Для перевірок JavaScript використовується Node.js 22.23.4.

```sh
apt install --no-install-recommends -y autoconf automake autopoint cmake bison build-essential flex gawk gettext git gperf libtool libtool-bin pkg-config fakeroot kmod cpio texinfo help2man libncurses-dev zlib1g-dev libsqlite3-dev gcc-multilib curl dos2unix unzip wget xxd libltdl-dev libgcrypt20-dev libgmp-dev libmpfr-dev libarchive-tools libblkid-dev python3-docutils ccache squashfs-tools qemu-user-static dnsutils iptables proot
```

Локальні пакети `libgcrypt20-dev`, `libgpg-error-dev`, `libncurses-dev` зберігаються в `.scratch/wr1200js-noble-host-debs/`. Версії й SHA‑256 зафіксовано в `.scratch/wr1200js-offline-host-dependencies.json`.

- `libgpg-error-dev` `1.47-3build2.1` — `54e6a40671bd698e260be85765429fe42111b2aac3357c89ee3e1d78a5379b7b`
- `libgcrypt20-dev` `1.10.3-2ubuntu0.2` — `06cecc29957bdf1a2731dc74e12c64af7d8ef67798c9225aeb211f3d5b9f7f7c`
- `libncurses-dev` `6.4+20240113-1ubuntu2.2` — `2c32ce182e90e6636ddb037ba2810cace9e1f076b13fac89034277d8ba943c38`

Для локального запуску без встановлення системних пакетів розпакувати
перевірені `.deb` у тимчасовий каталог. `ntfs-3g` потребує макрос
`AM_PATH_LIBGCRYPT` зі складу `libgcrypt20-dev`. Передати `ACLOCAL_PATH`
у середовище компіляції. Команди нижче виконуються з кореня репозиторію.

```sh
deps=$(mktemp -d "$PWD/.scratch/wr-host-deps.XXXXXX")
for deb in .scratch/wr1200js-noble-host-debs/*.deb; do
  dpkg-deb -x "$deb" "$deps" || exit 1
done
test -s "$deps/usr/share/aclocal/libgcrypt.m4" || exit 1
export ACLOCAL_PATH="$deps/usr/share/aclocal"
```

## Підготовка та компіляція

Послідовність підготовки відповідає `.github/workflows/build-padavan-4.4-wr1200js.yml`. Накласти overlay на чистий SDK, встановити перевірений тулчейн у дерево SDK та підготувати архіви до запуску Make. Встановити `SOURCE_DATE_EPOCH` і `KBUILD_BUILD_TIMESTAMP` за часом коміту overlay.

Перед запуском `make` для overlay `eb89aa66` підготуйте eudev і джерело ZeroTier за шляхами вище. У `trunk/user/ipt2socks/Makefile` додайте явну ціль `ipt2socks` в кінець виклику вкладеного `$(MAKE)` у правилі `all`. Рецепт `romfs` залиште чинним. Еквівалентну підготовку в CI зафіксовано в коміті `9a997856`.

Команда компіляції з кореня підготовленого SDK

```sh
TAR_OPTIONS=--no-same-owner unshare -Urn make -j1 WR1200JS TOOLCHAIN=mipsel-linux-uclibc CONFIG_CCACHE=y HOST_NCPU=1
```

Цільовий TRX з’являється в `trunk/images/`. Перевірки готового образу виконуються скриптами `overlay/padavan-4.4/scripts/verify-wr1200js-image.py` і `tools/webui-preview/check_trx_contents.py`. Параметри Standard наведено в кроці CI `Verify WR1200JS image upload structure`. Фізичний запуск потребує окремого дозволу.

## Журнали локальної збірки

Сценарій підготовки цього запуску — `.scratch/wr1200js-local-build.py`. Він розгортає ревізію в новий каталог `.scratch/wr1200js-local-eb89aa66/` і виконує кроки підготовки з workflow під `unshare -Urn`. Для повторного запуску потрібен новий порожній каталог.

- Підготовка: `.scratch/wr1200js-local-eb89aa66.log`.
- Перша спроба: `.scratch/wr1200js-local-eb89aa66-compile.log`. GNU tar зупинився на відновленні UID/GID з архіву libconfuse.
- Повторна спроба: `.scratch/wr1200js-local-eb89aa66-compile-retry.log`. Параметр `TAR_OPTIONS=--no-same-owner` залишає файли у власності користувача збірки.

- Третя локальна спроба: `.scratch/wr1200js-local-eb89aa66-compile-resume.log`. У тимчасовому SDK обгортка ipt2socks викликає ціль `ipt2socks`, яка компілює бінарний файл для ROMFS без спроби запису в `/usr/local/bin`.

[CI Standard на `66ba4051`](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46243155077) пройшов компіляцію з ізольованою мережею після підготовки джерел. Звіти ZIP, TRX та ROMFS збігаються за SHA‑256 `b3f6819686f0769920d879ac11b403dedbbd75a78084aba5d61fba15da231d1a`. Розмір TRX — 13064903 байтів.

### Збірка у фоновому режимі WSL

Після переривання попередньої сесії сигналом `Hangup` локальну компіляцію
відновлено тимчасовою службою користувача `wr1200js-local-offline.service`.
Перевірити стан і код завершення можна командою

```sh
systemctl --user show wr1200js-local-offline -p ActiveState -p Result -p ExecMainCode -p ExecMainStatus
```

Журнал збережено в `.scratch/wr1200js-local-systemd.log`. Ознаки завершення
збірки — успішний вихід процесу та готовий TRX. Після цього виконуються
`verify-local-image.sh` і `verify-local-zip.sh` у каталозі локальної збірки.

Локальний Standard використовує overlay `eb89aa66` і локальне виправлення
рецепта ipt2socks. Окремий [SQM у CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46245382286)
пройшов із відповідним виправленням на `9a997856` та видав звіти TRX, ROMFS
і ZIP. Хеші різних профілів і ревізій фіксуються окремо.

Після помилки `AM_PATH_LIBGCRYPT` службу відновлено як `wr1200js-local-offline-deps.service`. Журнал цієї спроби — `.scratch/wr1200js-local-systemd-deps.log`.

## Результат локальної збірки

Локальна компіляція Standard з ізольованою мережею завершилася з кодом 0. Образ `WR1200JS_4.4.198.9-1_eb89aa66.trx` має 13065471 байтів, SHA‑256 `17084612056a7bafec91ecc1f895b865aee4b7e0881d079dee6df2651363b00f`. Пройшли перевірки TRX, ROMFS, вбудованої конфігурації ядра та шести вкладень тимчасового ZIP. Фізичне приймання — NOT RUN.

Збережений тестовий пакет `WR1200JS_4.4.198.9-1_eb89aa66_TEST.zip` має SHA-256 `a49ff213f93b17b1c5dd82b8672b92a95cd5d0901493e48206638b7dd6f4cc27`. Вкладений `wr1200js.config` побайтово відповідає запитаній конфігурації саме цієї збірки.
