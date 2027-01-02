# Active SSP toolchain: source and license evidence (P2.1.2)

Review date: 2027-01-02. This is an engineering inventory, not legal advice.

## Inputs checked

The three assets of release `toolchain-source-ssp-v1` were downloaded again
and compared with `sources.lock.json` and the release `SHA256SUMS`. All match.

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `mipsel-linux-uclibc-source-candidate.tar.xz` | 28,502,524 | `96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f` |
| `toolchain-build-sources.tar.xz` | 110,257,280 | `aa61d9249855ac10359fde16714ffa5019b26905bc88f1590c9963e8f4f94c7d` |
| `toolchain-package-sources.tar.xz` | 135,189,936 | `e5ae36a80ba83f4ad36bbbf5e6dde1c1067ea257658f7da4c6c58f2f2324b027` |

Source archives inside those bundles:

| Archive | SHA-256 |
| --- | --- |
| `crosstool-ng 1.26.0` (`ctng.tar.xz`) | `e8ce69c5c8ca8d904e6923ccf86c53576761b9cf219e2e69235b139c8e1b74fc` |
| `uClibc-ng-1.0.48.tar.xz` | `3bf5fc6cc5cbc454b6c478424755c6f71e7c15578a2c966f02606aa5c5596e21` |
| `gmp-6.2.1.tar.xz` | `fd4829912cddd12f84181c3451cc752be224643e87fac497b69edddadc49b4f2` |
| `mpfr-4.2.1.tar.xz` | `277807353a6726978996945af13e52829e3abd7a9a5b7fb2793894e18f1fcbb2` |
| `mpc-1.2.1.tar.gz` | `17503d2c395dfcf106b622dc142683c1199431d095367c6aacba6eec30340459` |
| `expat-2.5.0.tar.xz` | `ef2420f0232c087801abf705e89ae65f6257df6b7931d37846a193ef2e8cdcbe` |
| `ncurses-6.4.tar.gz` | `6931283d9ac87c5073f30b6290c4c75f21632bb4fc3603ac8100812bed248159` |
| `binutils-2.40.tar.xz` | `0f8a4c272d7f17f369ded10a4aca28b8e304828e95526da482b0ccc4dfc9d8e1` |
| `gcc-10.5.0.tar.xz` | `25109543fdf46f397c347b5d8b7a2c7e5694a5a51cce4b9c6e1ea8a71ca307c1` |
| `gdb-13.2.tar.xz` | `fd5bebb7be1833abdb6e023c2f498a354498281df9d05523d8915babeb893f0a` |

The Linux input is an unpacked 4.4.198 tree (`Makefile` and installed
`linux/version.h`, code 263366). It supplies headers only.

## Method and limits

1. `build.log.bz2` from the installed toolchain gives the configure options and
   the files compiled in each step.
2. Each compiled file name was resolved to a file in the pinned archive and its
   own notice was read. Resolution is by name and build directory, so file
   counts are close estimates, not a link map. Generated files were not resolved.
3. Unusual notices were read in full and compared with the official SPDX texts.
4. A license identified from a package name or a distribution page was not
   accepted as evidence.

## License of each component

| Component | Use in the toolchain | License found in the built files |
| --- | --- | --- |
| GMP 6.2.1 | Static, in `cc1`, `cc1plus`, GDB | `LGPL-3.0-or-later OR GPL-2.0-or-later`: all 516 resolved files, including x86-64 assembly |
| MPFR 4.2.1 | Static, same programs | `LGPL-3.0-or-later`: all 262 resolved files |
| MPC 1.2.1 | Static, in the compilers | `LGPL-3.0-or-later`: all 82 resolved files |
| Expat 2.5.0 | Static, in GDB | `MIT` |
| ncurses 6.4 | Static, in GDB | `X11-distribute-modifications-variant`. `tinfo/read_termcap.c` adds `BSD-3-Clause`; its strings are present in the GDB binary |
| binutils 2.40 | Host tools | `GPL-3.0-or-later` for the tools, BFD, opcodes, libctf and libsframe; see bundled libraries. Eight files, mostly gprof, are `BSD-3-Clause`. Linker scripts carry a short FSF all-permissive notice |
| GCC 10.5.0 compiler | Host tools | `GPL-3.0-or-later`; `et-forest.c` and `prefix.c` are `LGPL-3.0-or-later` |
| GCC 10.5.0 runtime | Target libgcc, libstdc++, libatomic and headers | `GPL-3.0-or-later WITH GCC-exception-3.1`. 22 parallel-algorithm headers are `Apache-2.0 WITH LLVM-exception`; three `shared_ptr` headers also carry `BSL-1.0` |
| GDB 13.2 and gdbserver | Host debugger, target debug server | `GPL-3.0-or-later`, including readline 8.1. The bundled gnulib is mostly `LGPL-2.1-or-later` |
| crosstool-NG 1.26.0 | Generator; installs `populate` and `ldd` scripts | `GPL-2.0-only` by default. Documentation is `CC-BY-SA-2.5`. Patches follow the license of the package they change |
| uClibc-ng 1.0.48 | Target C library | Mixed, see below |
| Linux 4.4.198 | Installed UAPI headers | Default `GPL-2.0-only WITH Linux-syscall-note` from `COPYING`. Many headers state other terms: GPL-2.0-or-later, LGPL-2.1-or-later, MIT, BSD, or dual licenses |

Libraries bundled inside binutils, GCC and GDB:

| Library | License |
| --- | --- |
| zlib 1.2.11 (GCC), 1.2.12 (binutils, GDB) | `Zlib` |
| libbacktrace (GCC, GDB) | `BSD-3-Clause` |
| libdecnumber (GCC, GDB) | `GPL-3.0-or-later WITH GCC-exception-3.1` |
| libiberty | No single license: `LGPL-2.0-or-later`, `LGPL-2.1-or-later`, `GPL-2.0-or-later`, both with `GCC-exception-2.0` on some files, public domain, and `BSD-3-Clause` (`bsearch_r.c`). `xatexit.c` has only an unexpanded BSD notice placeholder |

GCC was configured without LTO, sanitizers, plugins, quadmath, OpenMP, ISL and
zstd. Go, libffi, libphobos and libsanitizer notices in the archive therefore
have no matching built component. libgcc contains no soft-fp object.

### uClibc-ng

The earlier record gave `LGPL-2.1-or-later` from Buildroot metadata. The source
does not support that for the whole library. About half of the resolved files
say "Licensed under the LGPL v2.1", without "or later".

| Files | License |
| ---: | --- |
| 612 | `LGPL-2.1-only` |
| 447 | `LGPL-2.1-or-later` |
| 116 | `LGPL-2.0-or-later` |
| 1 | `LGPL-2.0-only` (`__uc_malloc.c`) |
| 2 | `LGPL-2.1-or-later` with a linking exception (`crt1.S`, `pthread_atfork.c`) |
| 2 | LGPL, version not stated (`resolve.S`, `ssp.c`) |
| 70 | `SunPro` (libm) |
| 4 | Red Hat notice with a SunPro-style grant (libm) |
| 6 | `BSD-3-Clause` |
| 2 | `BSD-4-Clause-UC` (`inet_net.c`, `syslog.c`) |
| 2 | `BSD-4.3TAHOE` (`random.c`, `random_r.c`) |
| 1 | 1987 Berkeley notice with an acknowledgement clause, no exact SPDX match (`herror.c`) |
| 1 | `LGPL-2.1-only AND Inner-Net-2.0` (`getaddrinfo.c`) |
| 1 | `LGPL-2.1-only AND BSD-3-Clause` (`daemon.c`) |
| 1 | `RSA-MD AND Beerware` (`libcrypt/md5.c`) |
| 6 | `MIT` |
| 1 | `ISC` (`ntop.c`) |
| 2 | ISC grant with a BSD disclaimer, no exact SPDX match (`cexp.c`, `sincos.c`) |
| 10 | Public domain statement (the malloc files and three libm files) |
| 1 | Copyright line only (`malloc_usable_size.c`) |
| 32 | No notice in the file |

`getaddrinfo`, `herror`, `syslog`, `inet_network`, `random`, `daemon` and
`crypt` are exported by `libuClibc-1.0.48.so`, so these notices reach firmware.
libiconv is present in the source archive but was not built.

## Libraries from the build machine

These were not in any earlier record:

- 42 of 43 x86-64 programs are static. They include the C library of the build
  machine, Ubuntu 22.04; the C++ programs also include its libstdc++ 11.4.0. The
  exact Ubuntu package revisions are not recorded, and neither their source nor
  their notices are in the release.
- GDB is the exception. It loads `libzstd.so.1`, `liblzma.so.5`, `libm` and
  `libc` from the user's system. Those files are not shipped.

## Notice gaps in the toolchain archive

`share/licenses` contains the main GPL/LGPL texts and the GMP, MPFR, MPC, Expat,
ncurses, crosstool-NG and Linux notices. It contains none of these:

- the zlib notice;
- the BSD notices for libbacktrace, gprof and the ncurses termcap reader;
- the uClibc-ng BSD-4-Clause-UC, 4.3BSD, Inner Net, RSA-MD, Beerware, SunPro,
  ISC and MIT notices;
- any notice for Ubuntu glibc.

The reason is that crosstool-NG copies files named like `COPYING` or `LICENSE`;
these notices exist only inside source files. They remain available in the two
source bundles of the same release, except for the Ubuntu libraries.

`tools/toolchain/embedded-notices.py` now collects these notices during a
toolchain build. It also adds the Ubuntu copyright files and package versions.
The published `toolchain-source-ssp-v1` archive is unchanged.

[toolchain-source-ssp-v2](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v2)
was built with this script in
[run 53348899136](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53348899136).
A comparison of the two unpacked compiler archives gave:

- 2,237 files and links are byte-for-byte the same;
- 11 license files were added: five `NOTICES-FROM-SOURCE.txt` and six files in
  `share/licenses/build-host/`;
- only `build.log.bz2` differs.

The package source bundles have the same content. In the build source bundle
only the recipe scripts differ.

## Result

Every named component has a file-level license result. All three records stay
`partial`, and no single SPDX expression applies to an asset. Open items:

1. Check that firmware images carry the uClibc-ng notices.
2. Keep the source of the Ubuntu libraries, or build the host libraries from
   pinned source.
3. Decide how to treat the `LGPL-2.0-only` and `LGPL-2.1-only` files that are
   linked into one C library, and the files without a usable notice.
4. Produce a link map to replace name-based resolution.
