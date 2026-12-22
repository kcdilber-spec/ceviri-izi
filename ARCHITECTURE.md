# Mimari

```
izi.py ─ cevirizi/cli.py
          ├ model.py     proje şeması, alıntı/aralık ve hizalama doğrulaması
          ├ analyze.py   aday motoru + insan kartları → ortak kart modeli
          │    ├ lexicon.py  sürümlü işaret listesi
          │    ├ text.py     Türkçe İ/I, cümle, alıntı, olumsuzluk işaretleri
          │    └ (yükler) onceki-0.1/ceviri_izi.py: speaker()
          │               baglam-deneyi/baglam.py: facts()
          ├ store.py     özet zincirli karar günlüğü
          ├ report.py    Markdown ve HTML
          ├ server.py    127.0.0.1 inceleme ekranı
          ├ convert.py   0.1 ve 0.2 biçimlerinden aktarım
          └ evaluate.py  ayrı ölçütler, sızıntı denetimi
```
Yalnız standart kütüphane; yeni bağımlılık yok. Eski motor dosyaları değiştirilmedi; eski klasörlerin README'lerinde yalnız iç notlar temizlendi. Dosyaların bütünlüğü `tests/release_fixture_sha256.json` ile sınanır. `islev_kartlari.py` 0.3 tarafından içe aktarılmaz; kartları `convert.from_v02` ile taşınır.

## Proje dosyası (`cevirizi.project/0.3`)
- `id`, `title`, `brief{purpose,audience,genre,period}`
- `documents[]`: `id, side, language, kind, title, edition, translator, revision, license, locator, url?`, `segments[]{id,text,paragraph?,page?}`
- `alignments[]`: `{id, source[], target[]}` → 1:1, 1:n, n:1, n:n, n:0, 0:n. Bir parça tek hizalamada. Hizalanmayan parça raporlanır ama eksiltme sayılmaz.
- `entities[]{id,label}`, `mentions[]{entity,role,segment,start,end,quote}` (rol: muhatap, zamir, ad, konuşan, yargı_sahibi). Motor yalnız `muhatap` rolünü kullanır; diğerleri kayıt içindir.

### Akrabalık etkisi için gönderge koşulu
Kaynak seslenme sözcüğü kendi aralığıyla örtüşen tek bir `muhatap` anmasına bağlı olmalı. Hedefte: karşılık sözcükleriyle örtüşen anmalar tek kişiyi göstermeli ve etiketsiz bir seslenme kalmamalı; hedefte akrabalık sözcüğü hiç yoksa hizalı hedef parçalarındaki tek anma kullanılır ve odak o anmanın kendi aralığıdır (örtüşen etiketler tek anma sayılır; ayrı iki anma `çok_odak` olarak belirsizdir). İki akrabalık sözcüğünü birden kapsayan geniş anma sayılmaz. Kaynak ve hedef kişi aynı değilse `farklı_gönderge`; yok/çok aday ise `belirsiz`. Aynı `label` iki kişide varsa ada dayalı kalıplar kapatılır.

### Bağlam kipleri
`odak`, `onceki` (varsayılan), `butun`. İlk ikisinde odak hizasından sonraki parçalar hiç kullanılmaz; akrabalık olgusu ve cinsiyet dayanağı için sınır daha dardır: bulguyu içeren cümle. Hüküm doğurmayan işlev sinyalleri (ritüel, misafir) odak parçasının tamamını görebilir. `onceki` kipinde akrabalık olguları aynı belgenin bütün önceki parçalarından, sözcük sinyalleri (ritüel, misafir, cinsiyet) aynı ve bir önceki paragraftan gelir. Sonraki akrabalık kanıtı `later_evidence` alanındadır. İnsan kartları kipten etkilenmez.
- `relations[]{id,entity,role: akraba|akraba_değil,asserted_by,evidence[]}`. Kayıt parça kapsamlıdır; zamanla değişen ilişkiyi modellemez.
- `cards[]`: `CODEBOOK.md`.

Karakter aralığı parça içi Unicode kod noktasıdır, eserin bütünündeki ofset değildir. `page` alanı beyandır.

## Kart kimliği ve sürümleme
`card_id` = özet(kural sürümü, proje özeti, kart içeriği; motor kartlarında bağlam kipi dahil). Proje özeti belgelerin tamamını (metin, baskı, revizyon, lisans), yönergeyi, hizalamaları, kişi ve ilişki kayıtlarını kapsar. **Bilinçli olarak geniş:** projedeki herhangi bir belge değişikliği bütün kartları yeni yapar; hiçbir onay yeni metne taşınmaz. Eski kararlar silinmez, “bağlı olmayan eski kararlar” olarak gösterilir. `lineage` yalnız “bu kartın eski sürümünde karar vardı” uyarısı içindir. İnsan kartı listesi (`cards`) proje özetine girmez: bir kart eklemek diğer kararları düşürmez; kartın kendisi değişirse kimliği değişir.

## Karar günlüğü
JSONL, yalnız ekleme, `flock`, `fsync`, her kayıtta önceki kaydın özeti ve kartın o anki kopyası. Ara kayıt değişirse/silinirse okuma ve ekleme durur. **Koruyamadıkları:** sondan kırpma, zincirin tümden yeniden yazılması, `reviewer` adının doğruluğu. `history` çıktısındaki `head` değerini ayrıca saklayın. Yarım kalmış bir yazma günlüğü kilitler; yedekten düzeltilmelidir.

## Sunucu
Yalnız 127.0.0.1; Host denetimi, oturum jetonu, 20 kB gövde sınırı, HTML kaçışı, CSP. Kimlik doğrulama yok; aynı bilgisayardaki kullanıcılar sayfayı açıp karar ekleyebilir.

## Motor kuralları
`analyze` yalnız TR→EN ve EN→TR için aday üretir. Kural aileleri: kavram (yemek, ritüel, inanç, tarih unvanı), akrabalık/hitap, misafirperverlik (kalıp, davet, ikram + ev/misafir bağlamı), kalıp söz, zamir cinsiyeti, atıf, kiplik, hedefte ekleme. İroni, metafor, mizah, motif, metinlerarasılık, zaman ve geciktirilmiş bilgi için **otomatik aday yoktur**; yalnız insan kartı. Uyarı işaretleri (`olumsuzluk_işareti`, `çerçeve_veya_ironi_işareti`, `gömülü_söz`) yüzeyseldir.
