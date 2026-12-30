# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 TheSameEli
"""Check original DMI frames against the generated renderer classifications."""
from pathlib import Path
from PIL import Image
import argparse
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from asset_utils import fingerprint, default_assets_root

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--assets-root', type=Path, default=default_assets_root(__file__), help='Primera/BandaStation checkout (default: PRIMERA_ROOT, BANDASTATION_ROOT, or the sibling Primera directory)')
args = parser.parse_args()
assets_root = args.assets_root.resolve()
header=(root/'geometry.generated.h').read_text().split('geometryHints[] = {')[1].split('};')[0]
frames=re.findall(r'\{0x([a-f0-9]+)ull,(\d+),(\d+)\}',header)
hints={int(h,16):int(k) for h,k,_ in frames}
mechs={int(h,16):int(axis) for h,k,axis in frames if k=='60'}
counts={39:0,49:0,17:0,23:0,50:0,51:0,14:0,36:0,52:0,53:0,6:0,32:0,60:0,61:0,62:0,63:0,64:0,65:0,66:0}
for path in [
    'icons/obj/structures.dmi', 'icons/obj/machines/kitchen_stove.dmi', 'icons/hud/screen_gen.dmi',
    'modular_bandastation/objects/icons/obj/structures/flags.dmi',
    'icons/mob/rideables/mecha.dmi', 'icons/mob/rideables/coop_mech.dmi',
    'icons/obj/machines/kitchen.dmi', 'icons/obj/machines/barsigns.dmi',
    'modular_bandastation/barsigns/icons/barsigns.dmi',
    'icons/obj/doors/shutters.dmi', 'icons/obj/doors/shutters_radiation.dmi', 'icons/obj/doors/shutters_window.dmi',
    'icons/bandastation/windows/window.dmi', 'icons/bandastation/windows/reinforced_window.dmi',
    'modular_bandastation/aesthetics/windows/icons/directional.dmi',
    'modular_bandastation/aesthetics/airlocks/icons/large/large.dmi',
    'modular_bandastation/aesthetics/airlocks/icons/large/overlays.dmi',
    'icons/obj/doors/airlocks/multi_tile/public/glass.dmi',
    'icons/obj/machines/sec.dmi', 'icons/obj/smooth_structures/catwalk.dmi',
    'icons/obj/doors/doorfireglass.dmi', 'icons/obj/chairs.dmi',
    'modular_bandastation/aesthetics/lightswitch/icons/lightswitch.dmi',
    'modular_bandastation/aesthetics/airalarm/icons/airalarm.dmi',
    'modular_bandastation/aesthetics/firealarm/icons/firealarm.dmi',
    'modular_bandastation/aesthetics/apc/icons/apc.dmi',
    'modular_bandastation/aesthetics/lights/icons/lighting.dmi',
    'modular_bandastation/aesthetics/lights/icons/lighting_overlay.dmi',
    'icons/obj/doors/windoor.dmi', 'modular_bandastation/aesthetics/windoors/icons/windoors.dmi',
    'icons/obj/machines/recycling.dmi', 'icons/obj/pipes_n_cables/disposal.dmi',
    'modular_bandastation/aesthetics/disposal/icons/disposal.dmi',
]:
    im=Image.open(assets_root/path);meta=im.info['Description'];im=im.convert('RGBA');w=int(re.search(r'width\s*=\s*(\d+)',meta)[1]);height=int(re.search(r'height\s*=\s*(\d+)',meta)[1]);index=0
    for block in re.split(r'^state\s*=',meta,flags=re.M)[1:]:
        name=block.splitlines()[0].strip().strip('"');d=re.search(r'dirs\s*=\s*(\d+)',block);f=re.search(r'frames\s*=\s*(\d+)',block);count=(int(d[1]) if d else 1)*(int(f[1]) if f else 1)
        expected=49 if 'windoor' in path and name.endswith('open') else 17 if name.startswith(('conveyor','pipe','conpipe')) else 23 if 'disposal' in path and (name in ('disposal','disposal-flush','trashcan','condisposal') or name.startswith('dispover-')) else 0
        if '/multi_tile/' in path or '/airlocks/icons/large/' in path: expected=52
        if '/rideables/' in path and name in ('ripley','ripley-open','clarke','gygax','hauler','savannah_ivanov_1_1'): expected=60
        if '/kitchen.dmi' in path and name.startswith('griddle'): expected=61
        if '/barsigns.dmi' in path and not name.endswith('-light-mask'): expected=62
        if '/doors/shutters' in path: expected=63
        if name=='plasticflaps': expected=64
        if path.endswith('/flags.dmi') and name.startswith('flag_'): expected=14
        if path.endswith('/flags.dmi') and name.startswith('folded_'):
            for at in range(index,index+count):
                x=at%(im.width//w)*w
                y=at//(im.width//w)*height
                assert hints.get(fingerprint(im.crop((x,y,x+w,y+height))))!=14,(path,name)
        if name in ('range_off','range_on','stove') and '/kitchen' in path: expected=65
        if name=='arrow_large_white_still': expected=66
        if '/bandastation/windows/' in path and name: expected=6
        if '/directional.dmi' in path and name in ('window','r_window'): expected=32
        if '/catwalk.dmi' in path: expected=17
        if '/sec.dmi' in path and name.startswith('recharger'): expected=53
        if 'doorfire' in path and name.endswith('_open'): expected=50
        if '/chairs.dmi' in path and name in ('chair','wooden_chair','plastic_chair','stool'): expected=51
        if 'windoor' in path and name in ('left','right','leftsecure','rightsecure','clockwork'): expected=39
        if name and any(part in path for part in ('/lightswitch/', '/airalarm/', '/firealarm/', '/apc/')): expected=14
        if '/lights/' in path and name.startswith(('tube', 'bulb')) and d and int(d[1]) == 4: expected=36
        if expected:
            for at in range(index,index+count):
                x=at%(im.width//w)*w;y=at//(im.width//w)*height;tile=im.crop((x,y,x+w,y+height))
                if tile.getbbox():
                    assert hints.get(fingerprint(tile))==expected,(path,name,hints.get(fingerprint(tile)),expected)
                    if expected==60:
                        assert mechs[fingerprint(tile)]=={'ripley-open':1,'clarke':3}.get(name,2),name
                    counts[expected]+=1
        index+=count
assert all(counts.values())
print('Geometry frames by class (39/49 closed/open windoors, 14/36 panels/lamps):',counts)
