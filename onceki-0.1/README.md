# Çeviri İzi 0.1.0 — araştırma prototipi

TR→EN ve EN→TR, elle hizalanmış kısa pasajlar için üç kart türü: hitap/ilişki, ritüel/âdet, yargının sahibi. Python 3.10+; harici bağımlılık, API, ücret veya internet erişimi yok.

## Mac veya Python ortamında

```sh
python3 ceviri_izi.py analyze ornekler.jsonl --output kartlar.jsonl --report benim-raporum.md
python3 -m unittest -v
```

Her JSONL satırındaki source/target, dil yönü, referans, revizyon, kimlik ve brief alanlarını kendi hakları uygun, hizalanmış pasajınızla doldurun. Önceki/sonraki bağlam isteğe bağlıdır; raporda görünür, otomatik çözümlenmez ve kanıt sayılmaz. Örneklerdeki expected_categories yalnız deney etiketidir; karar fonksiyonu tarafından kullanılmaz.

Rapor, komutla yerel olarak üretilir. Her kartın kimliği ve iki metindeki karakter aralıkları gösterilir. Bir tarafta eşleşme yoksa yapay alıntı yerine boş kanıt listesi ve taranan alan kullanılır. Aynı ad, aynı yargıyı otomatik kanıtlamaz. Aday bulunmamış olması çevirinin doğru olduğunu göstermez.

## İnsan kararı

Rapor veya JSONL'den kart kimliğini seçin:
```sh
python3 ceviri_izi.py review kartlar.jsonl kararlar.jsonl KART_KIMLIGI --reviewer "İnceleyen" --decision kanıt_yetersiz --note "Komşuluk ilişkisini gösteren önceki paragraf gerekli."
```
Seçenekler: tercih_savunulabilir, sorun, kanıt_yetersiz, yanlış_alarm. Her karar ayrı olay olarak eklenir; önceki kayıt üzerine yazılmaz. Kart ve günlük dosyaları ayrı olmalıdır. İlk sürüm tek kullanıcılı; eşzamanlı yazma veya kimlik doğrulama yok.

## Deney raporu (22 Aralık 2026)

- 10 otomatik test başarıyla geçti.
- 12 kurmaca tasarım çiftinin kart KATEGORİ kümeleri beklenenle eşleşti. Bu, anlam veya kalite doğruluğu değildir. Toplam 12 kart.
- 6 kurmaca sınır örneği: yalnız 3'ünde beklenen kategori kümesi eşleşti. S01 misafirperverlik ifadesini ve S02 aşureyi kaçırdı; S06 sıradan teşekkürde bağlam dışı aday üretti. S03'te korkunç sözcüğünü atıf adayı olarak buldu; gerçek odaklanmayı çözemedi. Bu yüzden 3/6 kategori sonucu bile yorum doğruluğu sayılmaz. 4 kart çıktı.
- Önceki yayımlanmış 10 Storybooks çifti tekrar işlendi: önceden olumlu/önemli olarak seçilen 8 çiftte birer ses kartı, iki kontrol çiftinde hiç kart yok. G02–G04'te iki tarafta aynı ad işareti bulundu, beş kartta kimlik/bağlam çözümü gerekti. Bu veri önceki Kimin Sözü? pilotundan bilindiği için bağımsız sınama değildir. G05 bakış işareti silinse de anlatıcı değişmiş demek değildir. Okuyucu doğrulaması yapılmadı.
- Bu sürüm, otomatik çeviri, tarihsel bilgi doğrulama, kültürel kayıp tespiti ve bağımsız editör başarımı iddiasında bulunmaz. Sözlük kalıpları kapsam dışındaki ögeleri kaçırabilir, yüzeysel eşleşmeler yanlış alarm verebilir. Çeviri işlemi ya da işlevin korunması için insan gerekçesi gereklidir. Paragraf hizalama, derlem ve model entegrasyonu sonraki aşama.

Gerçek pilot metinleri ve kaynak kayıtları kamuya açık aday pakete dahil değildir. Önceki kaynak notları geçerlidir: yayımlanmış kısa çiftler, G06 İngilizce soldan kısaltılmış, ilk anlatılan dilin İngilizce olduğu iddiası yok. Görsel/ses alınmadı.
