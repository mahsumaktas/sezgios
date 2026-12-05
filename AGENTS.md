# Projede çalışma

[English instructions](AGENTS.en.md) · [Kod haritası](MAP.md) · [Rust kılavuzu](rust-kaynaklari/README.md) · [Yerel ajan rolleri](ajanlar/sezgios-rust/SKILL.md)

1. Kendi dilinde kod haritasından başla. İlgili simgeyi ve testini aç. Kurulum için README, geçmiş ölçüm için GUNLUK, belirli bir kanıt için ilgili ham dosya yeterlidir.
2. Deneyden önce soruyu ve beklenen sonucu yaz. Deneyi `python3 kayit.py calistir` ile, gerekçeyi `--neden` ile vererek çalıştır.
3. Tek dosyalı deney standart kütüphaneyi kullanır ve ilk argüman olarak bir JSON girdi alır. Çıktılarını çalışma dizinindeki `ciktilar/` altına yazar. Her kararın sırasını, dayanağını ve sonucunu kaydet. Parola, erişim anahtarı, kişisel içerik veya ortam değişkenleri dökümünü kayda alma.
4. Arşivlenmiş koşuyu olduğu gibi koru. Düzeltmeden sonra yeni koşu üret ve eski koşuyla ilişkilendir. Başarısızlıkları da proje günlüğüne ekle.
5. Tasarım kararını `kararlar/` altında tarih, gerekçe, kabul deneyi ve değiştirme yoluyla yaz. Günlükte kısa sonuç ve kanıta bağlantı kalsın.
6. Kayıt aracını değiştirirken testleri çalıştır ve mevcut örnekleri doğrula. Sentetik sonuçları ve fiziksel cihaz ölçümlerini açıkça belirt.
7. Yeni modülü, girdisi ve kabul ölçütü belirlenmiş küçük bir görev olarak yerel modele ver. Ham istek, model kimliği ve ham yanıtı sakla. İlk taslağı çalıştırmadan önce oku. İnceleyen, bağımsız kabul örneğini seçer ve taslağa yaptığı düzeltmeleri yazar. Yerel modelden alınamayan katkıyı kimin yaptığı açıkça belirtilir.
8. Modül eklerken tek sorumluluğunu, giriş noktasını ve testini iki kod haritasına ekle. Politikayı dosya ve cihaz erişiminden ayır. Deneyler kendi kaynak kopyalarıyla tekrar çalışabilmeli.
9. Yazılan her Markdown notunu aynı klasörde Türkçe `ad.md` ve İngilizce `ad.en.md` olarak birlikte güncelle. Tek istisna kök README'dir: GitHub ana sayfası olduğu için İngilizcesi `README.md`, Türkçesi `README.tr.md`. İlk satırlarda dil bağlantısı olsun. İki çeviriden aynı ham kanıta git. Testler dosya çiftlerini ve yerel bağlantıları, inceleyen ise iki metnin anlamını denetler.
10. Hedef cihazda çalışacak sistem kodunu Rust ile yaz. Rust çekirdek bileşenlerinde `no_std` kullan. Mevcut Python deneyi ve kayıt aracı geliştirme bilgisayarında referans ve kanıt üretir. Davranışı değiştirirken Rust testlerini ve karşılaştırma testini çalıştır.
11. Rust API veya hedef davranışı hakkında karar verirken kılavuzdan ilgili sayfayı seç, yalnız gereken bölümü oku ve kullandığın API’yi kurulu derleyiciyle doğrula.
