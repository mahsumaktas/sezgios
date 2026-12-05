# SezgiOS kod haritası

[English](MAP.en.md)

| Aradığım konu | İlk açılacak yer | Kontrol |
|---|---|---|
| Açılabilir 0.1-alpha, notlar, belgeler ve monitör | [Sürüm planı](gece/README.md) · [Sanal kart komutları](gece/urun/console.rs) · [Adlı belgeler](gece/urun/files.rs) | [Ürün kabulü](tools/gece_urun.py) · [Yeniden açılış ve hasar sınaması](tools/gece_dosya_test.py) · [Sürüm testleri](tests/test_gece_urun.py) |
| Otonom yerel çalışma | [İki aylık plan](gece/README.md) · [Çalıştırıcı](tools/gece.py) · [Rol devri](tools/gece_model.py) | [Bağımsız kabul](tools/gece_kabul.py) · [Sanal kart deneyi](tools/gece_guest.py) · [Kesinti ve yeniden deneme](tests/test_gece_runner.py) |
| Yerel kodlama ajanları | [Başlatıcı ve roller](tools/yerel_ajan.py) · [Model servisi](tools/local_backend.py) · [Pi araçları](tools/pi_sezgi.ts) | [Kabul aracı](tools/agent_check.py) · [Kabul aracı testleri](tests/test_agent_check.py) · [Servis testleri](tests/test_local_backend.py) · [Başlatıcı ve rol testleri](tests/test_yerel_ajan.py) |
| Yerel model karşılaştırması | [Mac için model profilleri](kararlar/0007-model-secimi.md) · [Üç görev ve ölçütler](kanit/yerel-modeller-002/karsilastirma-plani.json) | [Çalıştırıcı](tools/agent_bench.py) · [Bağımsız kabul örnekleri](tests/test_agent_bench.py) |
| Model penceresi, gece istemi kuralları, takılma nedenleri | [Pencere ölçümü](deneyler/baglam_penceresi.py) · `WINDOWS` · `DRAFT_RULES` · [Karar](kararlar/0008-gece-istemi-ve-pencere.md) | [Ölçüm koşusu](kosular/20261205T174823Z-5502891b97f9/ciktilar/olcumler.jsonl) · [İstem testleri](tests/test_gece_model.py) · [Takılma kanıtı](kanit/gece-002/takilma.json) |
| ARM64 açılışı, klavye, konsol | [Giriş](boot/start.S) · [Rust ana döngüsü](boot/main.rs) · [Satır ve komutlar](boot/console.rs) · [PL011](boot/uart.rs) | [Derleme](tools/build-boot.sh) · [Sanal kart testi](tools/boot.py) · [Beklenen ve gözlenen](kanit/arm64-ilk-001/seri-001/report.json) |
| Ekrandaki sayaç, fare, çift tıklayarak açılış | [Ekran](boot/display.rs) · [Piksel yazısı](boot/font.rs) · [Tablet girdisi](boot/pointer.rs) · [Mac başlatıcısı](SezgiOS.command) | [Ekran ve tıklama testi](tools/test_screen.py) · [Mac pencere deneyi](kanit/arm64-ekran-001/mac-pencere.json) |
| Sanal diske erişim | [Virtio blok sürücüsü](boot/block.rs) · `Block::probe` | [QEMU disk testi](tools/test_disk.py) |
| Kalıcı kayıt biçimi ve komutlar | [Kayıt seçimi ve yazma](boot/store.rs) · `load`, `save` · [Konsol giriş ve yanıtları](boot/disk_commands.rs) | [Sektör hata testleri](tests/storage_cases.rs) · [Tasarım kararı](kararlar/0004-kalici-deger.md) |
| Zamanlayıcı kesmesi ve görev geçişi | [Rust görevleri ve seçim kuralı](boot/timer.rs) · `timer_next` · [EL1 kesme vektörü ve bağlam kayıtları](boot/timer_vectors.S) | [Kabul testi](tools/test_tasks.py) · [Tasarım kararı](kararlar/0005-zamanlayici.md) |
| Rust ve ARM64 donanım belgeleri, sürüm farkları, çevrimdışı arama | [Rust kılavuzu](rust-kaynaklari/README.md) | [Belge okuyucu](rust-kaynaklari/oku.py) · [Kurulum](rust-kaynaklari/hazirla.py) · [Donanım belgeleri](rust-kaynaklari/donanim.py) · [Okuyucu testi](tests/test_rust_lookup.py) |
| Rust sistem bileşeni, CPU dilimi seçimi | [Rust zamanlama politikası](crates/scheduler/src/lib.rs) · `decide` | [Rust testleri](crates/scheduler/tests/policy.rs) · [Python ile karşılaştırma](tests/test_rust_policy.py) |
| Rust ve Python performansı, karar ve kayıt maliyeti | [Ölçüm kodu](kanit/rust-python-zaman-001/bench.py) | [Ölçüm sonuçları](GUNLUK.md) |
| CPU, zamanlama, kuyruk, boş dilimi ödünç verme | [cpu_odunc.py](deneyler/cpu_odunc.py) · `choose_queue` kararı verir, `simulate` uygular | [CPU testleri](tests/test_cpu_odunc.py) |
| Sabit A,A,B referansı | [sabit_cpu.py](deneyler/sabit_cpu.py) | [Örnek girdi](girdiler/ornek.json) · [Dengeli girdi](girdiler/dengeli.json) |
| Deney çalıştırma, günlük, tekrar ve dosya bütünlüğü | [kayit.py](kayit.py) · `ana` komutu seçer, `calistir` kaydeder, `dogrula` doğrular | [Kayıt testleri](tests/test_kayit.py) |
| Bir ölçümün sonucu ve ham kanıtı | [Proje günlüğü](GUNLUK.md) | İlgili satırdaki koşu kimliğini aç |
| Mimari ve geliştirme kararları | [Kayıt biçimi](kararlar/0001-kayit-temeli.md) · [Yerel modelin görevi](kararlar/0002-yerel-model.md) · [Modül ve dil sınırları](kararlar/0003-moduller-ve-diller.md) | [Katkı kuralları](AGENTS.md) |
| Belge çiftleri ve gezinme | [Okuma kılavuzu](README.tr.md) | [Belge testleri](tests/test_docs.py) |

Sistem politikasını geliştirme bilgisayarında izlemek için [Rust örneğini](crates/scheduler/examples/check_trace.rs) kullan. Python deneyi aynı iş yükünde referans davranışı sağlar.

## Arama

Depo kökünde `rg` varsayılan olarak arşiv kopyalarını ve ham model çıktılarını atlar. İnceleme notları aranabilir. Önce yolları veya sembolleri bul, ardından ilgili işlevi oku.

```sh
rg --files -t py
rg -n 'pub fn decide' crates/
rg -n '^def (choose_queue|simulate)\(' deneyler/
rg -l 'boş dilim' -g '*.md' -g '!*.en.md'
rg -n --no-ignore 'B3' kosular/20261204T235448Z-975e0dbe3a3e/ciktilar/kararlar.jsonl
```
