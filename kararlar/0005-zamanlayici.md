# 0005 · Zamanlayıcıyla görev geçişi

[English](0005-zamanlayici.en.md)

**Tarih** 5 Aralık 2026 · **Durum** Kabul edildi

Tek çekirdekli QEMU Cortex-A53 üzerinde (virt-10.0, GICv2) `tasks` komutu EL1 fiziksel zamanlayıcısını kesme başına nominal 5 ms için kurar. Süreyi sınırlayarak görevlerin kesildiğini ve konsolun yeniden komut aldığını sınayabiliriz. İki Rust görevi EL1’de aynı adres alanında çalışır. Her birinin kendi 2 KiB yığını vardır. [Sanal kartın aygıt ağacı](../kanit/arm64-gorev-001/kart.json)

Kesme vektörü kesilen görevin yazmaçlarını ve dönüş durumunu o görevin yığınına kaydeder, IRQ 30’u onaylar, zamanlayıcıyı yeniden kurar ve Rust seçim kuralını çağırır. Kural iki görevi sırayla seçer ve altıncı kesmede denetimi konsola verir. Kabul testi iki döngü sayacının da ilerlediğini denetler ve QEMU’nun bildirdiği kesilen komut adreslerini ELF içindeki görev simgelerinin adres aralıklarıyla karşılaştırır. Sayaç değerleri zamanlamaya bağlıdır. [QEMU kabulü](../kanit/arm64-gorev-001/vm-02/report.json)

Geçiş kuralını değiştirmek için `timer_next` ve kabul testindeki beklenen sırayı birlikte güncelle. Yığın düzeni veya hedef ABI değişirse assembly bağlam kaydını da gözden geçir. [Kural ve görevler](../boot/timer.rs) · [Bağlam geçişi](../boot/timer_vectors.S) · [Test](../tools/test_tasks.py)
