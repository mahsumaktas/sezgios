# 0007 · Mac üzerinde yerel Rust ajanını seçme

[English](0007-model-secimi.en.md)

## Bu Mac için seçim

Model adı verilmeyince mimar olarak Inkling, geliştirici ve inceleyen olarak Qwen4 açılır. İnceleme ayrı bir oturumda yapılır. Daha küçük bir model veya ikinci bir test yazarı gerektiğinde `bonsai` seçilebilir. Her modelle üç görev birer kez çalıştırıldı. Aynı görevi alan modellerin kaynak ve istek özetleri eşleşti. [Sonuçlar, süreler ve girdilerin özetleri](../kanit/yerel-modeller-002/sonuc.json)

| Yerel profil | İlk denemede otomatik kabul | İncelemede ne gördük? |
|---|---|---|
| Qwen4 UD-IQ3_S | 2/3 | Doğru Rust işlevi, iki dilde not ve iki kod haritası. Hatalı zamanlayıcı dilimini 37 saniyede buldu. Kendi yazdığı iki test yanlış değer bekliyordu. |
| Inkling Q4_K_M | 1/3 | Diskteki nesil farkını izledi, iki komutun da hata vereceğini ve hiç yazma olmayacağını iki dilde açıkladı. İncelemede doğru hatayı buldu, istenen çıktı biçimini kaçırdı. |
| Bonsai Q2_0 | 1/3 | Yazdığı işlev 246 ARM64 girdisini, beş birim testi de proje denetimini geçti. Türkçe not İngilizce kaldı ve yedi dakikada işi teslim edemedi. Kod incelemesi 89 saniyede doğruydu. |
| Qwen3.8 Q4_K_M | 0/3 | Hatalı değişikliği reddetti ama ilk bozuk dilimi 1 yerine 0 bildirdi. Geliştirme ve mimari görevleri süre sınırına ulaştı. |

İlk geliştirme taslaklarının her birinde teslimi etkileyen bir eksik vardı. Qwen4’ün bağımsız örnekleri geçmesi kendi iki testindeki hatayı gizledi. Bonsai’nin iki dosyaya karşılıklı dil bağlantısı koyması da Türkçe çeviriyi garanti etmedi. [Qwen4 testi](../kanit/yerel-modeller-002/qwen4-self-tests.json) · [Bonsai testi](../kanit/yerel-modeller-002/bonsai-self-tests.json)

## Donanım ve model dosyaları

Bu karşılaştırmanın hedefi Apple M5 ve 32 GiB birleşik bellektir. `qwen4`, Qwen/Qwen4-35B-A3B'nin Unsloth UD-IQ3_S dönüşümünü kullanır. İlk parça ağın ana ağırlıklarını, ikinci parça katmanların eriştiği n-gram tablosunu taşır. İki parça toplam 29.809.193.248 bayttır. Başlatıcı tabloyu CPU belleğine eşler. Bu tercihin bellekteki anlık maliyeti dosya boyutundan tek başına çıkarılamaz. `bonsai`, 7.673.194.848 baytlık Prism ML Q2_0 dosyasını kullanır. İki profil de bu deneyde yalnız metin işler. [Qwen4 dosyaları](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c/UD-IQ3_S) · [Bonsai dosyaları](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf) · [Sürüm ve SHA-256 listesi](../kanit/yerel-modeller-002/dosyalar.json)

Yeni profiller `~/.local/share/sezgios/runtime/llama-b13002/llama-server` ile açılır. Başka bir Mac'te aynı ortamı kurmak için kaynak listesindeki macOS ARM64 arşivinin özetini doğrula ve arşivdeki çalıştırılabilir dosyalarla kütüphaneleri aynı dizine çıkar. İki Qwen4 parçasını birlikte `~/Models/sezgios/Qwen4-35B-A3B-GGUF/UD-IQ3_S/` altına, Bonsai dosyasını `~/Models/sezgios/Ternary-Bonsai-2.5-27B-GGUF/` altına yerleştir. Depo kökünde `python3 tools/yerel_ajan.py --doctor` kurulum yollarını ve yerel servisi denetler. [Motor sürümü](https://github.com/ggml-org/llama.cpp/releases/tag/b13002) · [Başlatıcı](../tools/yerel_ajan.py)

## Karşılaştırmayı tekrarlama

Her model için aynı çalışma kopyası, araçlar ve istekler kullanılır. Bir görevin zaman aşımına uğraması başarısız deneme olarak kayda girer. Geliştirici taşan bir sayaç için yeni Rust modülü, iki dilde not ve kod haritası girdileri yazar. İnceleyen kasıtlı olarak bozulmuş zamanlayıcıyı gerçek testle inceler. Mimar iki geçerli kayıt arasındaki nesil farkının disk komutlarına etkisini açıklar. Her oturumun kendi kaynak kopyası, araç çağrıları, görünür yanıtı ve test çıktısı `.sezgios/bench/` altındadır. [Kesin görevler ve kabul koşulları](../kanit/yerel-modeller-002/karsilastirma-plani.json) · [Karşılaştırma aracı](../tools/agent_bench.py)

```sh
python3 tools/agent_bench.py --model qwen4 --task implement --suite benim-deneyim --timeout 420
```

Diğer görevler `review` ve `architect`. Aynı karşılaştırma içinde aynı deney adını kullan. Kaynaklar değiştikten sonra yeni bir ad seç. Projenin gerçek dosyaları düzenlenmeden önce önerilen değişikliği ve bağımsız test sonucunu incele.

Özgün 76 girdinin her birinin SHA-256 değeri, kaynak commit’i ve o sırada uygulanmış yama kaydedildi. Yamanın temel commit’e uygulanması ve kurulu Rust belgelerinden alınan iki dosyanın eklenmesiyle 76 dosya da aynı özetleri verdi. [Dondurulmuş kaynak girdileri](../kanit/yerel-modeller-002/fixture.json)

Geliştirici oturumundan sonra bağımsız inceleyen taslağı okur ve aynı deneme kopyasında `python3 tools/agent_check.py policy` çalıştırır. Bu komut adayın eklediği birim testlerini de yürütür. Haricî ARM64 sınaması, sayaç sonucunu 54 sınır girdisinde ve sabit tohumlu 192 örnekte 64 bitlik bağımsız hesapla karşılaştırır. Kabul için hem modül davranışı hem proje testleri geçmelidir. [ARM64 sınaması](../kanit/yerel-modeller-002/sayac_kabul.rs) · [Doğru ve hatalı referans kontrolü](../kanit/yerel-modeller-002/probe-kontrol.json)

İlk Qwen4 mimar oturumu iki kaynak dosyasını okuduktan sonra kendi Pi oturum kaydını açtı. Sunucu 8.192 tokenlık alana 11.981 tokenlık istek geldiğini bildirip son yanıtı veremedi. Başlatıcıdaki dosya araçları artık özel oturum dizinine doğrudan erişim isteğini geri çeviriyor. Önceki işi sürdürmek için `--devam` kullanılabiliyor. [Sunucu hatası](../kanit/yerel-modeller-002/qwen4-context.json) · [Pi araçları](../tools/pi_sezgi.ts) · [Dört profille oturum testi](../tests/test_yerel_ajan.py)

Düzeltme turunda Qwen4’e iki başarısız testin adını ve zamanlayıcı kuralını verdik. 30 saniyede iki beklentiyi düzeltti. İşlev ve denetlenen girdiler aynı kaldı. Yanıtında Cargo paketinin adını yanlış verdi. Projenin `policy` denetiminde iki test, mevcut Rust testleri ve Rust/Python karşılaştırması geçti. Dış ARM64 sınamasında 246 örnek tekrar geçti. [Düzeltme isteği, yanıt ve doğrulama](../kanit/yerel-modeller-002/qwen4-duzeltme.json)

Dosya erişimindeki değişiklikle aynı mimari soruyu Qwen4’e tekrar verdik. İlk koşuya göre değişen tek kaynak Pi uzantısıydı. Model iki Rust dosyasını da okudu, fakat 420 saniyede son yanıt üretmedi. Mimari rolü için Inkling seçimini koruduk. [Puanlamaya katılmayan tekrar](../kanit/yerel-modeller-002/qwen4-mimar-tekrar.json)
