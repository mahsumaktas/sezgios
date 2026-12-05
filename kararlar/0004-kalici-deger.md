# 0004 · Sanal diskte tek değer

[English](0004-kalici-deger.en.md)

**Tarih** 5 Aralık 2026 · **Durum** Kabul edildi

Bir `u32` için iki adet 512 baytlık kayıt sektörü kullanıyoruz. Böylece yeni kaydı yazarken önceki geçerli değer korunur. Sektör 0 biçimi tanımlar. Artan nesil numarasına göre sektör 1 ve 2 dönüşümlü yazılır. Her kayıtta biçim imzası, nesil, değer ve CRC-32 vardır. Konuk yazma, flush ve tüm sektörü geri okuyup karşılaştırma tamamlanınca `SAVED` yanıtını verir.

Yeni kaydın sağlama toplamı bozulursa önceki geçerli kayıt okunur. İlk yazma yarım kalır ve sağlama toplamı bozuk bir kayıt bırakırsa geri dönülecek değer yoktur. Bu durumda `load` ve `save` işlemleri `ERR corrupt` döndürür. QEMU kabulü, onaylanmış yazmadan sonra emülatör sürecinin öldürülmesini ve disk görüntüsünde kasıtlı bozulmayı kapsar. Fiziksel güç kesintisi ayrı bir deney gerektirir. [QEMU kabulü](../kanit/arm64-disk-001/vm-01/report.json)

Biçim değiştiğinde yeni bir sürüm tanımlanmalı ve eski görüntüyle geçiş sınanmalı. Mevcut okuyucu tanınmayan disk başlığını veya sağlama toplamı geçerli yabancı kayıt imzasını görünce `ERR format` döndürür ve yazmayı reddeder.
