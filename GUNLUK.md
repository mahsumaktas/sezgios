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
