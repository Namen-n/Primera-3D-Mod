# SPDX-License-Identifier: AGPL-3.0-only
"""Index the directional frames of each DMI animation for the first-person renderer."""
import argparse
from itertools import groupby
from pathlib import Path
import re
import struct

from PIL import Image

from asset_utils import default_assets_root, fingerprint


def encode_frame(rgba):
    """Lossless runs of identical pixels, including transparent margins."""
    runs = bytearray()
    for pixel, repeated in groupby(memoryview(rgba).cast('I')):
        count = sum(1 for _ in repeated)
        while count:
            length = min(255, count)
            runs.extend(struct.pack('<BI', length, pixel))
            count -= length
    return struct.pack('<I', len(runs)) + runs


def collect_views(root):
    # Offsets are relative to the pixel block. Offset zero is a blank overlay.
    data = bytearray(4)
    offsets = {}
    groups = {}
    hints = {}
    for folder in ('icons', 'modular_bandastation'):
        for path in sorted((root / folder).rglob('*.dmi')):
            with Image.open(path) as image:
                meta = image.info.get('Description', '')
                if not re.search(r'^\s*dirs\s*=\s*[48]\s*$', meta, re.M):
                    continue
                sheet = image.convert('RGBA')
            width, height = (int(m[1]) if (m := re.search(rf'^\s*{name}\s*=\s*(\d+)', meta, re.M))
                             else 32 for name in ('width', 'height'))
            if not (0 < width <= 1024 and 0 < height <= 1024):
                continue
            columns = sheet.width // width
            index = 0
            for state in re.split(r'^state\s*=', meta, flags=re.M)[1:]:
                dirs, frames = (int(m[1]) if (m := re.search(rf'^\s*{name}\s*=\s*(\d+)', state, re.M))
                                else 1 for name in ('dirs', 'frames'))
                if dirs not in (4, 8):
                    index += dirs * frames
                    continue
                # DMI interleaves directions within a single animation frame.
                for _ in range(frames):
                    hashes, views = [], []
                    for direction in range(dirs):
                        x, y = index % columns * width, index // columns * height
                        index += 1
                        tile = sheet.crop((x, y, x + width, y + height))
                        if not tile.getbbox():
                            hashes.append(None)
                            views.append(0)
                            continue
                        key = (fingerprint(tile), width, height)
                        if key not in offsets:
                            offsets[key] = len(data)
                            data.extend(encode_frame(tile.tobytes()))
                        hashes.append(key)
                        views.append(offsets[key])
                    if len(set(views)) == 1:
                        continue
                    group = tuple(views)
                    if group not in groups:
                        groups[group] = len(data)
                        data.extend(struct.pack(f'<{dirs}I', *views))
                    for key in set(hashes) - {None}:
                        mask = sum(1 << i for i, other in enumerate(hashes) if key == other)
                        # Prefer a pose that unambiguously identifies a map direction.
                        if key not in hints or hints[key][2].bit_count() > mask.bit_count():
                            hints[key] = (groups[group], dirs, mask)
    return hints, data


def compile_views(root, output):
    hints, data = collect_views(root)
    if not hints:
        raise ValueError(f'No directional frames in {root}')
    with output.open('wb') as stream:
        stream.write(struct.pack('<4sI', b'DMI1', len(hints)))
        for (key, w, h), (group, dirs, mask) in sorted(hints.items()):
            stream.write(struct.pack('<QIHHBB2x', key, group, w, h, dirs, mask))
        stream.write(data)
    print(f'{len(hints)} directional images, {output.stat().st_size:,} bytes -> {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets-root', type=Path, default=default_assets_root(__file__))
    args = parser.parse_args()
    compile_views(args.assets_root, Path(__file__).with_name('views.generated.bin'))
