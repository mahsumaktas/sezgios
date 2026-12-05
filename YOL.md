# SezgiOS geliştirme sırası

[English](YOL.en.md) · [Kod haritası](MAP.md) · [Deney günlüğü](GUNLUK.md)

İlk kullanıcı deneyi, MacBook'ta sanal ARM64 kartın konsolunu açıp iki iş kuyruğunu klavyeyle yönetmek. Her adımın ardından çıktıyı bağımsız bir beklentiyle karşılaştırıp kaydet. Sonuç uyuşmazsa hatalı koşuyu sakla, küçük bir düzeltmeyle tekrar et. Sayılabilir iş kuyrukları başlangıçta yalnız seçim politikasını görünür kılar.

| Sıra | Yapılacak en küçük iş | Ne görürsek geçer? |
|---|---|---|
| 1 | Eldeki Rust politikasını ana makinede çalıştır. | A, A, B döngüsü ve boş kuyruk davranışı testte geçer. |
| 2 | Giriş adresi olan tek bir Rust imajı üret. | ELF başlığı 64 bit ARM'ı ve çalıştırılabilir giriş adresini gösterir. |
| 3 | Sanal işlemciyi başlat ve seri porta tek satır yaz. | Hiç girdi göndermeden önce `SEZGI BOOT 1` ve komut istemi gelir. |
| 4 | Bir satır oku ve cevapla. | Kullanıcı `ping` yazıp Enter'a basınca `pong` gelir. |
| 5 | Hatalı veya çok uzun satırdan toparlan. | Hata açıklanır, sonraki `ping` başarılıdır. |
| 6 | Bir işi B kuyruğuna koy ve kullanılacak dilimi seç. | A'nın sırası boşken sabit kural B'yi bekletir, ödünç kuralı uygun dilimde B'yi seçer. |
| 7 | Sanal kartı kapat ve temiz aç. | Kuyruklar sıfırlanır. Sessiz test imajı, sağlıklı açılış testinden geçemez. |
| 8 | Sanal ekrana ilk renk alanını çiz. | Emülatörden alınan ekran görüntüsünde seçilen pikseller beklenen renktedir. |
| 9 | Ekrana metin ve kuyruk sayılarını çiz. | Bir iş eklenince ilgili sayı değişir. |
| 10 | İlk grafik girdi olayını bağla. | Test tıklaması bir işi tam bir kez ekler. |
| 11 | Kullanıcının ilk verisini sanal diske yaz ve geri oku. | Yeniden açıldığında kayıtlı değer ve bütünlük denetimi eşleşir. |
| 12 | İlk zamanlayıcı kesmesini ve iki gerçek yürütme bağlamını ekle. | Her iki görev ilerler, sayaçlar seri kayıttan doğrulanır. |
| 13a | Sınırları belirli bir alandan birer sayfa ayır. | Her sayfa hizalıdır, alan içinde kalır ve önceki sayfalarla çakışmaz. Alan tükenince ayırma başarısız olur. |
| 13b | Süreçleri yalıt ve birinde hata oluştur. | Hata sonrasında diğer görev çalışmayı sürdürür. |
| 14 | Bellek baskısı için iki basit politikayı karşılaştır. | Aynı işte gecikme, kayıp ve bellek gideri ölçülebilir. Model ancak bu ölçümden sonra bir aday olur. |
| 15 | Bir fiziksel geliştirme kartında ilk açılışı yinele. | Seri açılış, giriş ve yeniden açılış ayrı ayrı doğrulanır. |
| 16 | Telefonda geri dönüşü, açılışı, ekranı ve dokunmayı sırayla dene. | Her özellik cihazda ayrı kanıt üretir. |

İlk yedi adımın hedefi etkileşimli konsoldur. Sonraki adımlar deney sonuçlarına göre yeniden sıralanabilir. Doğrulanan son adımı ve donanımı günlükte bulabilirsin.

5 Aralık 2026 tarihinde 1–12 numaralı adımlar sanal kartta doğrulandı. Altı zamanlayıcı kesmesi, aynı adres alanını paylaşan iki EL1 görevini sırayla kesti. Sıradaki 13a adımında tek sayfa ayırma ve alan sınırları sınanacak. [Seri kayıt](kanit/arm64-ilk-001/seri-001/report.json) · [Grafik kayıt](kanit/arm64-ekran-001/gorsel-002/report.json) · [QEMU kabulü](kanit/arm64-disk-001/vm-01/report.json) · [Kesme izi](kanit/arm64-gorev-001/vm-02/cold.irq)

0.1-alpha planında bellek çalışmaları, notlar, adlı belgeler, kaynak monitörü ve sistem çağrısı deneyleri birlikte ilerler. Son kabulde tek imajın ekranı, diski ve kurtarma davranışı ölçülür. [İki aylık yerel çalışma](gece/README.md)

## Fiziksel cihaz adımları (15–16)

Sanal karttaki adımları yerel ajanlar insansız yürütür. Fiziksel kartta kartı takmak, güç vermek ve seri kabloyu bağlamak elle yapılır. Ajanların okuyacağı belgeler `python3 rust-kaynaklari/oku.py --list` çıktısında `donanim/` önekiyle durur. [Donanım belgeleri](rust-kaynaklari/README.md#donanım-belgeleri)

| Adım | Hazır olan | Elle yapılacak veya karar gereken |
|---|---|---|
| 15 · Raspberry Pi 5 | RP1 çevre birimleri, `config.txt` açılış ve bellek seçenekleri, EEPROM açılış akışı, UART sayfası. BCM2712 adresleri çekirdek cihaz ağacından okunur: 3 iğneli JST bağlayıcıdaki hata ayıklama UART'ı `uart10`, PL011 uyumlu. `soc` eşlemesiyle fiziksel adresi `0x10_7d001000`. | Kendi microSD kartıyla bir Raspberry Pi 5. Kart başındaki 3 iğneli hata ayıklama UART'ı için Raspberry Pi Debug Probe veya 3,3 V USB-seri dönüştürücü gerekir. |
| 16 · Xiaomi Redmi telefon | Genel ARM64 belgeleri. Telefona özgü belge yok. | Hedef model seçilmedi. Önyükleyici kilidi Xiaomi'nin hesap bağlamalı ve bekleme süreli sürecinden geçer ve kilit açma cihazı sıfırlar. Bu adım sahibinin kararıdır. |
