# Proje günlüğü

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
