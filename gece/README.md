# SezgiOS 0.1-alpha · İki aylık sürüm planı

[English](README.en.md)

**4 Şubat 2027 kabul deneyi:** Mac’te ARM64 sanal kartı aç, bir not yaz, iki farklı adla belge sakla. Kartı kapatıp yeniden aç ve doğru belgeyi geri getir. Kaynak monitörü ve ekrandaki kuyruklar girdine cevap vermeli. Son geçerli kaydı geri alabilmelisin. Bu senaryoyu tek bir çekirdek imajı geçer. Kullanıcı modundan sistem çağrısı ayrı bir ARM64 test imajında sınanır.

## Başlat ve kullan

Çalışan ana kuyruğu Finder’dan duraklatmak için [Duraklat.command](../Duraklat.command) dosyasına çift tıkla. İkinci bir Terminal’de `./Gece.command --duraklat` aynı işi yapar. `paused` göründüğünde çalıştırıcı kapanmış ve son aşama kaydedilmiştir. Kabul edilmiş görevler korunur. Yarım kalan model yanıtı devam ederken yeniden üretilir. [Gece.command](../Gece.command) ile devam edebilirsin.

```sh
./Gece.command --onizleme
./Gece.command
./Gece.command --durum
./Gece.command --ac
```

İlk komut bu Mac için hazırlanmış referans önizlemesini açar. İkinci komut yerel ajanların asıl sürümü üretmesini başlatır. Üçüncüsü ilerlemeyi gösterir. Son komut kabul edilen sürümü açar. Pencerede notu ve sistem sayaçlarını görürsün. Metni açılan Terminal’de yazarsın. Örneğin `set merhaba`, `put ilk`, `list` ve `get ilk` komutlarını sırayla dene. Önizlemenin ve asıl sürümün sanal diskleri ayrıdır.

Başlatmak için Finder’da [Gece.command](../Gece.command) dosyasına çift tıklayabilirsin. Ctrl+C görev kuyruğunu duraklatır. Aynı komut son kayıttan devam eder. Mac ve Terminal açık kaldığı sürece çalışır. `--adet 1` bir yeni kabulle, `--dakika 90` bir oturumun süresiyle sınırlar. Etkileşimli sanal karttan çıkmak için Terminal’de Ctrl+A, ardından x tuşuna bas.

## Takvim ve kabul

5 Aralık 2026–4 Şubat 2027 arasında **35 geliştirme görevi ve bir bütünleşik sürüm sınaması** var. Tarihler gözden geçirme tarihleri. Önkoşulu karşılanan iş hemen çalışır. Takvimin son haftasına kadar beklemek gerekmez. Uygulamada ne kadar ilerlenebileceği Mac’in çalışma süresine ve gerçek hata/düzeltme sayısına bağlıdır. `./Gece.command --plan` her dönemin bütün görevlerini Türkçe ve İngilizce gösterir.

| Dönem | Doğrulanacak sonuç |
|---|---|
| 5–11 Aralık | Tam ve hizalı bellek sayfalarını sırayla ayır. Notun kabul ettiği metni ve düzenleme komutlarını tanımla. |
| 12–18 Aralık | Bellek sayfasının sahibini denetle. Not tamponu dolduğunda içeriği koru. Monitörün girişlerini sınırla. |
| 19–25 Aralık | Not üzerinde yaz, ekle, temizle işlemlerini birleştir. Blok bütünlüğünü ve baskı ölçümü filtresini ayrı ayrı doğrula. |
| 26 Aralık–1 Ocak | Yazma izinlerini, sistem çağrısı yetkisini ve belge adını doğrula. Baskıya bağlı bütçeyi ve ilk disk kaydını sına. |
| 2–8 Ocak | Hasarlı not kaydını ayırt et. Görev hatalarını, çağrı sayacını ve monitör ölçümlerini takip et. |
| 9–15 Ocak | Adlı belge ve not kayıtlarını oluştur. Bellek kotasını, sabit bütçeyi ve ARM64 sayfa tanımlayıcısını sınır değerlerde dene. |
| 16–22 Ocak | Diskteki belgeyi geri çöz. Monitörü ve bellek yükü tekrarını çalıştır. Ayrı bir QEMU imajında gerçek kullanıcı modundan çekirdeğe çağrı yap ve kullanıcı moduna dön. |
| 23–29 Ocak | Dört belgenin dizinini yönet. Aynı yükte iki politikayı karşılaştır. Sayfa izinlerine ait hata kayıtlarını bilinen örneklerle sınıflandır. |
| 30 Ocak–4 Şubat | Son politika karşılaştırmasını tekrarla. Kabul edilmiş kaynaklardan tek imaj üret. Ekran, etkileşim, dosyalar, yeniden açılış ve kurtarmayı birlikte doğrula. |

35 görevin 10’u bellek, 8’i not düzenleme, 8’i kaynak monitörü, 4’ü adlı belgeler, 3’ü sistem çağrıları, 2’si sayfa tanımlayıcıları ve bellek hatası tanısı üzerinedir. [Sürüm tanımı](alfa.json) · [Bellek](plan.json) · [Not](tracks/notes.json) · [Monitör](tracks/monitor.json) · [Belgeler](tracks/files.json) · [Sistem çağrıları](tracks/svc.json) · [MMU](tracks/mmu.json)

## Görevi kim devralır?

1. Inkling, proje kurallarını, gereken Rust arayüzlerini ve önceki kabul edilmiş kaynakları okur. Bir tasarım ve bir sınır örneği üretir. Inkling'in yanıtı kullanılamazsa tasarımı Qwen4 yapar.
2. Qwen4 görevde tanımlanan Rust modülünü yazar. Taslak test içermez. Büyük bağımlılıklar için arayüz ve kaynak özeti kullanılır. Derleyici dosyaların tamamını kullanır.
3. Ayrı Qwen4 oturumu taslağı okur. Sabit derleyici ARM64 hedefine derler. Mac’teki korumalı ortamda önceden yazılmış kabul testi ve daha önce kabul edilmiş modüllerin testleri çalışır. Kart davranışı gereken görevlerde QEMU seri port çıktısı da aranır.
4. İnceleyen gerçek sonuçları okur. Kabulde iki dilde modül notu, kod haritaları ve yerel Git kaydı oluşur. Hata çıktısı düzeltme turuna aktarılır. Üç başarısız denemeden sonra bağımsız işler ilerler. İlerleyecek iş kalmazsa aynı çalıştırma takılan görevlere en çok üç tur açar. Aynı komut sonraki oturumda kalan işleri tekrar dener. [Karar](../kararlar/0008-gece-istemi-ve-pencere.md)
5. Son görevden sonra çalıştırıcı kabul edilen Git kaydından ürün imajını derler. Geçici diskle QEMU testini ve ekran denetimini yapar. Aynı kaynakları ikinci, temiz bir dizinde derler. İki imajın SHA-256 özeti eşleşince sürümü kabul eder. Ürün testi başarısızsa tekrar başlatınca kabul edilmiş modülleri koruyarak sürümü yeniden sınar.

## Çıktılar ve kapsam

`.sezgios/gece/alfa/RAPOR.md` son çalışma kopyasına ve sürüm kanıtına bağlanır. `durum.json` son aşamayı, `olaylar.jsonl` olay sırasını, `denemeler/` model isteklerini, görünen yanıtları ve derleme kayıtlarını tutar. Kaynak değişiklikleri, geçici dosyalar ve diskler proje klasöründe kalır. Ajanlar kurulu modelleri ve derleyiciyi yerel olarak kullanır. İlk iki görevlik eski prova `--prova`, ilk sürümdeki on görevlik bellek kuyruğu `--onceki` ile kendi kayıtlarından açılır.

Bu alfa tek kullanıcılı bir ARM64 geliştirme ortamıdır. Dört adlı belge ve her belgede 64 bayt yazdırılabilir ASCII metin destekler. Monitör not alanının doluluğunu ve iş kuyruklarını gözler. EL0 programının çekirdeği çağırıp devam etmesi ayrı bir QEMU imajında ölçülür. İki adres alanını donanımla yalıtma denemesi başarısız oldu. Süreç yalıtımı açık bir kabul maddesidir. Genel süreç yöneticisi, genel dosya sistemi, ağ ve modern tarayıcı bir sonraki ürün kararlarıdır. Fiziksel Raspberry Pi ve Redmi portlarının ayrı açılış, sürücü ve kurtarma kanıtlarına ihtiyacı vardır.

**Alfa erken biterse**, bir sonraki hedef iki ayrı kullanıcı uygulaması açmak, biri durduğunda diğerinde belge yazmayı sürdürmek ve hiçbir belgeyi kaybetmeden yeniden açmaktır. Ardından belge boyutu sınırını aşan dosyalar ve çok sektörlü güncellemelerde güç kesintisi sınanır. Bunlar bir sonraki sürümün kabul ölçütleridir. Mevcut komut 0.1-alpha kabulüyle sonlanır.
