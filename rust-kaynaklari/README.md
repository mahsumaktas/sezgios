# SezgiOS için Rust

[English](README.en.md) · [Kod haritası](../MAP.md)

Zamanlama kararıyla çalışırken önce `sezgi-scheduler` içindeki `decide` işlevini ve davranış testini aç. Kütüphane `#![no_std]` ve `#![forbid(unsafe_code)]` kullanır. [Karar kodu](../crates/scheduler/src/lib.rs) · [Davranış testi](../crates/scheduler/tests/policy.rs)

## Bir sorunun cevabını bul

Depo kökünde çalıştır. İlk komut temiz kopyada paketleri indirir, SHA-256 özetlerini doğrular ve açar. Sonraki çalıştırmalarda kurulu dosyaların içeriğini doğrular. Okuyucu seçtiğin sayfadan en fazla 1.600 karakter getirir. [Kurulum](hazirla.py) · [Okuyucu](oku.py)

```sh
python3 rust-kaynaklari/hazirla.py
python3 rust-kaynaklari/oku.py --list
python3 rust-kaynaklari/oku.py arm64 --find 'linker script'
python3 rust-kaynaklari/oku.py core/ptr/fn.read_volatile.html --find atomic
```

| Soru | Okuyucuya verilecek sayfa veya çalıştırılacak komut |
|---|---|
| Sahiplik, ödünç alma ve yaşam süreleri nasıl işler? | `book/ch04-02-references-and-borrowing.html`, `book/ch10-03-lifetime-syntax.html` |
| Kesin dil kuralı veya çalışan bir örnek nerede? | `reference/index.html`, `rust-by-example/index.html` |
| Çekirdek ne kullanabilir? Ne zaman ayırıcı gerekir? | `core/index.html`, `alloc/index.html`, `embedded-book/intro/no-std.html` |
| Assembly, atomik sıralama ve tanımsız davranış nerede belgeleniyor? | `reference/inline-assembly.html`, `core/sync/atomic/enum.Ordering.html`, `reference/behavior-considered-undefined.html` |
| Bir bağımlılık özelliğini kim açtı? Hata kodu ne anlama geliyor? | `cargo tree --offline --locked -e features`, `rustc --explain E0499` |
| Projenin kendi API belgesini nasıl üretirim? | `cargo doc --offline --locked --no-deps -p sezgi-scheduler` → `target/doc/sezgi_scheduler/index.html` |

Tam kitapları tarayıcıda okumak için `rust-kaynaklari/.cache/1.100.0/rust-docs/share/doc/rust/html/index.html` dosyasını aç. Paket Rustonomicon, Clippy, Cargo, rustc, rustdoc, Edition Guide ve standart kütüphane kaynak görünümlerini de içerir.

## Sistem kodunda işe yarayan ayrıntılar

- Bir işlev mevcut tamponu yalnız okuyacaksa `&[T]` kullanabilirsin. Bu görünümü oluşturmak yeni tampon ayırmaz. Büyüyen bir `alloc::vec::Vec` kullanacaksan hedefin ayırıcıyı nasıl sağladığını kontrol et.
- `read_volatile` bir aygıt yazmacını okumada işe yarar. İşlemciler arasında paylaşılan durumu eşzamanlamak için gereken atomik bellek sıralamasını ayrıca seçmek gerekir.
- ARM64 hedefinde kartın bellek haritasına uygun bağlama betiğini geliştirici sağlar. Mac üzerinde birim testi zamanlama kararını sınar. Kartın açıldığını seri port işaretiyle doğrulayabiliriz. [ARM64 hedefi](https://doc.rust-lang.org/rustc/platform-support/aarch64-unknown-none.html)
- Hız iddiasını sınarken karar verme ve dosyaya günlük yazma sürelerini ayrı ölç. SezgiOS'ta ikisini birlikte ölçmek Rust ile Python arasındaki farkı büyük ölçüde küçülttü. [Yerel ölçüm](../GUNLUK.md)

Yerel Inkling bu sürümde çağrıyı yanlış yazdı. Doğru biçim `DropGuard::dismiss(guard)`. Örnekte hata dönüşü eski baytı geri yükler, başarı yeni değeri korur. İki davranış testle doğrulandı. [Derlenen Rust örneği](ornekler/drop_guard.rs) · [İlk model yanıtları](../kanit/rust-kaynaklari-001/kod.json)

FLS, Async Book, 2026 hedefleri ve Clippy kural dizini için [5 Aralık ek paketini](paket-2026-12-05.md) aç. Not, iki teknik düzeltmeyi ve kaynakların hangi sürümden geldiğini gösterir.

## Donanım belgeleri

ARM64 çekirdeği yazarken gereken donanım belgeleri aynı okuyucuyla aranır: Arm bellek yönetimi (`mmu`), istisna modeli (`exceptions`), Generic Timer (`timer`), GICv2 (`gicv2`), PL011 (`pl011`), Arm Architecture Reference Manual (`arm-arm`), virtio 1.2 (`virtio`), Devicetree belirtimi (`devicetree`), QEMU `virt` sayfası (`qemu-virt`), Raspberry Pi 5 için RP1 (`rp1`), sabit commit'e bağlı `rpi-*` sayfaları ve BCM2712 adreslerini veren çekirdek cihaz ağaçları (`bcm2712-dtsi`, `rpi5-dts`). Broadcom BCM2712 için tam veri sayfası yayımlamıyor. `donanim/qemu-virt-dts`, kurulu QEMU'nun `tools/boot.py` makine seçenekleriyle ürettiği cihaz ağacıdır ve bu QEMU için yetkili bellek haritasıdır. Her belgenin URL'si, sürümü, SHA-256 değeri ve lisans notu [donanim.py](donanim.py) içindedir. Arm belgeleri dağıtılamaz, bu yüzden `.cache` altında kalır ve git'e girmez.

```sh
python3 rust-kaynaklari/donanim.py
python3 rust-kaynaklari/oku.py --find GICD_CTLR -- donanim/gicv2
python3 rust-kaynaklari/oku.py --find pl011 -- donanim/qemu-virt-dts
```

Kurulum `pdftotext` ve `dtc` ister, ağ gerektirir (Arm PDF'leri `documentation-service.arm.com` adresinden gelir) ve ikinci çalıştırmada yalnız doğrular. İndirilemeyen belge `.cache/donanim/durum.json` dosyasına nedeniyle yazılır. `--find` içindekiler tablosu satırlarını atlayıp ilk gerçek eşleşmeyi gösterir. [Kanıt](../kanit/donanim-belgeleri-001/inceleme.json)

## Kütüphane kaynakları

Üç sürümün kaynak kodu ve lisansları `rust-kaynaklari/.cache/crates/` altında hazır. Mevcut zamanlayıcının harici bağımlılık sayısı sıfır. Sabit kapasiteli bir vektörün dolduğunda ne yaptığını görmek için `rg -n 'fn push' rust-kaynaklari/.cache/crates/heapless-0.9.4/src/vec/mod.rs` çalıştır.

| Kütüphane | Ne için incelenir? |
|---|---|
| [heapless 0.9.4](https://docs.rs/heapless/0.9.4/heapless/) | Kayıt veya iş kuyruğunun kapasitesini önceden sınırlamak. |
| [aarch64-cpu 11.2.0](https://docs.rs/aarch64-cpu/11.2.0/aarch64_cpu/) | ARM64 sistem yazmaçlarını ve işlemci komutlarını incelemek. |
| [embedded-hal 1.0.0](https://docs.rs/embedded-hal/1.0.0/embedded_hal/) | GPIO, I²C ve SPI sürücülerinin paylaşabileceği arayüzleri incelemek. |

## Sürüm kaydı · 5 Aralık 2026

Kurulu Homebrew derleyicisi ve çevrimdışı belge paketi **1.100.0**. Bu sürüm özel ayırıcılarla `Vec` ve `Box` kullanımını, tip konumlarında `!` ve `core::mem::DropGuard` desteğini getiriyor. O tarihteki güncel kararlı sürüm **1.100.1**. Bazı geçerli `Iterator` uygulamalarının derleyici tarafından tanınmaması sorununu düzeltiyor. [1.100.0 duyurusu](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) · [1.100.1 düzeltmesi](https://blog.rust-lang.org/2026/11/27/Rust-1.100.1/)

Derleyici değiştiğinde `rustc -Vv` çıktısını al. Eşleşen resmî dağıtım manifestinde belge paketini ve SHA-256 değerini, kütüphaneler için crates.io sürüm kaydını doğrula. Kurulum betiğindeki sürüm ve özetleri, okuyucu testindeki belge yolunu ve bu notu birlikte güncelle. Çevrimdışı sorguları, Rust testlerini ve Python karşılaştırmasını tekrar çalıştırıp sonucu günlüğe ekle. [Dağıtım manifesti](https://static.rust-lang.org/dist/channel-rust-1.100.0.toml) · [Rust sürüm notları](https://doc.rust-lang.org/releases.html)
