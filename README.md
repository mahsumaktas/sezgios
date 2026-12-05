# SezgiOS

[English](README.en.md) · [Kod haritası ve arama](MAP.md) · [Rust kılavuzu](rust-kaynaklari/README.md)

SezgiOS projenin çalışma adıdır.

Sanal ARM64 kartta kendi Rust imajıyla açılan bir SezgiOS konsolu var. Komutlar gerçek seri port sürücüsünden geçer. İş kuyrukları zamanlama kuralını denemek için kullanılan sayaçlardır. [Küçük adımlarla yol haritası](YOL.md)

Uzun vadeli sorumuz şu. Bir cihaz, üzerindeki iş değiştiğinde işlemci ve belleği nasıl paylaştıracağını kendisi seçerse kullanıcı daha az bekler mi?

İlk sürümün işi her deneyi gözle görülebilir kılmak. [Proje günlüğü](GUNLUK.md) tarih sırasıyla ne yaptığımızı ve kanıtlarını gösterir. [İlk tasarım kararı](kararlar/0001-kayit-temeli.md) neden buradan başladığımızı açıklar.

Yeni geliştirmelerde ilk kod taslağını yerel model yazar. Codex kabul ölçütünü önceden belirler, taslağı okur, bağımsız testleri çalıştırır ve kabul edilen değişikliği kaydeder. [İş bölümünün gerekçesi](kararlar/0002-yerel-model.md)

## MacBook'ta SezgiOS'u aç

Bu Mac'te [SezgiOS.command](SezgiOS.command) dosyasını Finder'da çift tıkla. Terminal penceresinde `sezgi>` görünür. `help` yazıp Enter'a bas. Bir örnek için sırayla `b`, `next`, `lend`, `next` ve `status` gir. İlk seçimde B bekler, ikinci seçimde B çalışır. Çıkmak için Ctrl+A'ya bas, bırak, ardından küçük `x` tuşuna bas.

Yeni bir Mac'te önce QEMU'yu (`brew install qemu`) ve kurulu olmayan çapraz derleyiciyi (`sh tools/boot-env.sh`) hazırla. Kaynak dizininde `sh tools/build-boot.sh` imajı üretir. `python3 tools/boot.py run` konsolu, `python3 tools/boot.py test` ise kanıt üreten seri testini başlatır. [Açılış ve seri testi](kanit/arm64-ilk-001/seri-001/report.json)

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
