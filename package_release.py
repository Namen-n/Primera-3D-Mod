# SPDX-License-Identifier: AGPL-3.0-only
"""Create the standalone client ZIP from an explicit runtime-only allowlist."""
from pathlib import Path
import argparse
import hashlib
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent
FILES = {
    'Primera-3D.exe': 'bin/Primera-3D.exe',
    'compatibility.json': 'compatibility.json',
    'bin/launch.exe': 'bin/launch.exe',
    'bin/scene_probe.dll': 'bin/scene_probe.dll',
    'licenses/LICENSE': 'LICENSE',
    'licenses/AUTHORS.md': 'AUTHORS.md',
    'licenses/THIRD_PARTY.md': 'THIRD_PARTY.md',
    'licenses/ASSET_CREDITS.txt': 'ASSET_CREDITS.txt',
    'README.md': 'README.md',
}


def package(destination):
    destination.parent.mkdir(parents=True,exist_ok=True)
    for name,relative in FILES.items():
        path = ROOT / relative
        if not path.is_file() or path.resolve() != path or path.is_symlink():
            raise ValueError(f'Invalid runtime file: {name}')
    with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for name,relative in FILES.items():
            archive.write(ROOT / relative,name)
    with zipfile.ZipFile(destination) as archive:
        assert set(archive.namelist())==set(FILES)
        assert archive.testzip() is None
        for name,relative in FILES.items():
            assert archive.read(name)==(ROOT/relative).read_bytes()
    print(destination, destination.stat().st_size, hashlib.sha256(destination.read_bytes()).hexdigest())


def installer(wix):
    obj = ROOT / 'bin/Primera-3D.wixobj'
    target = ROOT / 'package/Primera-3D.msi'
    subprocess.run([wix/'candle.exe', '-nologo', '-out', obj, 'Installer.wxs'], cwd=ROOT, check=True)
    subprocess.run([wix/'light.exe', '-nologo', '-spdb', '-cultures:ru-ru', '-ext', wix/'WixUIExtension.dll',
                    '-out', target, obj], cwd=ROOT, check=True)
    print(target, target.stat().st_size, hashlib.sha256(target.read_bytes()).hexdigest())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wix', type=Path, help='Also build the MSI with WiX 3.14.1 from this directory')
    args = parser.parse_args()
    package(ROOT/'package/Primera-3D.zip')
    if args.wix:
        installer(args.wix.resolve())
