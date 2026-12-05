# 0001 · Önce bir deneyi baştan sona görünür kıl

[English](0001-kayit-temeli.en.md)

**Tarih** 5 Aralık 2026 · **Durum** Kabul edildi

**Soru.** İleride başka bir geliştirici veya ajan, bir iddiayı bizim açıklamamıza ihtiyaç duymadan nasıl kontrol edebilir?

**Karar.** Her koşu ayrı bir kimlik alır. Deneyin gerekçesi, sürümü, kaynak ve girdi kopyaları işlem başlamadan saklanır. Normal çıktı ile hata çıktısı ayrı dosyalara akar. Deney, karar verdiği anda gerekçesini yazar. Kapanışta dosyaların SHA-256 dökümü alınır. Önceki koşuyu tekrarlamak yeni bir kimlik üretir ve eski kimliğe bağlanır.

**Neden.** Sadece bir sonuç tablosu tutarsak hatalı bir beklentiyi hatalı bir uygulamadan ayıramayız. Sadece Git sürümünü bilirsek kaydedilmemiş kodla yapılan bir deneyi geri getiremeyebiliriz. İlk örnekte ham girdiyi ve dokuz kararın tamamını bir kişi elle kontrol edebilir.

**Bedel.** Kaynak ve girdi kopyaları disk alanı kullanır. Bir deneyi ayrıntılı kaydetmek de süreyi etkileyebilir. Donanım performansı ölçmeye geçtiğimizde aynı iş yükünü kayıt açık ve kapalı çalıştırarak bu maliyeti ayrıca ölçeceğiz.

**Kabul deneyi.** Başarılı ve kasıtlı hatalı koşuların ikisinin de kaydı doğrulanır. Aynı girdiyi tekrar çalıştırdığımızda karar ve sonuç dosyaları bayt düzeyinde eşleşir. Dosya ekleme, değiştirme veya silme doğrulamada görünür. Son özet eksikse koşu bitmiş sayılmaz.

**Değiştirme yolu.** Kayıt biçimi sürüm 1’dir. Bir alanın anlamı değişirse yeni numaralı karar ve yeni şema sürümü eklenir. Var olan örnek kayıtlar eski sürümün okuma testi olarak saklanır.
