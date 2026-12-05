# SezgiOS

[English](README.md) · [Kod haritası ve arama](MAP.md) · [Rust kılavuzu](rust-kaynaklari/README.md)

SezgiOS, Rust ile yazılmış küçük bir ARM64 işletim sistemidir. Aynı zamanda küçük yerel yapay zekâ modelleriyle sistem yazılımı geliştirme deneyidir: modeller her modülün taslağını yazar, modelin değiştiremediği dondurulmuş bir kabul sınaması taslağın kabul edilip edilmeyeceğine karar verir, her istek, yanıt ve başarısızlık kayda geçer.

**Durum, Aralık 2026.** SezgiOS, QEMU'nun `virt` kartında MMU kapalı açılır. Aynı adres alanını paylaşan iki EL1 görevi zamanlayıcı kesmeleriyle sırayla çalışır. Seri konsol, ekran belleği ve virtio diski vardır. Süreç yalıtımı yapılmadı: ilk iki adres alanlı deney `SEZGI EL0 MMU FAIL` yazdı. Gerçek donanımda çalıştırılmadı. 0.1-alpha kuyruğu kabul ettiği modülleri, sürüm kendi kabulünü geçene kadar yerel bir Git deposunda tutar. [Proje günlüğü](GUNLUK.md) · [Alfa planı](gece/README.md)

Sanal ARM64 kartta kendi Rust imajıyla açılan bir SezgiOS konsolu var. Komutlar gerçek seri port sürücüsünden geçer. İş kuyrukları zamanlama kuralını denemek için kullanılan sayaçlardır. [Küçük adımlarla yol haritası](YOL.md)

Uzun vadeli sorumuz şu. Bir cihaz, üzerindeki iş değiştiğinde işlemci ve belleği nasıl paylaştıracağını kendisi seçerse kullanıcı daha az bekler mi?

İlk sürümün işi her deneyi gözle görülebilir kılmak. [Proje günlüğü](GUNLUK.md) tarih sırasıyla ne yaptığımızı ve kanıtlarını gösterir. [İlk tasarım kararı](kararlar/0001-kayit-temeli.md) neden buradan başladığımızı açıklar.

Yerel model, kabul ölçütü önceden belirlenmiş işin ilk taslağını yazar. Bağımsız inceleyen değişikliği okur, beklenen sonucu kendisi hesaplar ve sınar. İlk deneylerde bu incelemeyi Codex üstlendi. [İlk iş bölümü](kararlar/0002-yerel-model.md)

## İki aylık yerel geliştirmeyi başlat

Mac’te [Gece.command](Gece.command) dosyasına çift tıkla veya depo kökünde `./Gece.command` çalıştır. Ctrl+C duraklatır. Aynı komut kaldığı yerden sürdürür. `--onizleme` doğrulanmış örnek sisteme girer, `--plan` 35 görevi listeler, `--durum` ilerlemeyi gösterir, `--ac` kabul edilen sürümü açar. [5 Aralık–4 Şubat planı](gece/README.md)

## Yerel kodlama ajanını çalıştırma

Depo kökünde npm ile Pi Coding Agent 1.8.0 kur (Node ≥22.19.0). Başlatıcı Python ≥3.9 gerektirir. Bu Mac’te dört yerel profil var. `qwen4` Qwen4-35B-A3B, `qwen` Qwen3.8-27B, `bonsai` Ternary-Bonsai-2.5-27B ve `inkling` Inkling-2-Mini kullanır. Aşağıdaki komutlar kurulumu denetler ve bir mimari oturum açar.

```sh
npm ci --prefix ajanlar/runtime --ignore-scripts
~/.local/bin/inkling-unbound start
python3 tools/yerel_ajan.py --doctor
python3 tools/yerel_ajan.py inkling --rol mimar --lang tr
```

Aynı model ve rolün son oturumuna `--devam` ile dön. Tek bir istekten sonra çıkmak için `-p` kullan. `mimar` tasarlar, `gelistirici` dosyaları düzenler, `inceleyen` taslağı denetler. Model seçmeden çalıştırırsan `mimar` Inkling’i, `gelistirici` ve `inceleyen` Qwen4’ü açar. Rol belirtilmezse Türkçe mimar oturumu başlar. Önceki bir oturuma dönerken kullandığın modeli ve rolü belirt. İngilizce metni `--lang en` ile seç. Bir geliştirme isteğinde dosyayı, Rust simgesini ve bağımsız kabul örneğini belirt. Yeni modülün notları ve kod haritası girdileri iki dilde tutulur. İnceleyen ayrı bir oturumda aynı dosyayı ve test raporunu açabilir.

```sh
python3 tools/yerel_ajan.py qwen4 --rol gelistirici --lang tr
python3 tools/yerel_ajan.py inkling --rol mimar --lang tr --devam
python3 tools/yerel_ajan.py --rol inceleyen --lang tr -p "boot/timer.rs dosyasını oku, timer denetimini çalıştır ve rapor yolunu ver."
```

Model değiştirirken açık ajan oturumunu kapat. Başlatıcı, gerektiğinde Inkling’in belleği serbest bırakmasını bekler.

Denetimi bağımsız tekrarlamak için `python3 tools/agent_check.py timer` komutunu çalıştır ve yazdırdığı raporu aç. Dört modelin sonuçları ve hangi işte hangisini kullanacağımız karşılaştırma kararında kayıtlıdır. [Modeller ve seçim](kararlar/0007-model-secimi.md) · [Ajan kararı](kararlar/0006-yerel-ajan.md) · [Günlük](GUNLUK.md)

## MacBook'ta SezgiOS'u aç

Bu Mac'te Finder'dan [SezgiOS.command](SezgiOS.command) dosyasını çift tıkla. Bir Terminal ve SezgiOS'un 640×480 grafik penceresi açılır. **B EKLE** düğmesine bir kez tıkla. B sayacı 1 olur. Terminal'de `next` yazıp Enter'a bas. Sabit kural ilk sırayı boş A'ya ayırdığı için B bekler. Sonra `lend` ve `next` gir. B seçilir, ekrandaki B sayacı sıfıra iner. `help` tüm komutları gösterir. Çıkmak için Terminal'de Ctrl+A'ya bas, bırak ve küçük `x` tuşuna bas. Kuyruklar bu sürümde RAM'dedir.

Aynı Terminal'de `save 42` gir. `SAVED 42` yanıtını gördükten sonra çıkıp aynı başlatıcıyı yeniden aç. `load` komutu `VALUE 42` döndürür. İlk kayıttan önce yanıt `EMPTY` olur. Tek bir ondalık tamsayı (0–4294967295) saklanır. Başlatıcı diski bu proje kopyasında `.sezgios/disk.raw` yolunda oluşturur. [Mac başlatıcısı](kanit/arm64-disk-001/mac-baslatici.json)

Yeni bir Mac'te QEMU'yu (`brew install qemu`) ve çapraz derleyiciyi (`sh tools/boot-env.sh`) kur. Pencereli imajı kaynak koddan `sh tools/build-boot.sh screen` ile üret, `python3 tools/boot.py run --screen` ile aç. Yalnız seri konsol için aynı iki komutu sırasıyla `screen` ve `--screen` seçeneklerini kaldırarak çalıştır.

Seri kabul testi için `python3 tools/boot.py test`, grafik ve tıklama testi için `python3 tools/test_screen.py --output target/ekran-001` kullan. Grafik testine her defasında yeni bir kayıt klasörü ver. [Gerçek ekran görüntüsü](kanit/arm64-ekran-001/gorsel-002/03-pointer-b.png) · [Grafik deneyi](kanit/arm64-ekran-001/gorsel-002/report.json) · [Seri deneyi](kanit/arm64-ilk-001/seri-001/report.json)

Seri ve grafik imajlarını derledikten sonra disk kabulünü yeni bir çıktı klasörüyle çalıştır. Test geçici diskler oluşturur. [Disk kabul kaydı](kanit/arm64-disk-001/vm-01/report.json)

```sh
python3 tools/test_disk.py --screen --output target/disk-001
```

Konsolda `tasks` yazarak iki Rust görevini çalıştır. Altı zamanlayıcı kesmesinden sonra konsol `ticks=6` ve her görevin döngü sayısını yazar. İki sayaç da sıfırdan büyüktür ve zamanlamaya göre değişir. Kabul testini tekrarlamak için seri imajı `sh tools/build-boot.sh` ile derle ve `python3 tools/test_tasks.py --output target/tasks-001` komutuna yeni bir çıktı dizini ver. [QEMU kabulü](kanit/arm64-gorev-001/vm-02/report.json)

## Yeni bir makinede derleme

Ana makine testleri Python 3.9 veya daha yenisini ve yalnızca standart kütüphaneyi ister. Git isteğe bağlıdır. `git` komutu `PATH` içindeyse kayıt aracı sürümü de saklar. Rust testleri Cargo ister. Çekirdek, Rust 1.100.0 ve `aarch64-unknown-none-softfloat` hedefini ister.

`sh tools/boot-env.sh` bu derleyiciyi `$XDG_CACHE_HOME/sezgios` altına kurar; bu değişken yoksa `~/.cache/sezgios` kullanılır. `PATH` üzerindeki varsayılan `rustc` değişmez. Kurulum, Apple Silicon ve Intel macOS ile aarch64 ve x86_64 Linux üzerinde çalışır. Başka bir ana makinede `SEZGI_RUSTC` değişkenini bu hedefe sahip bir Rust 1.100.0 derleyicisine ayarla.

`qemu-system-aarch64` komutu `PATH` üzerinde olacak şekilde QEMU 10.0 ya da üstünü kur; açılış aracı `virt-10.0` makinesini ister. macOS için `brew install qemu`. Ubuntu 26.04 ya da üstü için `sudo apt install qemu-system-arm` (bu paket ARM64 öykünücüsünü getirir). Daha eski Debian ve Ubuntu sürümleri daha eski QEMU getirir. Depo kökünde:

```sh
sh tools/boot-env.sh
sh tools/build-boot.sh
python3 tools/boot.py test
cargo test --offline --locked
python3 -m unittest discover -s tests
```

`SezgiOS.command` Mac pencere başlatıcısıdır ve QEMU’nun Cocoa ekranını kullanır. Linux’ta `python3 tools/boot.py run --screen` QEMU’nun varsayılan ekranını açar; bu QEMU derlemesinin bir grafik arayüzü olmalıdır.

İki aylık kuyruk olan `./Gece.command` yalnız macOS’ta çalışır. Kabul derlemesi `sandbox-exec` içinde yapılır ve `/Applications/Xcode.app` altındaki Xcode araç zinciriyle bağlanır. Linux çekirdeği derleyip açabilir. Bu kabul kapısını çalıştıramaz.

Yerel model profilleri isteğe bağlıdır. Ana makine testleri ve QEMU onları başlatmaz. Varsayılan yollar, ajanların ölçüldüğü makinede `~/Models` altındaki ağırlıklardır. Bir profili `SEZGI_QWEN4_GGUF`, `SEZGI_BONSAI_GGUF`, `SEZGI_QWEN_GGUF`, `SEZGI_QWEN4_LLAMA_SERVER`, `SEZGI_BONSAI_LLAMA_SERVER`, `SEZGI_LLAMA_SERVER` veya `SEZGI_QWEN_TEMPLATE` ile değiştir. `inkling` profili önceden çalışan bir sunucu bekler. `SEZGI_PI`, Pi Coding Agent 1.8.0 çalıştırılabilir dosyasını seçer. Çevrimdışı Rust kılavuzu ve donanım belgeleri de isteğe bağlıdır: `python3 rust-kaynaklari/hazirla.py` ve `python3 rust-kaynaklari/donanim.py`. İkinci komut `pdftotext` ve `dtc` ister.

`kosular/` ve `kanit/` altındaki kayıtlar, onları üreten makinenin mutlak yollarını saklar. Bunlar kanıttır; kendi yolların için örnek değildir.

## İlk örnek

İki kuyrukta sekiz iş var. İlk iki işlem dilimi A’ya, üçüncüsü B’ye ayrılıyor ve sıra tekrarlanıyor. Sekizinci dilimde A boş, B’de hâlâ bekleyen bir iş var. Deney bu dilimin neden boş geçtiğini kaydediyor. Bu küçük örnekte her kararı elle kontrol edebiliriz. Dilim sayısı bir benzetim çıktısıdır. Gerçek CPU süresi veya telefon hızı için ayrıca donanım ölçümü gerekir.

## Çalıştırma

Depo kökünde Rust ve Cargo ile modülü sına. İkinci komut, A’da beş ve B’de üç iş varken dilimi hangi kuyruğun kullandığını gösterir.

```sh
cargo test --offline --locked
cargo run --offline --locked -p sezgi-scheduler --example check_trace -- odunc 5 3
```

Referans deney ve kayıt aracı için Python 3.9 veya üzeri ve standart kütüphane yeterli. Git varsa kullanılan sürüm de kayda geçer. Tam test kümesi Rust karşılaştırmasını derlemek için Cargo ve Rust kullanır.

```sh
python3 kayit.py listele
python3 kayit.py calistir deneyler/sabit_cpu.py girdiler/ornek.json --neden "Sabit sırada hangi dilim boş kalıyor?"
```

Çalıştırma ilk satırda koşu kimliğini verir. Aşağıdaki komutlarda KIMLIK yerine bu değeri yaz.

```sh
python3 kayit.py goster KIMLIK
python3 kayit.py dogrula KIMLIK
python3 kayit.py tekrarla KIMLIK --neden "Aynı kod ve girdi aynı kararları üretiyor mu?"
python3 -m unittest discover -s tests -v
```

## Bir koşuyu okuma

Her çalıştırma `kosular/KIMLIK/` altında yeni bir klasör açar. Başlarken kimlik verildiği için devam eden bir koşunun dosyaları da izlenebilir.

| Merak ettiğim şey | Açacağım dosya |
|---|---|
| Neden çalıştırıldı? Hangi komut, sistem, Python ve Git sürümü kullanıldı? Hangi koşunun tekrarı? | `baslangic.json` |
| Hangi adım ne zaman gerçekleşti? En son hangi adım yazıldı? | `olaylar.jsonl` |
| Çalıştırmaya verilen kaynak ve girdi tam olarak neydi? | `deney.py`, `girdi.json`, `kayit.py` |
| Deney hangi dosyalar üzerinde çalıştı? | `calisma/` |
| Deney ne yazdı? Hata mesajı neydi? | `stdout.log`, `stderr.log` |
| Her dilimde hangi iş seçildi ve neden? Sonuç neydi? | `ciktilar/kararlar.jsonl`, `ciktilar/sonuc.json` |
| Çıkış kodu, geçen süre ve dosyaların SHA-256 değerleri ne? | `ozet.json` |

Zaman damgaları UTC’dir. Geçen süre koşuyu başlatan bilgisayarda monoton saatle ölçülür. İlk örnekteki soyut işlem dilimleri ayrı alandadır. `ozet.json` yazılana kadar durum **açık veya yarım** görünür. Hatalı bir deney de eksiksiz kaydedilebilir. `dogrula` kaydın bütünlüğünü denetler. `tekrarla` doğrulama sonrası saklanan deney ve girdiyi o anki kayıt aracı ve Python ile çalıştırır.

## Kaydın kapsamı

Bugün kayıt kapsamına bu araçla başlatılan tek dosyalı Python deneyleri, açıkça verilen JSON girdisi ve deneyin ürettiği dosyalar giriyor. Yeni bir bileşen eklerken gözlemek istediğimiz olayları da tanımlayacağız. Terminal geçmişi, tüm bilgisayar trafiği veya fiziksel cihaz telemetrisi kendiliğinden kayda girmez. Deneyler çalıştıran kullanıcının dosya izinlerine sahiptir. Yalnızca inceleyip güvendiğimiz deneyleri ve paylaşılabilir girdileri kullanırız.

Ham kayıtlar bu yerel Git deposunda tutulur. Kesilen bir süreç son yazabildiği olaya kadar incelenebilir. Ani güç kaybında diske ulaşmamış veriler kaybolabilir. Makine dışı yedek ve imzalı arşiv ayrı işlerdir.

## Katkı

Sorun kaydı ve değişiklik isteği açabilirsin. Her Markdown notunun aynı klasörde Türkçe `ad.md` ve İngilizce `ad.en.md` sürümü vardır. Tek istisna kök README'dir: `README.md` İngilizce, `README.tr.md` Türkçedir. `tests/test_docs.py` çiftleri ve bağlantıları denetler. `kosular/` ve `kanit/` altındaki kayıtlı kanıtı, `gece/kabul/`, `gece/plan.json` ve `gece/tracks/` altındaki dondurulmuş kuyruk dosyalarını değiştirme. Bir değişikliği geçirmek için testi gevşetme. Değişiklik isteği açmadan önce `cargo test --offline --locked` ve `python3 -m unittest discover -s tests` çalıştır. Kuyruğun macOS sandbox testleri yalnız Mac'te koşar. [Proje kuralları](AGENTS.md) · [Yayın kararı](kararlar/0009-acik-kaynak-yayini.md)

## Lisans

[Apache Lisansı 2.0](LICENSE-APACHE) ya da [MIT lisansı](LICENSE-MIT), hangisini seçersen. Açıkça aksini belirtmedikçe, bu projeye eklenmek üzere gönderdiğin her katkı, Apache-2.0 lisansındaki tanımıyla, ek koşul olmadan yukarıdaki gibi iki lisanslı olur.
