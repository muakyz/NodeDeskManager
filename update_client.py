"""HTTPS-only GitHub release manifest and verified installer download."""
import hashlib
import json
import re
import tempfile
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit
from common import resource_path

MAX_MANIFEST = 128 * 1024
MAX_INSTALLER = 512 * 1024 * 1024
ASSET = 'NodeDeskManager-Setup.exe'
REPO_RE = re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z')


def version_tuple(value):
    if not isinstance(value, str) or not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', value):
        raise ValueError('Geçersiz sürüm numarası')
    return tuple(map(int, value.split('.')))


def bundled_path(name):
    # For packaged builds, the release identity is not overridden by sidecar files.
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS) / name
    return resource_path(name)


def current_version():
    value = bundled_path('version.txt').read_text(encoding='utf-8').strip()
    version_tuple(value)
    return value


def repository():
    p = bundled_path('update_settings.json')
    if not p.is_file():
        return ''
    repo = json.loads(p.read_text(encoding='utf-8')).get('repository', '')
    if repo and not REPO_RE.fullmatch(repo):
        raise ValueError('Geçersiz GitHub depo adresi')
    return repo


def allowed_url(url):
    u = urlsplit(url)
    return (u.scheme == 'https' and u.username is None and u.password is None
            and u.port in (None, 443) and u.hostname in {
                'github.com', 'release-assets.githubusercontent.com',
                'objects.githubusercontent.com', 'github-releases.githubusercontent.com'})


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed_url(newurl):
            raise ValueError('Güvenilmeyen indirme yönlendirmesi')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def open_url(url):
    if not allowed_url(url):
        raise ValueError('Geçersiz güncelleme adresi')
    return urllib.request.build_opener(SafeRedirect()).open(
        urllib.request.Request(url, headers={'User-Agent': 'NodeDeskManager-Updater', 'Accept': 'application/octet-stream'}),
        timeout=20)


def validate_manifest(data, repo):
    if not REPO_RE.fullmatch(repo):
        raise ValueError('Geçersiz GitHub deposu')
    version = data['version']
    version_tuple(version)
    expected = f'https://github.com/{repo}/releases/download/v{version}/{ASSET}'
    if data['url'] != expected:
        raise ValueError('Paket adresi yayımlanan sürümle eşleşmiyor')
    sha = data['sha256']
    if not isinstance(sha, str) or not re.fullmatch(r'[a-f0-9]{64}', sha):
        raise ValueError('Geçersiz SHA256')
    size = data['size']
    if type(size) is not int or not 0 < size <= MAX_INSTALLER:
        raise ValueError('Geçersiz paket boyutu')
    return {'version': version, 'url': expected, 'sha256': sha, 'size': size,
            'notes': str(data.get('notes', ''))[:4000]}


def check_update(repo, installed):
    if not REPO_RE.fullmatch(repo):
        raise ValueError('Güncelleme deposu yapılandırılmamış.')
    with open_url(f'https://github.com/{repo}/releases/latest/download/latest.json') as response:
        raw = response.read(MAX_MANIFEST + 1)
    if len(raw) > MAX_MANIFEST:
        raise ValueError('Güncelleme manifesti çok büyük')
    data = validate_manifest(json.loads(raw), repo)
    return data if version_tuple(data['version']) > version_tuple(installed) else None


def download_update(data, repo):
    data = validate_manifest(data, repo)
    folder = Path(tempfile.mkdtemp(prefix='NodeDeskUpdate-'))
    target = folder / ASSET
    count = 0
    digest = hashlib.sha256()
    try:
        with open_url(data['url']) as response, target.open('xb') as f:
            while True:
                block = response.read(1024 * 1024)
                if not block:
                    break
                count += len(block)
                if count > data['size']:
                    raise ValueError('Paket boyutu aşıldı')
                digest.update(block)
                f.write(block)
        if count != data['size'] or digest.hexdigest() != data['sha256']:
            raise ValueError('Paket bütünlük doğrulaması başarısız')
        return target
    except BaseException:
        target.unlink(missing_ok=True)
        folder.rmdir()
        raise
