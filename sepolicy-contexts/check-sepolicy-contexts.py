#!/usr/bin/env python3
#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

import re
import sys
from argparse import ArgumentParser
from functools import cmp_to_key
from locale import LC_ALL, setlocale, strcoll
from pathlib import Path


def is_entry(line: str) -> bool:
    line = line.strip()
    return bool(line) and not line.startswith('#')


def parse_entry(line: str, is_genfs: bool):
    content = line.rstrip('\r\n')
    eol = line[len(content) :]

    if is_genfs:
        match = re.match(r'^(\S+)\s+(\S+)\s+(\S+)\s+(.+?)\s*$', content)
        if not match:
            return None
        key = f'{match.group(1)} {match.group(2)} {match.group(3)}'
        context = match.group(4)
    else:
        match = re.match(r'^(\S+)\s+(.+?)\s*$', content)
        if not match:
            return None
        key = match.group(1)
        context = match.group(2)

    return key, context, eol


def get_sort_key(key: str) -> str:
    # Sort regex paths like /(odm|vendor/odm)/... by the text after the
    # first parenthesis instead of the parenthesis itself.
    if key.startswith('/('):
        return '/' + key[2:]
    return key


def format_entries(
    lines, is_genfs: bool, sort_only: bool = False, single_space: bool = False
):
    if sort_only:
        return sorted(
            lines,
            key=cmp_to_key(
                lambda a, b: strcoll(a.rstrip('\r\n'), b.rstrip('\r\n'))
            ),
        )

    parsed = []
    for line in lines:
        entry = parse_entry(line, is_genfs)
        if entry is None:
            return None
        parsed.append((line, *entry))

    parsed.sort(
        key=cmp_to_key(
            lambda a, b: strcoll(get_sort_key(a[1]), get_sort_key(b[1]))
        )
    )

    if single_space:
        return [
            f'{key} {context}{eol}'
            for _, key, context, eol in parsed
        ]

    width = max(len(entry[1]) for entry in parsed) + 4
    return [
        f'{key}{" " * (width - len(key))}{context}{eol}'
        for _, key, context, eol in parsed
    ]


def format_file(path: Path, check: bool) -> bool:
    original = path.read_text(encoding='utf-8')
    lines = original.splitlines(keepends=True)
    is_genfs = path.name == 'genfs_contexts'
    sort_only = path.name == 'seapp_contexts'

    output = []
    block = []
    section = ''

    def flush_block():
        nonlocal block
        if not block:
            return True
        single_space = is_genfs and bool(re.match(r'Wakeup\b', section))
        formatted = format_entries(
            block, is_genfs, sort_only, single_space
        )
        if formatted is None:
            print(f'{path}: unable to parse sepolicy contexts entry')
            return False
        output.extend(formatted)
        block = []
        return True

    for line in lines:
        if is_entry(line):
            block.append(line)
        else:
            if not flush_block():
                return False
            stripped = line.lstrip()
            if stripped.startswith('#'):
                section = stripped[1:].strip()
            output.append(line)

    if not flush_block():
        return False

    formatted = ''.join(output)
    if formatted == original:
        return True

    if check:
        print(f'{path}: sepolicy contexts are not formatted correctly')
    else:
        path.write_text(formatted, encoding='utf-8')
        print(f'Formatted {path}')

    return False


def main():
    setlocale(LC_ALL, 'C')

    parser = ArgumentParser(description='Check sepolicy contexts formatting')
    parser.add_argument(
        'files',
        nargs='*',
        help='Files to check',
    )
    parser.add_argument(
        '--check',
        action='store_true',
        help='Check formatting without modifying files',
    )
    args = parser.parse_args()

    if args.files:
        paths = [Path(file) for file in args.files]
    else:
        paths = sorted(Path('sepolicy').rglob('*_contexts'))

    ok = True
    for path in paths:
        if not path.is_file():
            print(f'{path}: file not found')
            ok = False
            continue
        if not format_file(path, args.check):
            ok = False

    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
