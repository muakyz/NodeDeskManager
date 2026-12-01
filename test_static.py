"""PySide6 kurulmadan da calisan basit kaynaksal regresyon kontrolleri."""
import ast
import hashlib
from pathlib import Path

folder=Path(__file__).resolve().parent
manager_src=(folder/'manager_gui.py').read_text(encoding='utf-8')
widgets_src=(folder/'modern_components.py').read_text(encoding='utf-8')
backend_src=(folder/'manager_backend.py').read_bytes()
existing=Path(__file__).parents[1]/'HomeLabControl'/'manager_backend.py'

ast.parse(manager_src)
ast.parse(widgets_src)
assert 'class MachineCard' in widgets_src and 'class UsageRing' in widgets_src
assert "metrics.get('cpu')" in widgets_src
assert "metrics.get('memory')" in widgets_src
assert "drive.get('percent')" in widgets_src
assert "self.backend.submit(ids,'exec'" in manager_src
assert 'Toplu komut' not in manager_src
assert 'self.refresh_overview()' in manager_src
assert 'self.reflow_overview()' in manager_src
assert "'online':False" in manager_src
assert "'last_seen'" in manager_src
assert 'self.backend.submit(ids,\'power\'' in manager_src
assert 'self.backend.upload(' in manager_src
assert "self.backend.submit(ids,'list_dir'" in manager_src
assert 'service_action' in manager_src
if existing.exists():
    assert hashlib.sha256(backend_src).digest()==hashlib.sha256(existing.read_bytes()).digest(), 'Backend degisti!'
print('OK: Protokol degismedi; toplu komut onayi yok; kaynaklar sentaktik olarak gecerli.')
