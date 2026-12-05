# SezgiOS ile iki aylık yerel geliştirme

[English](README.en.md)

Plan 5 Aralık 2026 ile 4 Şubat 2027 arasını kapsıyor. On görevle fiziksel sayfa ayırmayı, izin ve hata modellerini, ardından bellek paylaşım politikalarını araştırıyoruz. Tarihler hedef dönemler. Mac müsait olduğunda önkoşulu geçen görev hemen çalışır. Kuyruk takvimden önce de bitebilir.

| Dönem | Hedef |
|---|---|
| 2026-12-05 – 2026-12-11 | **Sayfa sınırları**. Tam sayfayı seç ve tükenene kadar sırayla ayır. |
| 2026-12-12 – 2026-12-18 | **Sayfa sahipliği**. Çerçeveyi sahibini doğrulayarak geri ver. |
| 2026-12-19 – 2026-12-25 | **Adres eşleme modeli**. Bir sanal sayfanın ofsetlerini fiziksel çerçeveye çevir. |
| 2026-12-26 – 2027-01-01 | **Erişim izinleri modeli**. Sahipliği ve okuma, yazma, yürütme izinlerini sına. |
| 2027-01-02 – 2027-01-08 | **Hata muhasebesi modeli**. İki görev kaydında hata sayacını ve durdurmayı bağımsız izle. |
| 2027-01-09 – 2027-01-15 | **Bellek baskısı politikaları**. Aynı talepte sabit ve ortak kotanın verdiği sayfa sayısını ölç. |
| 2027-01-16 – 2027-01-22 | **İş yükü tekrarı**. Talep izinde sayfa kaybını, beklemeyi ve en yüksek kullanımı ölç. |
| 2027-01-23 – 2027-01-29 | **Erişim modelini birleştirme**. İzin, çeviri ve hata kayıtlarını birleştirip ikinci görevin erişimini doğrula. |
| 2027-01-30 – 2027-02-04 | **Kabul tekrarı**. Sabit ve ortak kotanın farklarını aynı iz üzerinde sayısal olarak yeniden üret. |

## Başlatma, durdurma ve devam

Finder’da `Gece.command` dosyasına çift tıkla veya proje klasöründe aşağıdaki ilk komutu çalıştır. Uygun görevler Terminal açık kaldığı sürece sırayla ilerler. Ctrl+C duraklatır. Aynı komut son tamamlanan aşamadan devam eder. Çalışırken Mac açık kalmalı. Başlatıcı boşta kalma nedeniyle uyumayı önler. Kapağın kapanması, elektrik kesintisi veya yeniden başlatma çalışmayı kesebilir. Son tamamlanan aşama diskte kayıtlıdır.

```sh
./Gece.command
./Gece.command --durum
./Gece.command --dakika 90
./Gece.command --adet 1
```

Son iki örnek bir oturumu 90 dakika veya bir yeni kabul ile sınırlar. `./Gece.command --prova` ilk iki bağımlı görevi ayrı ve kalıcı bir prova kuyruğunda yürütür. Provanın durumuna bakmak için `--durum` ekle. [Başlatıcı](../Gece.command) · [Makinenin okuduğu görevler ve kabul ölçütleri](plan.json)

## Bir görev nasıl ilerler?

1. Inkling, Rust arayüzünü, klasördeki proje kurallarını ve daha önce kabul edilmiş ilgili kaynakları alır. Önceki modüller toplam 8 KiB’ı aşarsa model, bu modüllerin doğrulanmış arayüz tanımlarını ve kaynak özet değerlerini okur. Derleyici her durumda kaynakların tamamını kullanır. Inkling tasarımı ve bir sınır örneğini geliştiriciye verir.
2. Qwen4 yerel Git çalışma kopyasında taslağı yazar. Modelin yazabileceği çıktı, görevde adı verilen Rust dosyasıyla sınırlıdır.
3. Yeni bir Qwen4 inceleme oturumu çalıştırmadan önce kodu okur. Çalıştırıcı sabit Rust derleyicisiyle çıplak ARM64 hedefine derler. Önceden yazılmış kabul testi ve taslağın kendi testleri macOS korumalı ortamında çalışır. İlk ve son görev ayrıca ayrı bir QEMU imajında açılır. Sanal seri porttan gelen başarı satırı, konukta çalıştırılan örneklerin sonucudur.
4. İnceleyen gerçekleşen test sonuçlarını alır. Kabulde çalıştırıcı Türkçe ve İngilizce modül notunu üretir, iki kod haritasını günceller ve doğrulanan dosyaları Git’e kaydeder. Sonraki görev bu kayıttan başlar. Başarısız denemede gerçek hata sonraki taslağa aktarılır. Bir görev aynı çalıştırmada üç kez başarısız olursa bağımsız işler ilerler. Aynı komut bir sonraki çalıştırmada eksikleri yeniden dener. Kuyruk bitince veya kalan işlerin tamamı engellenince süreç sonlanır.

İzinler ve görev hataları bu planda yazılımla modellenir. Sanal ARM64 işlemcide bir modülün çalıştığını konuk testi gösterir. EL0 ve sayfa tablolarıyla gerçek süreç yalıtımı, ardından fiziksel kartta açılış ayrı kilometre taşlarıdır.

## Çıktıları nerede bulurum?

İlk çalıştırmadan sonra `.sezgios/gece/ana/RAPOR.md` dosyasını aç. En son kabul edilen çalışma kopyasına bağlantı buradadır. `durum.json` kaldığın aşamayı, `olaylar.jsonl` olay sırasını tutar. Her rolün isteği, görünen yanıtı, derleyici raporları ve seri port çıktısı `denemeler/` altındadır. Prova `.sezgios/gece/prova/` kullanır. Kabul geçmişi `git --git-dir=.sezgios/gece/ana/depo.git log kabul --oneline` ile okunur. Yeni kod projenin içindeki ayrı Git deposunda birikir. Böylece gündüz kullandığın çalışma kopyasıyla gece çıktısını ayrı ayrı inceleyebilirsin.

Görev dosyaları ve kayıtlar proje klasöründe kalır. Çalıştırıcı, kurulu derleyiciyi, model motorunu ve ağırlıkları bulundukları yerden okur. Yerel model sunucusuna yalnız seçili proje metni verilir. Modellere kabuk, serbest dosya gezgini veya dış servis aracı verilmez. Kurulum mevcut Apple Silicon Mac için hazırlandı.
