# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 TheSameEli
"""Deterministic hashes and asset-root helpers used by the DMI tools."""
import os
from pathlib import Path


def default_assets_root(module_file=__file__):
    """Resolve the resource checkout: PRIMERA_ROOT, BANDASTATION_ROOT, then sibling dirs."""
    for variable in ('PRIMERA_ROOT', 'BANDASTATION_ROOT'):
        value = os.environ.get(variable)
        if value:
            return Path(value)
    mod_root = Path(module_file).resolve().parent
    for candidate in (mod_root.parent / 'Primera', mod_root.parent):
        if (candidate / 'icons').is_dir() and (candidate / 'modular_bandastation').is_dir():
            return candidate
    return mod_root.parent


def fingerprint(im):
    data = bytearray(im.convert('RGBA').tobytes())
    for i in range(0, len(data), 4):
        if not data[i + 3]:
            data[i:i+3] = b'\0\0\0'
    value = 14695981039346656037
    for byte in data:
        value = ((value ^ byte) * 1099511628211) & 0xffffffffffffffff
    return value


def alpha_fingerprint(im):
    value = 14695981039346656037
    for byte in bytes((im.width, im.height)) + im.getchannel('A').tobytes():
        value = ((value ^ byte) * 1099511628211) & 0xffffffffffffffff
    return value
