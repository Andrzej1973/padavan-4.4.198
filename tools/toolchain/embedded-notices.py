#!/usr/bin/env python3
"""Add license notices that exist only inside source files to a toolchain.

crosstool-NG copies files named COPYING or LICENSE. zlib, libbacktrace, gprof
and many uClibc-ng files carry their notice only in a source comment. The
static host programs also contain the C and C++ libraries of the build machine.
"""
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath

NAME = 'NOTICES-FROM-SOURCE.txt'
SOURCE = ('.c', '.h', '.S')
# Other notices repeat the GPL or LGPL texts that crosstool-NG already installs.
TERMS = re.compile(
    r'redistribution and use in source|permission is hereby granted'
    r'|permission to use, copy|license to copy and use|beer-ware'
    r"|provided 'as-is'|licensed under gplv2 or later", re.I)
LIBIBERTY = ('libiberty/',)
# archive, source directories, files or phrases that must be found
COMPONENTS = {
    'binutils': ('binutils-2.40.tar.xz', ('zlib/', 'gprof/') + LIBIBERTY, (
        'zlib/zlib.h', 'gprof/utils.c', 'libiberty/bsearch_r.c')),
    'gcc': ('gcc-10.5.0.tar.xz', ('zlib/', 'libbacktrace/') + LIBIBERTY, (
        'zlib/zlib.h', 'libbacktrace/dwarf.c')),
    'gdb': ('gdb-13.2.tar.xz', ('zlib/', 'libbacktrace/') + LIBIBERTY, (
        'zlib/zlib.h', 'libbacktrace/dwarf.c', 'libiberty/bsearch_r.c')),
    'ncurses': ('ncurses-6.4.tar.gz', ('ncurses/tinfo/read_termcap.c',), (
        'Regents of the University of California',)),
    'uClibc-ng': ('uClibc-ng-1.0.48.tar.xz', (
        'include/', 'ldso/', 'libc/', 'libcrypt/', 'libm/', 'libpthread/',
        'librt/', 'libutil/'), (
        'The Inner Net License', 'All advertising materials mentioning',
        'RSA Data Security, Inc. MD5', 'BEER-WARE', 'Developed at SunPro',
        'Internet Software Consortium', 'William Pitcock', 'Red Hat, Incorporated',
        'released to the public domain')),
}
SKIP = {'contrib', 'examples', 'test', 'testsuite', 'po'}
# Short statements that TERMS does not cover.
EXTRA = {'libc/stdlib/malloc-standard/malloc.c'}
HOST_PACKAGES = ('libc6-dev', 'libstdc++-11-dev')
COMMENT = re.compile(r'/\*.*?\*/', re.S)


def flat(text):
    return re.sub(r'[\s*]+', ' ', text)


def notice(text, always=False):
    """Return the leading comments and later comments that grant permissions."""
    found, position, leading = [], 0, True
    for match in COMMENT.finditer(text):
        leading = leading and not text[position:match.start()].strip()
        position = match.end()
        if leading or TERMS.search(flat(match[0])):
            found.append(match[0])
    if not always and not any(TERMS.search(flat(item)) for item in found):
        return None
    return '\n'.join(found) or None


def collect(archive, prefixes):
    notices = {}
    with tarfile.open(archive) as source:
        for member in source:
            path = PurePosixPath(*PurePosixPath(member.name).parts[1:])
            name = path.as_posix()
            if (not member.isfile() or path.suffix not in SOURCE
                    or not name.startswith(prefixes) or SKIP & set(path.parts)):
                continue
            text = source.extractfile(member).read().decode('utf-8', 'replace')
            found = notice(text, name in EXTRA)
            if found:
                notices.setdefault(found, []).append(name)
    return notices


def render(component, archive, notices):
    parts = [f'Notices copied from source files of {component} ({archive}).\n'
             'Some listed files may not be part of this build.\n']
    for text, names in sorted(notices.items(), key=lambda item: min(item[1])):
        parts.append('=' * 72 + '\n' + '\n'.join(sorted(names)) + '\n'
                     + '-' * 72 + '\n' + text + '\n')
    return '\n'.join(parts)


def add_source_notices(licenses, archives, components=COMPONENTS):
    for component, (archive, prefixes, required) in components.items():
        path = next((folder/archive for folder in archives
                     if (folder/archive).is_file()), None)
        if path is None:
            raise ValueError('Missing source archive: ' + archive)
        text = render(component, archive, collect(path, prefixes))
        for phrase in required:
            if flat(phrase) not in flat(text):
                raise ValueError(f'Notice not found in {archive}: {phrase}')
        target = licenses/component
        if not target.is_dir():
            raise ValueError('Toolchain has no license directory: ' + component)
        (target/NAME).write_text(text, encoding='utf-8')


def add_host_notices(licenses, packages=HOST_PACKAGES, doc=Path('/usr/share/doc'),
                     common=Path('/usr/share/common-licenses')):
    target = licenses/'build-host'
    target.mkdir()
    versions = []
    for package in packages:
        shutil.copyfile(doc/package/'copyright', target/(package + '.copyright'))
        versions.append(subprocess.check_output(
            ['dpkg-query', '-W', '-f=${Package} ${Version} (source ${source:Package} '
             '${source:Version})\n', package], text=True))
    for name in ('GPL-2', 'GPL-3', 'LGPL-2.1'):
        shutil.copyfile(common/name, target/name)
    (target/'README.txt').write_text(
        'The static x86-64 programs of this toolchain contain code from these\n'
        'packages of the build machine:\n\n' + ''.join(versions), encoding='utf-8')


def main():
    if len(sys.argv) < 3:
        raise SystemExit('usage: embedded-notices.py TOOLCHAIN ARCHIVE_DIR...')
    licenses = Path(sys.argv[1])/'share/licenses'
    add_source_notices(licenses, [Path(item) for item in sys.argv[2:]])
    add_host_notices(licenses)
    print('PASS embedded license notices added')


if __name__ == '__main__':
    main()
