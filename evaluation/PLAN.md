# 48 çiftlik değerlendirme planı

**Durum: yalnız plan ve boş yuvalar. Lisanslı veri yok, uzman etiketi yok, başarım sonucu yok.**

## Tasarım
| | TR→EN | EN→TR |
|---|---|---|
| Geliştirme | 12 çift, 2 eser, 2 çevirmen | 12 çift, 2 eser, 2 çevirmen |
| Kör test | 12 çift, 2 eser, 2 çevirmen | 12 çift, 2 eser, 2 çevirmen |

- Eser ve çevirmen iki bölüm arasında paylaşılmaz (`izi.py evaluate` ihlalde durur). Aynı yazarın eserlerini de aynı bölümde tutun; bu elle denetlenir.
- Her 6 çiftten biri yalın kontrol (kültürel/anlatısal işaret beklenmeyen).
- Her eserde mümkün olduğunca farklı boyutlar: kültürel nesne/ritüel, hitap/akrabalık, figüratif/mizah, anlatı sesi, metin/zaman.
- Pasajlar uzmanlarca, motor çıktısına bakılmadan seçilir. Motorun bulduğu pasajları seçmek duyarlılığı şişirir.

## Veri ve haklar
Her çift için: kaynak baskı, çevirmen, yayın yılı, sayfa, lisans veya yazılı izin, alıntı uzunluğu. Lisansı belirsiz metin kümeye girmez. Projede daha önce görülen örnekler (0.1 setleri, Storybooks pilotu, Zor Nikâhı) kör teste giremez.

## Etiketleme
1. İki bağımsız uzman, sistem çıktısını görmeden `CODEBOOK.md` ile kodlar (`gold`, `gold_second`).
2. Uyum (Cohen kappa) uzlaşıdan **önce** hesaplanır.
3. Uzlaşılan etiket `gold` olur; ayrışma kaydı saklanır. `gold_second` özgün ikinci kodlama olarak kalır.
4. Kör test etiketleri kural sürümü dondurulana kadar geliştiriciye verilmez.

## Ölçütler (ayrı ayrı; toplam puan yok)
- Kesinlik ve duyarlılık: (vaka, boyut) eşleşmesi.
- Kanıt doğruluğu: uzman aralıklarının tam kapsanması ve örtüşme. Aralık biçimi `{side,segment,start,end,quote}`; kaynak, hedef ve çift başarısı ayrı raporlanır. Biçim: `CODEBOOK.md`, `cevirizi.eval/2`.
- Yanlış alarm: kontrol çiftlerinde herhangi bir aday.
- Kararsızlık: `belirsiz` etkili adayların oranı. Motor tasarım gereği çoğunlukla belirsiz döner; bu oran yüksek olacaktır.
- Karar verilen etkide doğruluk: yalnız motorun hüküm verdiği durumlar.
- Etiketleyici uyumu: kappa ve n; iki etiketleyicinin boyut birleşimi üzerinden, eksik olan `yok` sayılır. Sistem çalışmasa da hesaplanır.
- Kapsam dışı ve çalışmayan vakalar `status` ile saklanır ve çıktıda listelenir; silinmez.

Çalışmayan sistem vakaları gerçek boş tahminden ayrı listelenir; `duyarlılık_çalışmayanlar_dahil` ayrıca verilir. Metin özeti uyuşmayan veya aralığı metinde bulunmayan tek bir kayıt bütün ölçümü durdurur. Köken/lisans/etiketleyici alanları beyandır.

12'şer vakalık dört hücre küçüktür: güven aralığı geniş olur. Sonuç yalnız bu kümeye aittir, genel çeviri başarımı sayılmaz.

## Çalıştırma
```bash
python3 izi.py evaluate evaluation/manifest_48.json
```
