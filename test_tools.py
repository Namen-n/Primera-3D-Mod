# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 TheSameEli
"""Regressions for portable asset tooling and source-only publication boundaries."""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image
from PIL.PngImagePlugin import PngInfo
sys.path.insert(0, str(Path(__file__).resolve().parent))
from asset_utils import default_assets_root, fingerprint
from structure_meshes import build_mesh, FACE, HINT
from structure_glb import glb
from compile_machinery import recipe, variants
from machinery_meshes import machine_mesh, MACHINE
from compile_views import collect_views
from export_source import export_source

ROOT = Path(__file__).resolve().parent


class ToolTests(unittest.TestCase):
    def test_machinery_bodies_and_glass(self):
        rows = json.loads((ROOT/'models/machinery.json').read_text(encoding='utf-8'))['machinery']
        for path, row in rows.items():
            if row[5] and path.split('/')[3:4]!=['door']:
                self.assertIsNone(recipe(path,row))
        for name,style in [('door/airlock/command','airlock'),('door/window','windoor'),
                           ('light','luminaire'),('atmospherics/components/unary/vent_pump','vent'),
                           ('portable_atmospherics/canister/oxygen','canister')]:
            path = '/obj/machinery/'+name
            self.assertEqual(recipe(path,rows[path]),style)
        self.assertEqual(recipe('/obj/machinery/computer',rows['/obj/machinery/computer']),'console')
        self.assertEqual(variants('mw_complete','microwave',[],{'mw','mwo','door_handle'}),['mw','mwo'])
        tex = Image.new('RGBA',(32,32),(100,123,156,255))
        mesh,flags = machine_mesh(tex,'console','computer',1)
        self.assertTrue(flags & MACHINE)
        # The keyboard is angled and distinct from the vertical monitor.
        faces = [FACE.unpack(f) for f in mesh.faces]
        self.assertTrue(any(v[1]!=v[7] and v[2]!=v[8] for v in faces))
        self.assertFalse(any(v[12:16]==(0,0,65535,65535) for v in faces))
        lattice,_ = build_mesh('grille',tex,'grille')
        self.assertEqual(len(lattice.faces),10)
        for face in lattice.faces:
            record = FACE.unpack(face)
            self.assertEqual(set(record[1:12:3]),{0})
            self.assertLessEqual(record[-1],136)

    def test_tabletop_and_rail_footprints(self):
        from compile_structures import rail_facing
        tex = Image.new('RGBA',(32,32),(92,54,18,255))
        for style in ('table','glass_table'):
            mesh,_ = build_mesh(style,tex,'wood_table-0')
            top, = [v for v in map(FACE.unpack,mesh.faces) if set(v[2:12:3])=={12*64}]
            self.assertGreater(top[12],.1*65535)
            self.assertLess(top[14],.9*65535)
            self.assertLessEqual(top[15],.61*65535)
        def bounds(state,direction):
            mesh,_ = build_mesh('railing',tex,state,direction=direction)
            x,y = [],[]
            fx,fy = [(0,1),(0,-1),(1,0),(-1,0)][rail_facing(state,direction)-1]
            for v in map(FACE.unpack,mesh.faces):
                for a,b in zip(v[:12:3],v[1:12:3]):
                    x.append((fy*a+fx*b)/64)
                    y.append((fy*b-fx*a)/64)
            return (min(x),min(y),max(x),max(y))
        self.assertEqual(bounds('railing',1),(-16,13,16,16))
        self.assertEqual(bounds('railing',3),(13,-16,16,16))
        for d in (5,6,7,8):
            self.assertEqual(bounds('railing',d),(-16,-16,16,16))
        self.assertEqual(bounds('railing_corner',1),(13,13,16,16))
        self.assertEqual(bounds('railing_end',1),(-16,13,-13,16))
        self.assertEqual(bounds('railing_end_flip',2),(-16,-16,-13,-13))

    def test_structural_mesh_formats(self):
        tex = Image.new('RGBA',(32,32),(100,123,156,255))
        mesh, flags = build_mesh('tank',tex,'fuel')
        self.assertEqual((HINT.size,FACE.size),(24,34))
        self.assertGreater(len(mesh.faces),200)
        payload = glb(mesh,'tank')
        magic,version,total,n,kind = struct.unpack_from('<4sIII4s',payload)
        self.assertEqual((magic,version,total,kind),(b'glTF',2,len(payload),b'JSON'))
        doc = json.loads(payload[20:20+n])
        self.assertEqual(doc['accessors'][0]['count'],len(mesh.faces)*4)
        self.assertEqual(doc['accessors'][-1]['count'],len(mesh.faces)*6)

    def test_directional_frames_stay_in_their_animation_phase(self):
        # One static tile, then two animation phases in S/N/E/W order.
        meta = PngInfo()
        meta.add_text('Description', 'width = 1\nheight = 1\nstate = "idle"\ndirs = 1\nframes = 1\n'
                                     'state = "move"\ndirs = 4\nframes = 2\n')
        sheet = Image.new('RGBA', (3, 3))
        sheet.putdata([(i, 0, 0, 255) if i else (0, 0, 0, 0)
                       for i in (1, 2, 3, 4, 4, 5, 6, 7, 0)])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'icons').mkdir()
            sheet.save(root / 'icons' / 'test.dmi', format='PNG', pnginfo=meta)
            hints, data = collect_views(root)

        def hint(value):
            return hints[fingerprint(Image.new('RGBA', (1, 1), (value, 0, 0, 255))), 1, 1]

        self.assertEqual(len(hints), 6)
        self.assertEqual(hint(4)[2], 0b1100)
        self.assertNotEqual(hint(3)[0], hint(6)[0])
        group, dirs, mask = hint(6)
        self.assertEqual((dirs, mask), (4, 0b0010))
        south, north, east, west = struct.unpack_from('<4I', data, group)
        self.assertEqual(west, 0)
        self.assertEqual([data[at + 5] for at in (south, north, east)], [5, 6, 7])

    def test_transparent_rgb_is_not_identity(self):
        a = Image.new('RGBA', (2, 2), (255, 0, 100, 0))
        b = Image.new('RGBA', (2, 2), (0, 0, 0, 0))
        self.assertEqual(fingerprint(a), fingerprint(b))
        a.putpixel((0, 0), (255, 0, 100, 255))
        self.assertNotEqual(fingerprint(a), fingerprint(b))

    def test_empty_asset_root_fails_before_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run(
                [sys.executable, str(Path(__file__).with_name('compile_geometry.py')),
                 '--assets-root', temp], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Missing icons/', result.stderr)
            self.assertEqual(list(Path(temp).iterdir()), [])

    def test_source_export_excludes_private_and_runtime_data(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'source'
            manifest = export_source(output)
            self.assertIn('README.md', manifest)
            for name in ('compile_views.py', 'directional_views.h', 'views-resource.cmd', 'views.rc',
                         'Play-Primera3D.ps1', 'ss13_3d.ico', 'ASSET_CREDITS.txt', 'models/primera.json',
                         'structure_meshes.py','structure_models.h','structure_parts.py','structure_glb.py',
                         'compile_machinery.py','machinery_meshes.py','models/machinery.json',
                         'station_devices.py','door_meshes.py'):
                self.assertIn(name, manifest)
            self.assertNotIn('servers.txt', manifest)
            self.assertNotIn('structure-models.ini', manifest)
            self.assertNotIn('server/native_3d_controls.dm', manifest)
            self.assertIn('AUTHORS.md', manifest)
            for name, digest in manifest.items():
                self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), digest)
                self.assertNotIn(Path(name).parts[0], ('bin', 'package', 'research', '.git'))
                self.assertFalse(name.endswith(('.generated.h', '.generated.bin', '.mp3', '.dll', '.exe')))
                if name.endswith('.ico'):
                    self.assertEqual(name, 'ss13_3d.ico')
            marker = output / 'keep-my-file.txt'
            marker.write_text('unchanged', encoding='utf-8')
            with self.assertRaises(FileExistsError):
                export_source(output)
            self.assertEqual(marker.read_text(encoding='utf-8'), 'unchanged')

    def test_abi_manifest_matches_compiled_constants(self):
        compatibility = json.loads((ROOT / 'compatibility.json').read_text(encoding='utf-8'))
        audit = json.loads((ROOT / 'abi-516.1694.json').read_text(encoding='utf-8'))
        header = (ROOT / 'byond_abi.h').read_text(encoding='utf-8')
        self.assertEqual(compatibility['byondVersion'], '516.1694')
        self.assertEqual(audit['version'], compatibility['byondVersion'])
        self.assertEqual(audit['hashes'], compatibility['sha256'])
        constants = {name: int(value, 16) for name, value in re.findall(
            r'constexpr unsigned (\w+) = 0x([0-9a-f]+);', header)}
        compiled = {'hardwareVtable': 'rendererVtable', 'renderScene': 'renderScene',
                    'presentScene': 'presentScene', 'lookupTexture': 'lookupTexture',
                    'getMapText': 'getMapText'}
        for key, constant in compiled.items():
            self.assertEqual(int(audit[key], 16), constants[constant], key)
        stride = re.search(r'constexpr unsigned mapIconStride = (\d+);', header)
        self.assertEqual(int(stride.group(1)), audit['mapIcon']['stride'])

    def test_assets_root_prefers_primera_environment(self):
        with mock.patch.dict(os.environ, {'PRIMERA_ROOT': 'primera-root', 'BANDASTATION_ROOT': 'old-root'}):
            self.assertEqual(default_assets_root(__file__), Path('primera-root'))
        with mock.patch.dict(os.environ, {'BANDASTATION_ROOT': 'old-root'}, clear=True):
            self.assertEqual(default_assets_root(__file__), Path('old-root'))


if __name__ == '__main__':
    unittest.main()
