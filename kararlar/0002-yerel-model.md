# 0002 · Yerel model ilk taslağı yazar

[English](0002-yerel-model.en.md)

**Tarih** 5 Aralık 2026 · **Durum** Denemede

Her yeni geliştirmeyi küçük bir işe bölüyoruz. Yerel model ilgili girdiyi, çıktı biçimini ve işin sınırlarını alıyor. Codex doğruluk ölçütlerini belirliyor, üretilen kodu satır satır inceliyor ve ayrı hazırladığı örneklerle sınıyor. Model adı, istek, üretilen metin ve inceleme sonucu depoda kalıyor.

Bu iş bölümü sayesinde küçük bir modeli başkası da deneyebilir. Aynı araç kendi cevabını doğru kabul ederse hata gözden kaçabilir. Örneğin bir aday tüm işleri bitirse bile B kuyruğunun sırasını bozabilir. Kabul için her işin izini ve iki kuyruk da doluyken ayrılan payı kontrol ediyoruz.

Model çalıştırma geliştirme aşamasına aittir. Bu deneyin zamanlayıcısı cihaz üzerinde basit bir kuralla çalışır. Süreçle ilgili kararı, art arda gelen görevlerde ilk taslağın doğruluğu, gereken düzeltmeler ve inceleme yükü üzerinden yeniden değerlendireceğiz.
