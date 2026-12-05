# 0009 · Açık kaynak yayını, lisans ve Grok incelemesi

[English](0009-acik-kaynak-yayini.en.md)

**Tarih** 5 Aralık 2026 · **Durum** Kabul edildi · [Kural 9](../AGENTS.md) için kök README istisnasını getirir.

## Sorun

Depo yalnız bu Mac'te ve özel bir yedekte duruyordu. Lisans yoktu, GitHub ana sayfası Türkçeydi ve dışarıdan gelen biri kurulumu ancak proje günlüğünden çıkarabilirdi.

## Karar

- Proje sahibinin seçimiyle kod MIT ya da Apache-2.0 lisansıyla, kullananın seçimine göre dağıtılır. Rust ekosisteminin yaygın ikili lisansıdır. Telif satırı "The SezgiOS authors" yazar. [MIT](../LICENSE-MIT) · [Apache-2.0](../LICENSE-APACHE)
- GitHub ana sayfası İngilizcedir: `README.md` İngilizce, `README.tr.md` Türkçe. Diğer bütün notlar `ad.md` ve `ad.en.md` kuralına uyar. [Belge testi](../tests/test_docs.py)
- Ana sayfanın ilk paragrafı sınırı açıkça yazar: MMU kapalı, tek adres alanı, süreç yalıtımı yapılmadı, gerçek donanımda çalıştırılmadı.
- GitHub Actions her değişiklikte Ubuntu 26.04'te (QEMU 10.2) pinlenmiş Rust 1.100.0 ile Rust testlerini, çekirdek derlemesini, QEMU seri açılışını ve Python testlerini çalıştırır. Kuyruğun `sandbox-exec` kapısı Mac'te yerel kalır; o testler Linux'ta kendi koşullarıyla atlanır. [İş akışı](../.github/workflows/ci.yml)
- Yayından önce yol haritasındaki fiziksel cihaz hücrelerinden özel altyapı bilgisi çıkarıldı. Bu yüzden son beş commit'in kimliği özel arşivdekinden farklıdır. Daha eski commit'ler ve kuyruğun kayıtlı tabanı değişmedi.

## Grok incelemesi

Grok 4.7, Grok Build 1.0.104 ile ayrı bir kopyada ve korumalı ortamda depoyu baştan sona okudu. Diğer projelere, kimlik bilgilerine ve kullanıcı ayarlarına erişimi kapalıydı. Kanıt dosyalarına ve kuyruğun dondurulmuş planına dokunmadı. 16 bulgu çıkardı, dördünü düzeltti. Commit'leri `Assisted-by: Grok 4.7 via Grok Build 1.0.104` satırını taşır. Düzeltmeleri bu oturum okudu, sonra testleri sandbox dışında yeniden çalıştırdı.

| No | Önem | Bulgu | Durum |
|---|---|---|---|
| F1 | orta | Donanım belgesi aramasında son satır bir bayt kısalıyor ve içindekiler satırı gibi görünebiliyordu. | Düzeltildi, `e132639`, test eklendi |
| F2 | orta | Ürün alt satırındaki sayaçlar 999'u aşınca rakam yerine başka karakter basıyordu. | Düzeltildi, `eb48acd`, test eklendi. Grafik QEMU görüntüsü yeniden alınmadı |
| F3 | orta | Kuyruk, reddedilen taslağı metin olarak kopyalayınca satır sonları değişiyordu. | Düzeltildi, `83156a6`, test eklendi |
| F4 | orta | Yeni bir makinede derleme adımları yazılı değildi. | Düzeltildi, `c7ee6d3` |
| F5 | yüksek | Lisans yoktu. | Bu kararla çözüldü |
| F6 | orta | `kanit/` kayıtları üreten makinenin mutlak yollarını taşıyor. | Bilinçli olarak korunuyor: kayıtlı kanıt değiştirilmez. README bunu belirtir |
| F7 | orta | Kabul derleyicisi Xcode'u sabit yolda arıyor; Linux bu kapıyı çalıştıramaz. | Açık. Profil değişikliği yalnız `sandbox-exec` çalışan bir Mac'te sınanınca yapılır |
| F8 | orta | Ürün bağlantısı her zaman `apple-darwin` araç zinciri seçiyor. | Açık, F7 ile aynı koşul |
| F9 | orta | Özel model profilinin `localhost` istisnası bu ortamda yeniden sınanamadı. | Açık. Sandbox dışındaki testlerde geçiyor |
| F10 | orta | Diskte misafir denetimi ev dizinindeki bir QEMU'yu göremez. | Açık, F7 ile aynı koşul |
| F11 | düşük | Çevrimdışı Rust belgesi paketi her makinede Apple Silicon paketi. | Sonraya bırakıldı: yeni özet ve indirme ister |
| F12 | düşük | Olay günlüğü ve bazı dosya değişimleri `fsync` olmadan yazılıyor. | Sonraya bırakıldı: yalnız elektrik kesintisinde etkili, çalışan kuyruğun disk biçimi değişmesin |
| F13 | düşük | Disk sondası başarısız olursa yeniden denenemiyor. | Açık. Açılışta bir kez çağrılıyor |
| F14 | düşük | 512 baytlık DMA alanı tek `read_volatile` ile kopyalanıyor. | Açık. Değişiklik bir misafir koşusu ister |
| F15 | düşük | Duraklatma yalnız belgelenmiş başlatıcıyla açılan kuyruğu tanıyor. | Bilinçli: katı eşleşme kasıtlı |
| F16 | düşük | Yol haritası tek bir laboratuvarı anlatıyor ve taşınabilir bir ürün planı gibi okunabilir. | Ana sayfanın durum paragrafı sınırı yazar |

## Kabul deneyi

Yayından önce sandbox dışında Python testleri, `cargo test --offline --locked`, çekirdek derlemesi ve `python3 tools/boot.py test` geçti. Bütün yayın geçmişi gitleaks ile ve özel altyapı ile kişisel iletişim bilgisi aramasıyla tarandı. İlk GitHub Actions koşusu yayından sonra izlenir.

## Değiştirme yolu

Lisans dosyaları kökte, paket alanı `crates/scheduler/Cargo.toml` içindedir. Kök README istisnası `tests/test_docs.py` içindeki `es_belge` işlevinde ve kural 9'dadır. CI adımları `.github/workflows/ci.yml` dosyasındadır.
