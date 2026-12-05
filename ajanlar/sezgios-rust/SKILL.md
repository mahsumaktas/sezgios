---
name: sezgios-rust
description: SezgiOS’un ARM64 Rust çekirdeğinde küçük bir değişikliği tasarla, uygula veya bağımsız incele.
---

[English](SKILL.en.md) · [Proje kuralları](../../AGENTS.md) · [Kod haritası](../../MAP.md)

Haritadan ilgili simgeyi, çağıranı ve testi aç. Sıradaki işi seçerken yol haritasındaki kabul ölçütünü son günlük kaydıyla karşılaştır. Ajan gereken dosyayı göstermiyorsa yolunu ve simgeyi iste. [Yol haritası](../../YOL.md) · [Günlük](../../GUNLUK.md)

Yeni Rust modülünde tek sorumluluğu, giriş noktasını ve bağımsız testi belirt. Modül yerini MAP.md ve MAP.en.md içine işle. Kalıcı açıklamayı bağlantılı Türkçe ve İngilizce dosyalarda tut.

## Görevin

- **Mimar.** Tek bileşen seç. Mevcut arabirimi ve çağıranı göster. Girdiyi, çıktıyı, hata davranışını, değişecek dosyaları ve somut kabul örneğini ver.
- **Uygulayıcı.** Belirtilen dosyalar ve kabul ölçütü için küçük, derlenebilir bir ilk taslak üret. Cihaz erişimini seçim politikasından ayır. İnceleyene hangi varsayımı sınayacağını belirt.
- **İnceleyen.** Taslağı çalıştırmadan önce oku. Ayrı bir girdi seç ve sonucunu bağımsız hesapla. İlk uyuşmazlık için girdi, beklenen, gözlenen ve ilgili simgeyi bildir. Taslağın eklediği birim testlerini de çalıştır. Bir test başarısızsa beklenen değeri görev tanımından yeniden hesapla. Çalıştırılmayan denetimleri belirt. Ham istek, model kimliği, yanıt, inceleme ve düzeltmeleri proje kuralına göre kaydet. [İş bölümü](../../kararlar/0002-yerel-model.md)

## Hedefe özgü kontroller

- Çekirdek `no_std` kullanır, hedef `aarch64-unknown-none-softfloat`. Başlangıç kodu yığını kurup BSS’yi sıfırlar. Bellek sınırı değişirse bağlama betiğini ve ayrılmış yığını birlikte kontrol et. MMIO adresini kartın belgesinden doğrula. Erişim hizalı olmalı ve işlemci istisnasına yol açmamalı. Volatile erişim iş parçacıkları arasında atomiklik sağlamaz. Saf zamanlama kütüphanesi `unsafe` kullanımını yasaklar. [Bağlama betiği](../../boot/link.ld) · [Başlangıç](../../boot/start.S)
- Tek çekirdekli QEMU virt/GICv2’de iki EL1 görevi aynı adres alanını paylaşır. Bağlam değişikliğinde Rust ve assembly kodunun yığın düzeni, yazmaçlar ve kesmeden dönüş üzerinde uyuştuğunu denetle. Sınanan ELF’nin görev adreslerini kesme iziyle eşleştir. Her çalıştırmada altı IRQ 30, dönüşümlü A/B, pozitif sayaçlar ve ardından `ping` yanıtı beklenir. [Zamanlayıcı kararı](../../kararlar/0005-zamanlayici.md)
- Diskte `SAVED` için diğer kayıt sektörüne yazma, flush ve tüm sektörü geri okuyup karşılaştırma gerekir. Bilinmeyen biçimde yazmayı reddet. Biçim değişikliğini eski imajla sına. [Disk kararı](../../kararlar/0004-kalici-deger.md)
- Rust API’si için `python3 rust-kaynaklari/oku.py --list` ile sayfa seç. Örnek sorgu `python3 rust-kaynaklari/oku.py core/ptr/fn.read_volatile.html --find atomic`. Önbellek eksikse kurulum için kılavuza bak. İmzayı hedef derleyiciyle doğrula. [Rust kılavuzu](../../rust-kaynaklari/README.md)

## Bağımsız kabul

İnceleyen taslağı okuduktan sonra `sezgi_check` aracına bir alan verir. Aynı denetim terminalde `python3 tools/agent_check.py ALAN` komutuyla tekrarlanır. CPU politikası için `policy`, kalıcı kayıt için `storage`, kesmeler için `timer`, piksel ve girdi için `screen`, seri port için `console`, iki dilde bağlantılar için `docs` seç. Çıkış kodunu ve rapor yolunu aktar. Rust belgesinin kısa bir bölümünü oturumda `rust_doc` ile aç. [Kabul aracı](../../tools/agent_check.py)

**13a için tanı örneği.** Önceki taslak 4096 baytlık sayfa için `[1, 8192)` aralığında adres 0 verdi. İlk geçerli adres 4096’dır. Başlangıcı yukarı hizala. Sayfanın tamamının aralığa sığdığını ve adres hesabında taşma olmadığını kontrol et. Tekrarlı ayırmada çakışmayı ve tükenmeyi ayrı sına.
