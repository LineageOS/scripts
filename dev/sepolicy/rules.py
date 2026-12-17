# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import List

from utils.utils import split_normalize_text


def split_rules(lines: List[str]):
    open_set = set(['{', '('])
    close_set = set(['}', ')'])
    level = 0
    quote_level = 0
    block = ''

    pending_macro_end = False
    for line in lines:
        assert '#' not in line

        for c in line:
            # Previous macro ended with ) and this is not an ending char, start a new block
            if pending_macro_end and c != ';':
                pending_macro_end = False
                block = block.strip()
                yield block
                block = ''

            block += c

            # m4 quotes can contain unbalanced braces, parentheses or semicolons
            if c == '`':
                quote_level += 1
                continue
            if c == "'":
                if quote_level > 0:
                    quote_level -= 1
                continue
            if quote_level > 0:
                continue

            if c in open_set:
                level += 1
            elif c in close_set:
                level -= 1

            is_macro_end = level == 0 and c == ')'
            is_rule_end = level == 0 and c == ';'

            if is_macro_end:
                pending_macro_end = True
                continue

            # Handle macro ending with );
            if pending_macro_end and c == ';':
                is_macro_end = True

            if is_macro_end or is_rule_end:
                block = block.strip()
                yield block
                block = ''

    assert not block.strip(), block


def split_normalize_rules_text(text: str):
    # Split into lines, remove empty lines and commented lines
    input_text_lines = split_normalize_text(text)

    # After merging all the input files, split them into top-level
    # macro definitions
    return list(split_rules(input_text_lines))
