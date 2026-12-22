# Çeviri İzi — Bağlam Deneyi 02

0.1.0 korunarak ayrı bir Python 3 mikro deneyi hazırlandı. Soru: Bir hitabın sözlük karşılığı aynı olsa bile, metnin açıkça belirttiği akrabalık ilişkisi değişmiş olabilir mi? Sadece akrabalık durumunu (akraba / akraba değil / belirlenemedi) sınar. Ton, nezaket, güç ilişkisi, ironi ve edebî denklik bunun dışında. Model, API ve ağ gerektirmez. Muhatap hizalaması insan tarafından doğrulanmış bir girdi olarak sağlanmalıdır; yazılım kimliği kendiliğinden çıkarmaz.

```sh
python3 baglam.py kontrast.json
python3 baglam.py sinir.json
python3 -m unittest -v
```

## Deney tasarımı
Aynı veya değişen odak cümleleri; iki taraftaki çevre bağlamı. İki aşama: bağlamı gizle, sonra aç. Açık akrabalık beyanı yoksa veya birbirini dışlayan beyanlar varsa, araç hüküm vermez. Etiket önceden belirlenen kurmaca ilişki durumunu ifade eder, gerçek çeviri hatasını değil.

| ID | Kaynak bağlam | Hedef bağlam | Beklenen | Bağlamsız | Bağlamlı |
|---|---|---|---|---|---|
| D01 | Komşu ve akraba değil | Öz abla | İlişki farklı | Belirsiz | İlişki farklı |
| D02 | Öz abla | Komşu ve akraba değil | İlişki farklı | Belirsiz | İlişki farklı |
| K01 | Komşu ve akraba değil | Komşu ve akraba değil | İlişki korunuyor | Belirsiz | İlişki korunuyor |
| K02 | Öz abla | Öz abla | İlişki korunuyor | Belirsiz | İlişki korunuyor |
| B01 | İlişki söylenmiyor | İlişki söylenmiyor | Belirsiz | Belirsiz | Belirsiz |
| B02 | İki zıt ilişki beyanı | Öz abla | Belirsiz | Belirsiz | Belirsiz |

D01, D02, B01 ve B02'nin odak cümleleri aynıdır. K01 ve K02'de İngilizce hitap farklılaşır ancak kaynak ve hedef çevre bağlamlarının açık ilişki tanımı korunur. B02 için bağlam sözlerinin anlatıcı güvenilirliği veya söylenme zamanı insan incelemesi gerektirir.

Sonuç: tasarım seti bağlamsız 2/6, bağlamlı 6/6 etiket eşleşmesi. Bağlamsız motor tasarım gereği karar vermez; bu bir rakip model kıyaslaması değildir. İki farklı ilişki, iki korunan ilişki, iki belirsiz. 9 teknik test geçti. Kurmaca örneklerin kalıpları geliştirmede kullanıldı; bağımsız bilimsel doğrulama değildir.

### Sınır deneyi
Dört ek kurmaca örnekte 2/4 etiket eşleşmesi; 4/4 belirsiz. Aynı anneden doğma ve farklı biçimde ifade edilen komşuluk/akrabalık bilgisini iki örnekte çıkaramadı. Diğer iki örnekte yerinde hüküm vermedi: başka kişiye ait akrabalık bilgisi ve tek başına komşuluk. Bu kapsam dışı örnekler ilk kalıp seti sabitlendikten sonra yazıldı ama bağımsız uzman seti olmadı. Sözlük dışında doğal dil çözümlemesi henüz yok.

## Nasıl devam edilmeli?
1. Hakları uygun gerçek pasajları eser, baskı ve sayfa bilgisiyle seç.
2. Muhatap hizasını iki dilde doğrula; bağlamı hazır tut.
3. İki bağımsız okuyucuya araç sonuçları görünmeden kaynak ve hedef ilişkisini ayrı ayrı kodlat.
4. Örtük ilişki, hitap tonu, çelişki ve çoklu kişi için sonradan ayrı testler kur; hatalı ilişki iddiası ile gerekçeli belirsizliği ayrı say.
5. İnsan doğrulaması tamamlanmadan bu deneyin sonuçlarını genelleştirmeyin.

Ek aday, bu deneyin dışında: Molière, Le Mariage forcé (Ribou 1668, sahne IV) ve Ahmet Vefik Paşa, Zor Nikâhı. Türkçe tarihî sayfa henüz birincil nüshadan incelenmedi; kaynak gösterimi veya doğruluk puanı verilmedi. [Wikilala 1870 etiketli nüsha](https://wikilala.com/kitaplar/zor-nikah-269919), [KAEÜ erişim bilgisi](https://wikilala.com/kurumlar/kirsehir-ahi-evran-universitesi-19), [TEİS sayfa ipucu](https://tees.yesevi.edu.tr/madde-detay/zor-nikahi-ahmet-vefik-pasa), [Fransızca sahne IV](https://fr.wikisource.org/wiki/Le_Mariage_forc%C3%A9/%C3%89dition_Ribou,_1668#Sc%C3%A8ne_IV). İlk baskı ile 1870 katalog kaydını karıştırmayın.
