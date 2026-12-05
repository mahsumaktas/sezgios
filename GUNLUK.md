# Proje günlüğü

[English](GUNLUK.en.md)

## 5 Aralık 2026 · Başlangıç

Yeni yerel depo açıldı. Uzun vadede iş yüküne göre kaynaklarını ayarlayabilen bir sistem araştıracağız. İlk sorumuz bir deneyin kaynaklarını, kararlarını, hatasını ve tekrarını başkasının da görebilip göremediği. [Karar 0001](kararlar/0001-kayit-temeli.md)

| Koşu | Gözlem | Kanıt |
|---|---|---|
| İlk başarı | Sekiz iş dokuz dilimde tamamlandı. Sekizinci dilim A’ya ayrılmıştı. A boşken B3 sırasını bekledi. | [Dokuz karar](kosular/20261204T232839Z-133538239a37/ciktilar/kararlar.jsonl) · [Girdi ve sürüm bilgisi](kosular/20261204T232839Z-133538239a37/baslangic.json) |
| Kasıtlı hata | Beklenti sıfır boş dilimdi. Bir boş dilim ölçüldü. Deney iki değeri de yazıp 1 koduyla çıktı. | [Hata mesajı](kosular/20261204T232839Z-6aa26d927350/stderr.log) · [Özet](kosular/20261204T232839Z-6aa26d927350/ozet.json) |
| İlk koşunun tekrarı | Saklanan kod ve girdiyle dokuz karar ve sonuç dosyası bayt bayt eşleşti. | [Tekrarın kaynağı](kosular/20261204T232843Z-3aa08fb7b4bf/baslangic.json) · [Sonuç](kosular/20261204T232843Z-3aa08fb7b4bf/ciktilar/sonuc.json) |

Üç koşunun her birinde 11 dosya SHA-256 ile doğrulandı. Deney sürecinin geçtiği dört kayıt aşaması ve zamanları [ilk olay günlüğünde](kosular/20261204T232839Z-133538239a37/olaylar.jsonl) görülebilir.

Depo temiz bir klasöre klonlandı. Altı test geçti. Arşivdeki üç kayıt doğrulandı. Temiz kopyadaki yeni koşunun kararları ve sonucu da ilk koşuyla bayt bayt eşleşti. [Komutlar ve çıktıları](kanit/ilk-temiz-kopya.txt)

**Sonraki küçük deney.** A boşken B’de iş varsa o dilimi B’ye ver. Aynı girdide toplam dilim ve işlerin bekleme süresini karşılaştır. İki kuyruk da doluyken sabit payın korunduğunu ikinci bir girdiyle denetle.

## 5 Aralık 2026 · SezgiOS ve yerel modelin ilk kodu

SezgiOS çalışma adını kullanmaya başladık. Inkling boş CPU dilimini diğer kuyruğa veren deneyi yazdı. İlk tam taslağın toplam süreleri doğru görünse de çalıştırdığı işlerin sırası yanlıştı. Codex incelemesinin ardından Inkling kodu düzeltti. Son kabulde yanıltıcı bir günlük mesajı da ayrı testle yakalandı. [Üretim ve inceleme kaydı](kanit/yerel-model-001/INCELEME.md)

| Aynı anda hazır olan işler | Sabit A,A,B | Boş dilimi ödünç ver | Kanıt |
|---|---|---|---|
| A’da 5, B’de 3 | 9 dilim, toplam bekleme 29 | 8 dilim, toplam bekleme 28 | [Sonuç](kosular/20261204T235448Z-975e0dbe3a3e/ciktilar/sonuc.json) · [Her işin beklemesi](kosular/20261204T235448Z-975e0dbe3a3e/ciktilar/kararlar.jsonl) |
| A’da 4, B’de 2 | 6 dilim, toplam bekleme 15 | 6 dilim, toplam bekleme 15 | [Sonuç](kosular/20261204T235448Z-eebf365e1585/ciktilar/sonuc.json) |

İlk girdide yalnız B3 bir dilim daha erken çalıştı. İkinci girdide iki kural her işi aynı dilimde çalıştırdı. On test iki Python sürümünde geçti. Tekrarda kararlar ve sonuç dosyası bayt düzeyinde eşleşti. [Test çıktısı](kanit/yerel-model-001/kabul.txt) · [Tekrar kaydı](kosular/20261204T235453Z-64d0bdf37500/baslangic.json)

**Sonraki soru.** B’deki bir iş çalıştırma başladıktan sonra gelirse, o andan itibaren kaç dilim bekler? Bir sonraki deney bu durumu ayrı bir girdiyle ölçebilir.

## 5 Aralık 2026 · Modülleri bulmak ve ayrı sınamak

Depodaki sekiz proje notunun her biri artık Türkçe ve İngilizce okunabiliyor. Kod haritası her bileşeni giriş noktasına ve testine bağlıyor. Kabul sırasında varsayılan Python araması altı etkin dosya gösterdi. Arşivlerdeki 27 Python kopyası yalnız ham kayıtlarda arama açıldığında göründü. [Kod haritası](MAP.md) · [Dil ve modül kararı](kararlar/0003-moduller-ve-diller.md)

Yerel Inkling kuyruk seçimini bağımsız işlev olarak yazdı. Codex işlevin önkoşulunu belgeledi, benzetimle bağlantısını kurdu ve kuyrukları değiştirmeden karar verdiğini sınadı. İki iş yükünde karar ve sonuç dosyaları önceki sürümle bayt bayt eşleşti. On dört test Python 3.9.6 ve 3.15.2 ile geçti. [Modelin girdisi ve yanıtı](kanit/yerel-model-002/uretim.json) · [Komutlar ve kanıtlar](kanit/yerel-model-002/kabul.txt)

## 5 Aralık 2026 · İlk sistem bileşeni Rust ile çalışıyor

Inkling CPU dilimi seçim kuralının ilk `no_std` Rust taslağını yazdı. Codex yinelenen kuyruk eşleştirmesini sadeleştirdi, arayüzü belgeledi ve geliştirme bilgisayarında çalıştırılan karşılaştırma örneğini ekledi. Modül harici paket, dosya erişimi veya bellek ayırıcı gerektirmiyor. [Kaynak](crates/scheduler/src/lib.rs) · [Modelin girdisi ve yanıtı](kanit/yerel-model-003/uretim.json)

Temiz kaynak kopyasında iki Rust testi ve Python ile başlatılan 15 test geçti. Karşılaştırma testi 28 kuyruk çifti ve iki politika için her dilimde ayrılan kuyruğu, kullanılan kuyruğu, işi, sıra numarasını ve beklemeyi karşılaştırdı. 56 senaryonun tamamı eşleşti. Derleme ve çalıştırma ARM64 macOS üzerinde yapıldı. Bağımsız işletim sistemi açılışı henüz sınanmadı. [Kabul çıktısı](kanit/yerel-model-003/kabul.txt)

## 5 Aralık 2026 · Rust ve Python zamanlama ölçümü

**Soru.** CPU kuyruğunu seçmenin, gerekçeyi üretmenin ve her kararı kaydetmenin maliyeti iki dilde nasıl değişiyor? Beklentimiz, kaydın maliyeti arttıkça iki uygulama arasındaki oranın küçülmesiydi.

Apple M5, CPython 3.15.2, Rust 1.100.0 ve optimize edilmiş `release` derlemesi kullanıldı. Sabit tohumla üretilmiş aynı 150.000 girdi iki politikayı ve üç geçerli kuyruk durumunu içerdi. Koşullar önceden belleğe alındı. Her senaryoda bir ısınma çiftini izleyen 12 ölçüm çiftinin çalışma sırası dönüşümlüydü. Deney iki kez çalıştırıldı. Tablo toplam 24 örnekte 150.000 kararın medyan duvar saati süresini veriyor. Derleme, süreç başlatma, girdi okuma ve doğrulama zamanlamanın dışında.

| Senaryo | Rust | Python | Python süresi / Rust süresi |
|---|---:|---:|---:|
| Kuyruk seçimi | 0,161 ms | 20,17 ms | 125,2 |
| Seçim ve aynı Türkçe gerekçe | 5,09 ms | 25,82 ms | 5,07 |
| Seçim, gerekçe ve satır başına dosyaya yazım | 295,19 ms | 359,46 ms | 1,22 |

İlk satırda Rust doğrudan `decide` kullanır. Python tarafında mevcut referansın gerekçe üretmeyen eşdeğerini ölçtük. Diğer iki satırda mevcut Python `choose_queue` işlevi çağrıldı ve Rust aynı gerekçeyi üretti. Her zamanlanan örneğin karar dizisi Python referansıyla bire bir karşılaştırıldı. Son satırdaki 7.999.462 baytlık UTF-8 günlük her örnekte aynı SHA-256 değerini verdi. Her satırda kullanıcı alanındaki tampon boşaltıldı. `fsync` çağrılmadı. Rust salt seçimde 24 çiftin tamamında ve dosya yazımında 21 çiftte daha kısa sürdü.

Bu ölçüm hazır girdiler üzerindeki işlem hacmini gösterir. Tek bir kesmeye yanıt süresi, cihazın pil tüketimi veya işletim sistemi açılış süresi ayrı ölçümler gerektirir. Tekrarlamak için depo kökünde `python3 kanit/rust-python-zaman-001/bench.py` çalıştır. [Ölçüm kodu](kanit/rust-python-zaman-001/bench.py) · [Rust ölçüm döngüsü](crates/scheduler/examples/time_policy.rs) · [Birinci seri](kanit/rust-python-zaman-001/ham.json) · [İkinci seri](kanit/rust-python-zaman-001/tekrar.json)

## 5 Aralık 2026 · Ajanlar için çevrimdışı Rust kaynakları

Kurulu 1.100.0 derleyicisiyle eşleşen resmî belgeleri ve üç kütüphanenin kaynaklarını doğruladık. Depodan ağsız 14 sayfa sorgusu çalıştı. Büyük dosyalar yerelde tutuluyor. Temiz bir kopyada kurulum betiği aynı içerikleri indirebiliyor. [Rust kılavuzu](rust-kaynaklari/README.md) · [Bütünlük ve sorgu kaydı](kanit/rust-kaynaklari-001/kabul.json)

Aynı yerel Inkling'e aynı ARM64 sorusu önce kaynaksız, sonra elle seçilen belge bölümüyle verildi. Doğru maddeler 3/4'ten 4/4'e çıktı. Fark, Rust'ın varsayılan bağlayıcısı `lld` idi. Ayrı bir görevde modelden `no_std` Rust kodu istedik. İki ilk yanıt da derlenmedi. Belgeli yanıtta `dismiss` yanlışlıkla yöntem olarak çağrılmıştı. Codex'in düzelttiği örnek derlendi, başarı ve geri alma testleri geçti. İki görev de tek model ve sabit tohumla denendi. [Soru ve puanlama](kanit/rust-kaynaklari-001/ajan.json) · [Kod, istemler ve derleyici hataları](kanit/rust-kaynaklari-001/kod.json) · [Çalışan örnek](rust-kaynaklari/ornekler/drop_guard.rs)

## 5 Aralık 2026 · Dış Rust bilgi paketi

Arşivdeki 2.612 dosyanın bütünlüğünü denetledik. Beş bölümdeki 247 dosyayı yerel kaynaklara ekledik. Dört dosya sabit upstream revizyonlarıyla eşleşti. Kurulu derleyici, paket özetindeki async örneğinde E0277 verdi ve düzeltilmiş imzayı kabul etti. [İnceleme ve kullanım](rust-kaynaklari/paket-2026-12-05.md) · [Ham kayıt](kanit/rust-paket-001/inceleme.json)

## 5 Aralık 2026 · İlk ARM64 açılışı ve etkileşimli konsol

Önce A, A, B politikasını ana makinede sınadık, sonra ELF giriş adresini ve sanal kartın seri portunu doğruladık. Hiç girdi vermeden Rust imajı açılış satırını ve istemi yazdı. Kurulum sırasında Homebrew, QEMU için glib ve zstd sürümlerini de yükseltti. [Başlangıç testi](kanit/arm64-ilk-001/baslangic.json) · [Kart](kanit/arm64-ilk-001/kart.json) · [Araçlar](kanit/arm64-ilk-001/araclar.txt) · [ELF](kanit/arm64-ilk-001/imaj.json) · [İlk açılış](kanit/arm64-ilk-001/ilk-acilis.json)

Sanal kartta komut girişi, satır sınırı, sabit ve ödünç seçimleri ve temiz yeniden açılış doğrulandı. Sessiz imaj açılış denetiminden geçemedi. Yerel modelin satır taşınca girdinin geri kalanını komut olarak yorumlayabilen taslağı düzeltildi. Ana makine terminalinin fazladan satır başı üretmesi gerçek terminal testinde yakalandı. Bu sürümde kuyruk girdileri sayısaldır ve kararlar `next` ile ilerler. [Seri testler](kanit/arm64-ilk-001/seri-001/report.json) · [Konuk model taslağı](kanit/arm64-ilk-001/yerel-model.json) · [Ana makine model taslağı](kanit/arm64-ilk-001/host-model.json) · [Sıralı hedefler](YOL.md)

## 5 Aralık 2026 · İlk grafik ekran ve tıklama

Rust kodu, sanal ekranın 640×480 pikselini çiziyor. İlk koşuda arka plan, iki düğmenin rengi ve sayaçların rakam desenleri piksel düzeyinde doğrulandı. Çerçeve arabelleği için ramfb, tıklama için virtio tablet kullanıldı. Seçim kuralı, grafik pencere ve seri konsol aynı iki sayacı kullanıyor. Bu prototipte konuk girdi beklerken aygıtları döngü içinde yokluyor. [İlk koşu](kanit/arm64-ekran-001/gorsel-001/report.json) · [Ekran taslağı](kanit/arm64-ekran-001/yerel-model.json) · [Test taslağı](kanit/arm64-ekran-001/test-model.json)

A düğmesinin ilk pikseline yapılan tıklama bir piksel dışarı yuvarlanıyordu. Düzeltme sonrası basılı tutma, boş alan, düğme kenarları ve ardışık basışlar gerçek QEMU girdisiyle sınandı. Son kabulde A/B sayaçları sırasıyla 0/0, 1/0, 1/1, 2/1 oldu. Mac başlatıcısında grafik pencereyle birlikte konsol cevap verdi ve çıkış kısayolu çalıştı. [Kenar düzeltmesi ve ham girdiler](kanit/arm64-ekran-001/pointer-model.json) · [Son grafik koşusu](kanit/arm64-ekran-001/gorsel-002/report.json) · [Mac başlatıcısı](kanit/arm64-ekran-001/mac-pencere.json) · [Seri test tekrarı](kanit/arm64-ekran-001/seri-tekrar/report.json)

Temiz kaynak kopyasında iki imaj yeniden derlendi. İki imajın ve dört ekran görüntüsünün baytları önceki koşuyla eşleşti. Ana makinede 24 Python testi ve 2 Rust politika testi geçti. [Temiz kopya kaydı](kanit/arm64-ekran-001/temiz-kopya.json)

## 5 Aralık 2026 · Sanal diskte ilk kullanıcı değeri

İlk koşuda `load` komutu `ERR command` döndürdü. Yeni imaj 42 değerini yazdı. `SAVED 42` yanıtından sonra QEMU süreci zorla kapatıldı ve yeniden başlatılan konuk `VALUE 42` döndürdü. Kabul testi disk baytlarını bağımsız beklentiyle karşılaştırdı. Mac başlatıcısının ikinci açılışında da değer 42, kuyruk sayaçları 0/0 idi. [İlk koşu](kanit/arm64-disk-001/vm-00/report.json) · [QEMU kabulü](kanit/arm64-disk-001/vm-01/report.json) · [Mac başlatıcısı](kanit/arm64-disk-001/mac-baslatici.json)

Temiz kaynak kopyasında iki imaj yeniden derlendi. 12 QEMU sürecinde 41 seri konsol beklentisi ve 12 tam disk karşılaştırması geçti. [Temiz kopya kaydı](kanit/arm64-disk-001/temiz-kopya.json)

## 5 Aralık 2026 · Zamanlayıcı kesmesiyle iki görev

Başlangıç imajı `tasks` için `ERR command` döndürdü. İlk çalışan imajda görevler assembly ile yazılmıştı. Kabul edilen imajda iki görev ve geçiş kuralı Rust ile yazıldı. Test aynı açılışta iki kez, ardından yeni açılışta bir kez çalıştı. Yeni açılışta QEMU altı kez IRQ 30 kaydetti. Kesilen komut adresi sırayla A’da `0x400835d0`, B’de `0x400835ec` oldu. Konuk A için 262449, B için 273906 döngü saydı, ardından `ping` komutunu yanıtladı ve diskten 73 değerini geri okudu. [Başlangıç](kanit/arm64-gorev-001/vm-00/report.json) · [Assembly koşusu](kanit/arm64-gorev-001/vm-01/report.json) · [QEMU kabulü](kanit/arm64-gorev-001/vm-02/report.json) · [Kesme izi](kanit/arm64-gorev-001/vm-02/cold.irq) · [Seri konsol](kanit/arm64-gorev-001/vm-02/cold.serial)

Zamanlayıcı kesmesi maskelendiğinde sıfır kesme ve `ERR tasks timer timeout` görüldü. Sürekli A seçildiğinde altı kesme ve `ERR tasks task stalled` görüldü. İki konuk da ardından `ping` komutunu yanıtladı. [Olumsuz kontroller](kanit/arm64-gorev-001/olumsuz-02/report.json)

Temiz kopyadaki ilk başlatıcı testi 92 değerini kaydettikten sonra çıkışı beklerken zaman aşımına uğradı. Düzeltilen test Ctrl+A ve ardından x gönderirken sözde terminali okumayı sürdürdü. Başlatıcı iki kez 0 koduyla kapandı. İkinci açılışta 92 geri okundu ve `tasks` yeniden çalıştı. [İlk deneme](kanit/arm64-gorev-001/temiz-kopya.json) · [Temiz kopya ve Mac başlatıcısı](kanit/arm64-gorev-001/temiz-kopya-02.json)

## 5 Aralık 2026 · Yerel Rust ajanları

Pi Coding Agent 1.8.0 ile aynı zamanlama hatasını iki ayrı kaynak kopyasına koyduk. Qwen3.8-27B ilk istekte `decide` fonksiyonunu okuyup düzeltti. Inkling-2-Mini iki denemede olmayan bir aracı çağırdı ve yanıt sınırına ulaştı. Dosya, simge ve `read` → `edit` sırasını belirten istekle düzeltmeyi tamamladı. İki kopya da bağımsız Rust testlerinden ve 56 girdili Rust/Python karşılaştırmasından geçti. İnceleme, ilgili 28 kaynak ve test dosyasının önceki commit ile bayt bayt eşleştiğini doğruladı. [Önceden belirlenen görev](kanit/yerel-ajan-001/deney.json) · [Araç çağrıları, ilk hatalar ve bağımsız sonuçlar](kanit/yerel-ajan-001/zamanlama.json)

Inkling, yerel servis kimliğini denetleyen ilk taslakta her girdi için `False` döndürdü. Kabul edilen uygulama, yanıtın model listesinde beklenen kimliği arar. [Ham taslak](kanit/yerel-ajan-001/yerel-taslak.json) · [Servis testleri](tests/test_local_backend.py)

Inkling mimar rolünde yerel Rust belgesini açtı ve volatile erişimin atomiklik sağlamadığını açıkladı. Aygıta erişirken adresin donanımda gerçekten kullanılabilir olması koşulunu rol metnine ekledik. İlk Qwen incelemesi uzun dosya okuduktan sonra tek tokenla kesildi. Aynı Türkçe isteği, sayfalı okuma ve yerel token sayımıyla tekrarladık. Qwen 143 satırın tamamını beş parçada okudu, `timer` denetimini çalıştırdı ve gerçek rapor yolunu verdi. Altı denetim alanı ve 39 Python testi geçti. [Oturum sonuçları](kanit/yerel-ajan-001/kabul.json) · [QEMU testi](kanit/yerel-ajan-001/qemu-inceleme.json) · [Seri çıktı](kanit/yerel-ajan-001/qemu/cold.serial)

Son yapılandırmayla ilk görev metnini yeni, bozuk bir kopyada aynen tekrarladık. Inkling ek ipucu istemeden dosyayı iki parçada okudu ve düzenledi. İlk test 101 koduyla başarısız oldu, düzeltme sonrası 56 girdi birleşimi geçti. Bu deneyin sonucu seçtiğimiz küçük görev için geçerlidir. [Son Inkling tekrarı](kanit/yerel-ajan-001/son-tekrar.json)

## 5 Aralık 2026 · Dört yerel modelle Rust geliştirme

32 GiB M5 Mac’te Qwen4-35B-A3B ve Ternary-Bonsai-2.5-27B kuruldu. Dört Pi ajan profili aynı dondurulmuş kaynaklarla toplam 12 ilk deneme yaptı. Qwen4 geliştirme ve inceleme, Inkling mimari için varsayılan oldu. Qwen4 ve Bonsai’nin işlevleri ayrı ARM64 sınamasında 246 girdiyi geçti. İlk taslakta Qwen4’ün kendi testleri iki hatalı beklenti içeriyordu. Bonsai’nin Türkçe notu İngilizceydi. [Seçim gerekçesi](kararlar/0007-model-secimi.md) · [Karşılaştırma](kanit/yerel-modeller-002/sonuc.json) · [Dosya doğrulaması](kanit/yerel-modeller-002/dosyalar.json)

Her profilin araç çağrıları, son yanıtları ve değişen dosyaları ayrı kaydedildi. [Qwen4](kanit/yerel-modeller-002/qwen4.json) · [Inkling](kanit/yerel-modeller-002/inkling.json) · [Bonsai](kanit/yerel-modeller-002/bonsai.json) · [Qwen3.8](kanit/yerel-modeller-002/qwen.json)

## 5 Aralık 2026 · İki aylık kuyruğun ilk iki görevi

Inkling tasarladı, Qwen4 iki Rust modülünü yazdı ve ayrı oturumlarda inceledi. İlk modül bir adres aralığındaki ilk tam sayfayı buldu. Ev sahibi Mac’te 11 test geçti ve modül sanal ARM64 kartta başarı işareti verdi. İkinci modül ilkini çağırarak sayfaları sırayla ayırdı. Kod yazıldıktan sonra süreci SIGTERM ile durdurduk. Aynı komut aynı çalışma kopyasının inceleme aşamasından devam etti. İkinci görevde önceki modülün testleri dahil 19 test geçti. Tamamlanan provayı yeniden başlatmak yeni olay üretmedi. Ana kuyruk kullanıcının ilk başlatmasına hazır. [Plan](gece/README.md) · [Deneme kayıtları](kanit/gece-001/sonuc.json) · [İki modülün kaynak değişikliği](kanit/gece-001/moduller.patch) · [Seri çıktı](kanit/gece-001/ilk.serial)

## 5 Aralık 2026 · Kullanılabilir alfa provası

35 görevlik kuyruğu referans Rust kaynaklarıyla baştan sona yürüttük. Modüller özel Git geçmişinden bir ARM64 imajına bağlandı. Ayrı bir temiz derlemede önizlemenin SHA-256 özeti aynı çıktı. Dokuz QEMU açılışında 75 konsol denetimi, fare girdisi ve iki ekran görüntüsü doğrulandı. Dört kısa belgeyi ada göre saklama ve açma, önceki notu kurtarma ve gözlenen bütçeyle işleri ilerletme sınandı. Yeni kuyruktaki monitör modu görevini ayrıca Inkling ve Qwen4 yürüttü. Bağımsız kabul dahil 11 ana makine testi ve ARM64 derlemesi geçti.

Kullanıcı modundan çekirdeğe sistem çağrısı deneyinde doğru uygulama geçti, hatalı dönüş değerine sahip örnek sanal işlemcide reddedildi. İki adres alanı deneyinden `SEZGI EL0 MMU FAIL` alındı. Ürün kabulü süreç yalıtımını kapsamıyor. 77 Python testi ve iki Rust testi geçti. Ana ajan kuyruğu kullanıcının ilk başlatmasına hazır. [Görevler ve ölçütler](gece/README.md) · [Prova raporu](kanit/alfa-001/sonuc.json) · [Ekran](kanit/alfa-001/ekran.png) · [Belgeleri yeniden açma](kanit/alfa-001/belgeler.serial) · [Notu kurtarma](kanit/alfa-001/kurtarma.serial)

## 5 Aralık 2026 · Takılan iki görev, 32K pencere ve donanım belgeleri

Ana kuyruk 8 kabulden sonra iki görevde takılmıştı. Kayıtlarda dört neden görüldü: taslaklar `-F unsafe-code` altında yasak olan `#[no_mangle]` yazdı, kuyruğa giden hata özeti yalnız son notu taşıdı, inceleyen doğru taslağı dondurulmuş kabul sınamasını suçlayarak reddetti, iki rol de FNV-1a sabitlerini elle hesaplarken yanıt bütçesini bitirdi. Geliştirici istemi artık izinli yolları ve dört kuralı veriyor. Hata özeti ilk `error` satırlarını ve `left`/`right` değerlerini taşıyor. [Karar](kararlar/0008-gece-istemi-ve-pencere.md) · [Takılma kanıtı](kanit/gece-002/takilma.json)

Qwen4'ün penceresi ölçüldü. İlk koşu istemi kırpmadığı için dört yapılandırmada da pencereyi aştı. Düzeltilmiş koşuda 8K, 16K ve 32K pencerede, istemin başındaki sayı doğru hatırlandı. 32.571 tokenlık istem q8_0 önbellekle 81 saniyede yanıtlandı. Qwen4 artık 32.768 token ve q8_0 önbellekle açılıyor. [İlk koşu](kosular/20261205T174728Z-e94f7ccc81ba/ozet.json) · [Ölçüm](kosular/20261205T174823Z-5502891b97f9/ciktilar/olcumler.jsonl)

Ajanların okuyabileceği 17 donanım belgesi ve kurulu QEMU'dan üretilen cihaz ağacı sabit SHA-256 ile kuruldu: Arm bellek yönetimi, istisna modeli, Generic Timer, GICv2, PL011, Arm Architecture Reference Manual, virtio 1.2, Devicetree belirtimi, QEMU `virt`, Raspberry Pi 5 RP1 ve açılış sayfaları, BCM2712 çekirdek cihaz ağaçları. [Kılavuz](rust-kaynaklari/README.md#donanım-belgeleri) · [Kanıt](kanit/donanim-belgeleri-001/inceleme.json)

Düzeltmelerden sonra kuyruk beş kez duraklatılıp yeni kodla sürdürüldü. Her turda yeni bir takılma nedeni çıktı ve kayda geçti. Kurallar eklendikten sonra kalan bütün hatalar taslağın kendi test kodundaydı: elle hesaplanmış FNV-1a vektörleri, rakamla başlayan test adı, yanlış sayılmış dizgeler ve `&[u8; N]` tür uyuşmazlıkları. Fonksiyonlar bağımsız sınamayı geçiyordu. Artık taslak test yazmıyor, testi dondurulmuş kabul sınaması yapıyor. Sonra iki görevde mimar rolünde Inkling ve yedek Qwen4, tasarıma tam modül ve test yazıp 650 tokenlık yanıtı aştı. Mimar şimdi en çok 150 sözcüklük kodsuz tasarım veriyor. Takılan üç görevin üçü de kabul edildi. Kuyruk 8 kabulden 15 kabule çıktı: bütçe önerisi, not metni, not komutu, not tamponu, sağlama toplamı, not paketleme ve not uygulaması. Son iki görev ilk denemede geçti. 94 Python testi geçti, biri atlandı. [Turlar ve olaylar](kanit/gece-002/takilma.json) · [Karar](kararlar/0008-gece-istemi-ve-pencere.md)
