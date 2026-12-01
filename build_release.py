"""Build a key-free Windows executable, setup and matching update manifest."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
parser = argparse.ArgumentParser()
parser.add_argument('--repo', default=os.environ.get('GITHUB_REPOSITORY', ''))
args = parser.parse_args()
if args.repo and not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', args.repo):
    parser.error('GitHub deposu owner/repo biçiminde olmalıdır.')
version = (ROOT / 'version.txt').read_text(encoding='utf-8').strip()
if not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', version):
    parser.error('version.txt x.y.z biçiminde olmalıdır.')
if os.name != 'nt':
    parser.error('Windows x64 gereklidir.')
(ROOT / 'update_settings.json').write_text(json.dumps({'repository': args.repo}), encoding='utf-8')
subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile', '--windowed',
                '--name', 'NodeDeskManager', '--icon', 'nodedesk.ico',
                '--add-data', 'nodedesk.ico;.', '--add-data', 'version.txt;.',
                '--add-data', 'update_settings.json;.', 'manager_gui.py'], check=True)
possible = [shutil.which('ISCC.exe'), str(Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')) / 'Inno Setup 6' / 'ISCC.exe'), str(Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs' / 'Inno Setup 6' / 'ISCC.exe')]
iscc = next((x for x in possible if x and Path(x).is_file()), None)
if not iscc:
    raise SystemExit('Inno Setup 6 (ISCC.exe) bulunamadı.')
subprocess.run([iscc, f'/DAppVersion={version}', 'NodeDeskManager.iss'], check=True)
asset = ROOT / 'release' / 'NodeDeskManager-Setup.exe'
if args.repo:
    manifest = {'version': version, 'url': f'https://github.com/{args.repo}/releases/download/v{version}/{asset.name}',
                'sha256': hashlib.sha256(asset.read_bytes()).hexdigest(), 'size': asset.stat().st_size,
                'notes': (ROOT / 'release_notes.txt').read_text(encoding='utf-8').strip()}
    (asset.parent / 'latest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
else:
    (asset.parent / 'latest.json').unlink(missing_ok=True)
    print('Depo tanımsız: yerel kurulum oluşturuldu, çevrimiçi güncelleme kapalı.')
print(f'Hazır: {asset}')
