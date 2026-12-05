# 0008 · Gece istemi, hata özeti ve Qwen4 penceresi

[English](0008-gece-istemi-ve-pencere.en.md)

**Tarih** 5 Aralık 2026 · **Durum** Kabul edildi · [0006](0006-yerel-ajan.md) ve [0007](0007-model-secimi.md) kararlarındaki 8.192 tokenlık Qwen4 penceresinin yerini alır.

## Sorun

Ana kuyruk 35 görevin 8'ini kabul etti. Not metni ve sağlama toplamı görevleri üç denemede takıldı. Bütçe görevi aynı nedenle bir tur kaybetti. Kayıtlarda dört ayrı neden görüldü. [Özet kanıt](../kanit/gece-002/takilma.json)

1. Taslak, kabul sınamasının `-F unsafe-code` seçeneğiyle derlendiği modüle `#[no_mangle]` yazdı. Kuyruğa giden özet çıktının son 450 karakteriydi ve hata satırını değil yalnız notu taşıyordu.
2. İnceleyen, ikinci turdaki doğru taslağı eski hatayı kabul sınamasına yükleyerek reddetti. Sonraki taslak dondurulmuş `gece/kabul/` dosyasını da döndürdü. Hata iletisi yolu adlandırmadı.
3. Geliştirici FNV-1a test sabitlerini elle türetip yanlış buldu. Son turda inceleyen aynı hesabı yaparken 750 tokenlık yanıt sınırına ulaştı.
4. Sistem metninin 5,4 kB'ının 5,1 kB'ı iki dildeki proje kurallarıydı.

## Karar

- Geliştirici istemi izinli yolları sayar. Crate düzeyi öznitelik, `#[no_mangle]`, `#[export_name]`, `#[link_section]`, `extern` ve `unsafe` yasaktır. Birim testi yalnız görevde veya tasarımda verilen değerleri ya da özellikleri (sınır, belirlenimcilik, gidiş-dönüş) sınar. Özet ve sağlama değerleri elle türetilmez.
- İnceleyen ve mimar, kabul sınamasının dondurulmuş ve güvenilir olduğunu, geri bildirimin önceki taslağı anlatabileceğini bilir. İnceleyen özet ve sağlama değerini elle hesaplamaz, gerekçeyi 120 sözcüğün altında tutar.
- Derleme ve test hatasında kuyruğa ilk `error` satırları, başarısız test adı ve `left`/`right` değerleri gider. Bu satırlar yoksa son 450 karakter gider.
- İzinsiz yol hatası dönen yolu ve izinli yolları yazar.
- Bu kurallarla yapılan ilk yeniden denemede not metni taslakları bağımsız sınamayı geçti ama kendi testlerinde düştü: biri rakamla başlayan test adı yazdı, biri elle saydığı bir dizgenin uzunluğunu yanlış verdi. Sağlama taslağı yine elle türetilmiş bir FNV-1a değeri yazdı. İki kural daha eklendi: kendi testi düşen taslağa dondurulmuş sınamanın geçtiği ve hangi testin hangi değerle düştüğü söylenir, uzun girdiler `[b' '; 64]` gibi üretilir, özet görevlerinde yalnız başlangıç değeri ve özellikler sınanır. İkinci turda not metni kabul edildi, ama sağlama taslağı yine elle hesaplanmış vektör yazdı. Not komutunun üç denemesinin üçü de taslağın test kodunda düştü: ikisi `&[u8; N]` tür uyuşmazlığı, biri yanlış sayılmış boşluk. Fonksiyonlar bağımsız sınamayı geçiyordu. Aynı belirtiye üçüncü bir kural yazmak yerine yaklaşım değişti: **taslak test yazmaz, modülü dondurulmuş bağımsız sınama sınar.** Eski kabul edilmiş modüllerin testleri yerinde kalır. İnceleyen eksik test için reddetmez.
- Inkling, birden çok kabul edilmiş modüle bağlı not uygulaması (üç) ve not paketleme (iki) görevlerinde mimar olarak her denemede aynı 11.269 baytlık şablon belirteci döngüsünü üretti. Düşük sıcaklıkta yeniden deneme aynı çıktıyı verir. Mimar yanıtı kullanılamazsa tasarımı Qwen4 yapar ve olay `mimar-yedek` olarak kaydedilir.
- Bütün görevler takılınca kuyruk durup elle yeniden başlatılmayı bekliyordu. Artık takılan görevlere aynı çalıştırmada en çok üç tur açılır. Her tur üç deneme ve son geri bildirimi taşır.
- Gece isteminde kurallar yalnız İngilizce verilir. İki dildeki notları kod üretir.
- Qwen4 penceresi 32.768 token, KV önbelleği q8_0'dır. Inkling, Bonsai ve Qwen3.8 8.192 tokenda kalır, çünkü onlar ölçülmedi.

## Ölçüm

32 GiB Apple M5'te aynı llama.cpp b13002 sunucusu dört yapılandırmayla açıldı. İstemin başına bir doğrulama sayısı kondu, pencere dolana kadar kayıt satırı eklendi ve sayı soruldu. İlk koşu istemi kırpmadığı için her yapılandırmada pencereyi aştı ve sunucu 400 döndü. Arşivde duruyor. [İlk koşu](../kosular/20261205T174728Z-e94f7ccc81ba/ozet.json) · [Düzeltilmiş koşu](../kosular/20261205T174823Z-5502891b97f9/ciktilar/olcumler.jsonl)

| Pencere | KV | İstem tokenı | Doğru sayı | İstem token/sn | Üretim token/sn | İstek süresi |
|---|---|---|---|---|---|---|
| 8.192 | f16 | 7.972 | evet | 442 | 28,3 | 18 sn |
| 16.384 | f16 | 16.182 | evet | 386 | 22,7 | 42 sn |
| 32.768 | f16 | 32.571 | evet | 373 | 27,6 | 88 sn |
| 32.768 | q8_0 | 32.571 | evet | 404 | 29,5 | 81 sn |

Ölçüm sırasında Mac'te başka uygulamalar da çalışıyordu ve sistem takası 18–19 GB arasındaydı. Takas sayaçları her adımda arttı. Fark yapılandırmayı ayırt edecek kadar düzenli değildi. Doğru sayı testi yalnız uzak bilgiyi hatırlamayı sınar, kod kalitesini sınamaz.

## Kabul deneyi

Birim testleri yeni davranışları sınar: geliştiriciye yolların ve kuralların verilmesi, inceleyenin dondurulmuş sınama kuralı, izinsiz yol iletisi, gerçek Seatbelt altında `#[no_mangle]` hatasının ilk satırla bildirilmesi, `left`/`right` değerlerinin korunması, profile göre pencere ve sunucu seçenekleri. Takılan görevlerin aynı kuyrukta yeniden denenmesi günlüğe yazılır. [Günlük](../GUNLUK.md)

## Değiştirme yolu

Pencere ve önbellek `tools/local_backend.py` içindeki `WINDOWS` ve `KV_CACHE` sözlüklerindedir. Başka bir model ölçülünce `deneyler/baglam_penceresi.py` yeni bir girdiyle `kayit.py calistir` üzerinden çalıştırılır. İstem kuralları `tools/gece_model.py` içindeki `DRAFT_RULES` ve `FROZEN` sabitlerindedir. Kuyruğun plan ve kabul dosyaları bu kararla değişmez. Kayıtlı koşu kaldığı yerden sürer.
