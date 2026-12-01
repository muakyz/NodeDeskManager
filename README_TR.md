# NodeDesk Manager 3.1.0 — Kurulum ve otomatik güncelleme

Bu paket, yüklediğiniz **NodeDesk Manager v3** kaynaklarının devamıdır. Manager arayüzü ve Agent haberleşmesi korunmuştur. 192.168.1.137 üzerinde çalışan Manager, eski Agent'larla 8765 portundan haberleşmeye devam eder. Agent kurulumu veya güncellemesi yapılmaz.

## 1. GitHub üzerinden ilk kurulum EXE'sini oluşturma

1. GitHub'da `NodeDeskManager` isimli bir depo oluşturun (depo adı farklı da olabilir). Mevcut güncelleme yöntemi anonim HTTPS indirme yaptığı için **public repo** gerekir. Kaynakları paylaşmak istemiyorsanız bu yöntemi kullanmayın; özel bir güncelleme sunucusu tasarlanmalıdır.
2. Bu ZIP'in içindeki `NodeDeskManager` klasörünün **içeriğini** deponun köküne yükleyin. Gizli `.github/workflows/release.yml` ve `.gitignore` dosyalarını atlamayın. Orijinal ZIP'teki `manager_config.json`, `agent_config.json` veya başka erişim anahtarlarını GitHub'a yüklemeyin.
3. Ana dal `main` veya `master` olmalıdır. İlk yüklemede `version.txt` bulunduğu için **Actions → Windows release** otomatik çalışır. Gerekirse Actions sekmesinde **Run workflow** ile aynı işi başlatabilirsiniz.
4. İş başarıyla tamamlanınca **Releases → v3.1.0 → NodeDeskManager-Setup.exe** dosyasını indirin. `latest.json` güncelleme kontrolü içindir; normal kurulumda indirmeniz gerekmez.
5. 192.168.1.137 üzerindeki eski Manager'ı kapatın (8765 portu serbest kalmalı). Setup dosyasını çalıştırın. İlk açılışta eski arşivinizdeki `manager_config.json` dosyasını seçin. Yeni bağlantı anahtarı oluşturulmaz.
6. Windows Güvenlik Duvarı yeni EXE yoluna izin isterse yalnızca özel/ev ağınıza izin verin. 8765 portunu internete açmayın.

Kurulum kullanıcı bazlıdır: `%LOCALAPPDATA%\Programs\NodeDesk Manager`. Python kurulu olması gerekmez. Başlat menüsü kısayolu otomatik, masaüstü kısayolu isteğe bağlıdır. Setup imzasızdır; Windows SmartScreen uyarısı gösterebilir. Yalnızca kendi deponuzdan üretilen paketi çalıştırın.

## 2. Yeni sürüm yayınlama

Güncellemek istediğiniz Python kaynaklarını değiştirin. Örneğin `manager_gui.py`, `modern_components.py` veya `shortcuts_store.py`.

- `version.txt`: `3.1.0` → `3.1.1` (her yayın için daha yüksek üç parçalı sayısal sürüm).
- `release_notes.txt`: değişikliklerinizi yazın.
- Değişiklikleri `main`/`master` dalına tek commit ile gönderin. `version.txt` değişince Actions derleme başlatır, Setup EXE'yi ve SHA256/byte boyutu içeren `latest.json` dosyasını GitHub Releases'a ekler. Aynı sürüm numarasıyla ikinci yayın yapılmaz.

Örnek:

```bat
git add .
git commit -m "Manager v3.1.1"
git push
```

GitHub deposunun adı otomatik olarak derlemeye dahil edilir; NodeDeck SSH'nin güncelleme domainini değiştirmek gerekmez. Manager, açılışta ve 30 dakikada bir `https://github.com/OWNER/REPO/releases/latest/download/latest.json` adresini kontrol eder. Sol menüden de kontrol edebilirsiniz. Daha yüksek sürüm algılanınca onay ister; onaydan sonra HTTPS üzerinden Setup dosyasını indirir, SHA256 ve boyutu doğrular, yerel kurulumu başlatır ve Manager'ı kapatır. Başarılı sessiz güncellemenin ardından kurulum programı Manager'ı yeniden açar. Bu sırada Agent bağlantıları geçici kesilir; aktif aktarımları bitirin. Kurulum başarısız olursa veya iptal edilirse Başlat menüsünden mevcut Manager'ı yeniden açın.

Güncelleme yalnızca Manager'ı etkiler. GitHub'daki Python dosyaları doğrudan çalıştırılmaz; her sürüm için yeni tam kurulum paketi üretilir. SHA256 paket bütünlüğü sağlar; bağımsız dijital imza değildir. GitHub hesabını iki aşamalı doğrulamayla koruyun.

## 3. Korunan veriler

Aşağıdaki dosyalar `%APPDATA%\NodeDesk\` altında tutulur; kurulum/güncelleme bunlara dokunmaz:

- `manager_config.json` — mevcut Agent ortak bağlantı anahtarı, port, bind ve ağ filtresi
- `devices.json` — bilinen bilgisayarlar
- `shortcuts.json` — CMD/PowerShell kısayolları

Eski Manager farklı bir Windows kullanıcısında çalıştıysa o kullanıcının `%APPDATA%\NodeDesk` klasöründeki cihaz/kısayol dosyalarını yeni kullanıcının aynı klasörüne kopyalamanız gerekebilir. Eski arşivde bulunan özel yapılandırmayı ayrı tutun; bu dağıtım ZIP'ine dahil edilmemiştir. Kurulumdan önce bu üç dosyanın yedeğini alın.

## 4. İsteğe bağlı yerel Windows derlemesi

Windows x64, Python 3.12 x64 ve Inno Setup 6 kurulu bir PC'de `build_manager.bat` dosyasını çalıştırın. GitHub depo adını `owner/repo` biçiminde girin. Boş bırakırsanız yalnızca yerel Setup oluşturulur ve çevrimiçi güncelleme kapalı olur.

Çıktılar:
- `dist\NodeDeskManager.exe`
- `release\NodeDeskManager-Setup.exe`
- `release\latest.json` (depo adı verilmişse)

## 5. Test durumu

`test_static.py` eski GUI özelliklerine ilişkin kontrolleri yapar; `test_updates.py` sayısal sürüm karşılaştırması, downgrade reddi, yanlış URL/özet reddi, doğru/bozuk indirme ve anahtar korumasını test eder. Bu paket Linux ortamında kaynak ve birim testlerinden geçirilmiştir. Windows üzerinde gerçek PyInstaller/Inno Setup derlemesi, GUI ve uçtan uca güncelleme henüz test edilmemiştir. İlk GitHub Actions derlemesi ve Windows üzerinde 3.1.0 → 3.1.1 deneme yayını ile doğrulanmalıdır.
