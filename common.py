"""LabControl protocol: authenticated, encrypted messages over LAN WebSockets."""
import json
from pathlib import Path
import sys
from cryptography.fernet import Fernet, InvalidToken

PORT = 8765
CHUNK = 96 * 1024
MAX_MESSAGE = 2 * 1024 * 1024


def resource_path(filename):
    """Prefer operator-maintained config near EXE, then embedded config."""
    sidecar = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent / filename
    if sidecar.exists():
        return sidecar
    if getattr(sys, 'frozen', False):
        embedded = Path(sys._MEIPASS) / filename
        if embedded.exists():
            return embedded
    return sidecar


def load_config(name):
    if name == 'manager_config.json':
        from manager_settings import existing_config
        p = existing_config()
        if p is None:
            raise RuntimeError('Mevcut manager_config.json dosyası gerekli.')
    else:
        p = resource_path(name)
    if not p.exists():
        raise RuntimeError(f"{name} bulunamadi. Once setup_keys.py calistirin: {p}")
    value = json.loads(p.read_text(encoding='utf-8-sig'))
    Fernet(value['shared_key'].encode('ascii'))
    return value


class SecureCodec:
    def __init__(self, key):
        self.fernet = Fernet(key.encode('ascii') if isinstance(key, str) else key)

    def encode(self, obj):
        payload = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        if len(payload) > MAX_MESSAGE:
            raise ValueError('Mesaj boyutu siniri asildi')
        return self.fernet.encrypt(payload)

    def decode(self, raw):
        if not isinstance(raw, bytes):
            raise ValueError('Metin mesaji kabul edilmiyor')
        try:
            result = self.fernet.decrypt(raw, ttl=300)
        except InvalidToken as exc:
            raise ValueError('Anahtar dogrulanamadi veya mesaj zaman asimina ugradi') from exc
        return json.loads(result.decode('utf-8'))
