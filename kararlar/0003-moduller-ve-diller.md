# 0003 · Modül sınırları ve çalışma dilleri

[English](0003-moduller-ve-diller.en.md)

**Tarih** 5 Aralık 2026 · **Durum** Kabul edildi

**Modüller.** Her bileşenin tek sorumluluğu, anlaşılır girdisi ve çıktısı, tek başına sınanabilen davranışı ve kod haritasında bir adresi olmalı. Örneğin CPU politikasına iki kuyruğun durumu verilir. Politika seçtiği kuyruğu ve nedenini döndürür. Kuyruktan işi alan ve günlüğü yazan çağıran katmandır. Kaynak kopyalarını içeren deney biçimi v1 tek dosyayı arşivler. Bir deneyin ileride birden çok yerel dosyaya ihtiyacı olduğunda önce o sürümde gereken tüm kaynakların temiz kopyadan tekrar oynatılabildiğini test ederiz.

**Programlama dilleri.** Hedef cihazda çalışacak sistem bileşenlerinde Rust, çekirdek bileşenlerinde `no_std` kullanıyoruz. İlk Rust bileşeni CPU zamanlama politikasını uyguluyor. Python kayıt aracı ve benzetim bağımsız referans olarak geliştirme bilgisayarında çalışıyor. Donanım girişinde gerektiği kadar Assembly kullanacağız. Tam çekirdeğin açılışı ayrıca doğrulanacak. [Rust zamanlama politikası](../crates/scheduler/src/lib.rs)

**İki dilde notlar.** Yazdığımız her Markdown notunun Türkçe `ad.md` ve İngilizce `ad.en.md` karşılığı aynı klasörde bulunur. İkisi de aynı kararı, ölçüyü ve kanıtı içerir. Bir değişiklikte iki metin birlikte güncellenir. Ham komut çıktısı, model yanıtı, veri şeması ve koşu kimliği tek özgün kayıttır. İki dildeki yorumlar aynı kayda bağlanır.

**Okuma maliyeti.** Bir ajan tek dildeki haritadan ilgili simgeye ve teste geçebilir. Yeni modülü ekleyen kişi aynı değişiklikte haritayı günceller. Belge testleri eş dosyayı ve göreli bağlantıları denetler. Çeviride anlam eşdeğerliği inceleme sırasında kontrol edilir.
