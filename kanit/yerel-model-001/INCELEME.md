# Yerel model denemesi 001

[English](INCELEME.en.md)

**Görev.** Sabit işlemci payı ile boş kalan dilimi öteki kuyruğa veren kuralı aynı başlangıç durumunda karşılaştır. Deneyi yerel Inkling yazdı. Codex önce kabul örneklerini belirledi, ardından kodu ve çalıştırma sonuçlarını inceledi.

**Üretim.** İlk isteğin 360 saniyelik bekleme süresi doldu. İkinci istek 3.200 çıktı tokenı sınırına ulaştı ve yalnızca bir kod parçası döndürdü. Yerel sunucunun metin tamamlama arayüzüyle aynı görevden ilk tam taslak alındı. Her isteğin metni ve dönen görünür yanıtlar bu klasördedir. [Model kimliği](model.json) · [İkinci istek sonucu](uretim.json) · [İlk tam taslak](yanit-3.txt)

**İlk inceleme.** Taslak dosya yolu yerine JSON metni bekliyordu. İlk görev tarifinde dosya yolunu daha açık yazmak gerekirdi. Normal proje komutuyla çıkış kodu 2 oldu. Geçici bir dizinde JSON'u doğrudan verdiğimizde sabit ve ödünç kuralları sırasıyla 9 ve 8 dilim döndürdü. İki toplam da beklenen değerdi ama sabit sıradaki ikinci iş A2 yerine B1 idi. Taslak A,A,B çevrimi yerine A,B kullanıyor, ilk dilimi 0 gösteriyor ve adımları ancak deney bitince yazıyordu. [Başarısız koşu](../../kosular/20261204T235154Z-31b6a79313d7/stderr.log)

**Düzeltme.** Dosya yolu, değişmeyen A,A,B çevrimi, birden başlayan dilimler ve her kararın anında yazılması için yerel modele somut geri bildirim verildi. [Düzeltme isteği](duzeltme-istegi.json)

**Son inceleme.** Inkling bu dört sorunu giderdi. Üç davranış testi geçti. Sekizinci dilimin gerekçesi hâlâ iki kuyruğu da boş gösteriyordu. Bu özel durum için eklenen test hatayı yakaladı. Codex gerekçeyi düzeltti, iki politikanın ve beklenti kontrolünün aynı girdi kopyasını kullanması için JSON'u bir kez okuttu, karar metinlerini Türkçeleştirdi. Her politikada bağımsız kuyruklar kuruluyor. Son sürümde on test Python 3.9.6 ve 3.15.2 ile geçti. [Modelin düzeltmesi](duzeltme-yaniti.txt) · [Kabul edilen dosya](../../deneyler/cpu_odunc.py) · [Bağımsız testler](../../tests/test_cpu_odunc.py)
