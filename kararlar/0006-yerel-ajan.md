# 0006 · Yerel ajan oturumları ve bağımsız inceleme

[English](0006-yerel-ajan.en.md)

**Tarih** 5 Aralık 2026 · **Durum** Denemede

Pi geliştirme bilgisayarında çalışır. Her oturum seçilen dilde proje kurallarını ve rol metnini alır. Tüm roller dosya okuyup arayabilir ve `rust_doc` ile kurulu Rust belgelerine başvurabilir. Yalnız `gelistirici` rolünde `edit` ve `write`, yalnız `inceleyen` rolünde önceden tanımlanmış denetimleri çalıştıran `sezgi_check` bulunur. Rol, Pi’nin sunduğu araçları sınırlar. Bilgisayardaki dosya izinleri geçerlidir ve inceleme sırasında depodaki kod çalışabilir. Ajan proje bilgisini belgelerden, kaynak koddan ve aradığı bölümlerden edinir. Bu girdileri güncellemek ağırlıkları eğitmeyi gerektirmez. [Rol metni](../ajanlar/sezgios-rust/SKILL.md) · [Araçlar](../tools/pi_sezgi.ts)

## Model servisi

Inkling, `127.0.0.1:8088` adresinde çalışan `inkling-unbound` servisini kullanır. Qwen için başlatıcı Inkling’in uyumasını veya durmasını bekler, geçici bir yerel portta çevrimdışı `llama-server` başlatır ve oturum bitince kapatır. Varsayılan GGUF yolu `~/Models/obliterated/Qwen3.8-27B-OBLITERATED-Q4_K_M.gguf`. Ağırlıklar için `SEZGI_QWEN_GGUF`, çalıştırılabilir dosya için `SEZGI_LLAMA_SERVER` ile farklı yol verebilirsin. [Model servisi](../tools/local_backend.py)

Varsayılan GGUF için bağlantıdaki Qwen araç çağrısı şablonunu `~/.local/share/ozgur/qwen-tools.jinja` yoluna kaydet veya yolunu `SEZGI_QWEN_TEMPLATE` ile ver. Dosyayı `shasum -a 256` ile kontrol et. Doğrulanan SHA-256 değeri `c3cf9e34abf4f9e36c2d72165aa9c132d3e2a725b6c2586aaa3a8af9d7a81041`. Başka GGUF yollarında ayrıca şablon belirtmezsen dosyanın içindeki şablon kullanılır. [Doğrulanan sürümdeki Qwen şablonu](https://huggingface.co/Qwen/Qwen3.8-27B/blob/1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0/chat_template.jinja)

Pi 1.8.0, 8.192 tokenlık yerel pencerede 4.096 tokenı yedekte tuttuğu için uzun dosyalar yanıtı tek tokene indirebildi. Ajan artık varsayılan olarak 32 satır okur ve aramada 8 eşleşme getirir. Daha fazlasını açıkça isteyebilir. Yanıt bütçesi 256 tokenın altına düştüğünde eklenti aynı yerel sunucuda şablonu uygular ve araç tanımları dahil gerçek uzunluğu sayar. Yanıta ayrılan yer modelin üst sınırını korur ve 64 token pay bırakır. [llama.cpp sunucu arayüzü](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#post-apply-template-apply-chat-template-to-a-conversation) · [Gerçek Pi isteklerini sınayan test](../tests/test_yerel_ajan.py)

## Kabul ve kayıt

Ayrı bir inceleyenden taslağı okumasını, bağımsız bir test girdisi seçmesini ve gözlediği sonucu göstermesini iste. Denetim alanları `policy`, `storage`, `timer`, `screen`, `console` ve `docs`. Pi isteği, model kimliğini, görünür yanıtları, araç çağrılarını ve sonuçlarını `.sezgios/sessions/<model>/<rol>/` altında saklar. Her denetim komutlarını, çalışma dizinlerini, çıkış kodlarını ve durumu `.sezgios/checks/<koşu>/report.json` dosyasına, standart çıktı ve hata akışlarını yanındaki dosyalara yazar. İki klasör de yereldir ve Git dışında kalır. İlgili kanıtları ve düzeltmeleri günlüğe geçir. Model veya araç değişirse rolün görevini tekrarla, araç çağrılarını ve bağımsız raporu kontrol et. [Çalıştırma](../README.tr.md) · [Kabul aracı](../tools/agent_check.py) · [Günlük](../GUNLUK.md)
