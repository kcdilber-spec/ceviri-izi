# Kodlama kitabı

## Kodlama sırası
1. Yönergeyi (amaç, okur, tür, dönem) yazın. 2. Parçaları paragraf bilgisiyle hizalayın. 3. Her işlev için **ayrı kart** açın. 4. Önce A'yı betimleyin, sonra B, en son C. 5. İki tarafın kanıt aralığını verin. 6. Makul ikinci okuma varsa `alternatives` alanına yazın. Niyet veya okur tepkisi yazmayın.

## Boyutlar (`dimension`)
| Grup | Kodlar |
|---|---|
| Kültürel nesne/ritüel | nesne, ritüel, yemek, inanç, tarih, kültürel_gönderge |
| Toplumsal ilişki | hitap, akrabalık, statü, nezaket, söz_edimi, toplumsal_ilişki, misafirperverlik |
| Figüratif/mizah | deyim, atasözü, metafor, ironi, mizah, kalıp_söz |
| Anlatı sesi | anlatıcı_sesi, karakter_sesi, odaklanma, yargı_sahibi, kiplik, anlatı_sesi, söylem_işlevi, zamir_cinsiyet |
| Metin/zaman | metinlerarasılık, motif, zaman, geciktirilmiş_bilgi |

## A) İşlem (`operation`) — betimleme, hüküm değil
| Kod | Ölçüt | Sentetik örnek |
|---|---|---|
| aktarım | öge doğrudan karşılıkla taşınır | teyze → aunt |
| ödünçleme | kaynak ad/yerleşik alıntı kalır | aşure → ashure |
| yabancılaştırma | kaynak kültürün yabancılığı görünür tutulur | abla → *abla* |
| yerlileştirme | hedef kültür çerçevesine çekilir | Fransızca ana dil → Türkçe |
| açıklama | ek bilgi verilir | ashure, a wheat pudding |
| eksiltme | ögenin/bilginin karşılığı yok | (telafi aradıktan sonra) |
| ekleme | kaynakta olmayan bilgi | özne belirtilmemiş → she |
| genelleştirme | üst kavram | aşure → dessert |
| özelleştirme | alt/daha belirli kavram | tatlı → baklava |
| ikame | başka bir öge/niteleme | kına gecesi → hen night |
| telafi | kayıp başka yerde/yolla karşılanır | hitap tonu sonraki cümlede |
| belirlenemedi | kanıt yetmiyor | — |

`operation_note` serbest açıklamadır. `yerlileştirme/yabancılaştırma` ile `ikame/genelleştirme` örtüşebilir; en belirleyici olanı `operation`, diğerini notta yazın. Bu örtüşmenin kodlayıcı uyumuna etkisi ölçülmedi.

## B) İşlev
Ögenin bu pasajda ne yaptığını tek cümleyle yazın (yalnız ne olduğunu değil). Aynı sözcük farklı işlev taşıyorsa ayrı kart; farklı sözcükler aynı işlevi taşıyorsa her kartta aynı işlev ifadesini kullanın.

## C) Etki (`effect`)
- korundu: tanımlanan işlev hedefte de kuruluyor.
- kısmen_korundu: işlevin ayırt edilebilir bir kısmı kalıyor, bir kısmı kayıyor; hangisi olduğunu yazın.
- değişti: hedefte başka bir işlev/gönderge kuruluyor. Hata demek değildir.
- belirsiz: bağlam veya kanıt yetersiz, ya da okumalar çatışıyor.
- uygulanamaz: işlev sorusu bu vaka için anlamlı değil.

## D) Kanıt
En küçük yeterli aralık; bağlam kanıtını ayrı aralık olarak ekleyin. İkincil alıntının `locator` alanına aktaran yayının sayfasını, `page` alanında asıl baskı sayfasının **aktarıma göre** olduğunu belirtin.

## Muhatap anması
Akrabalık karşılaştırması istiyorsanız **iki tarafta da** seslenme sözcüğünün tam aralığını `muhatap` olarak işaretleyin. Yalnız kaynağı işaretlemek sonuç vermez. Anmayı cümlenin tamamına yaymayın. Hedefte yalnız adla seslenme varsa bağlam sınırı bu anmadan hesaplanır; aynı hizada ayrı iki seslenme işaretlenmişse sonuç belirsiz kalır.

## Değerlendirme etiketleri (`cevirizi.eval/2`)
Her vaka: `texts.source|target{revision,segments[{id,text}]}`, bunların özeti `text_sha256`, `data_kind` (gerçek/sentetik), `provenance{license,source_ref,target_ref}`, `gold` ve `gold_by`, isteğe bağlı `gold_second` ve `gold_second_by`, `system{status,predictions}`. Kanıt: `{side,segment,start,end,quote}`. Uzman “bu boyut yok” diyorsa `{"dimension":…, "effect":"yok", "evidence":[]}` yazın. Köken (`license`, `source_ref`, `target_ref`), `revision`, `gold_by` ve `gold_second_by` metin olmalıdır; null, sayı, mantıksal değer, liste, nesne, boş, yalnız noktalama ve `bilinmiyor/yok/none/null/N/A/TBD` gibi yer tutucular yok sayılır. Geçersiz köken veya `gold_by` vakayı puan dışı bırakır; geçersiz `revision` bütün ölçümü durdurur; geçersiz veya birinciyle aynı (büyük-küçük harf ve boşluk farkı sayılmaz) `gold_second_by` uyuma katılmaz. Bu biçim denetimidir, doğrulama değildir.

`status`: çalıştı / çalışmadı / kapsam_dışı; boş `predictions` yalnız “çalıştı, bir şey bulmadı” demektir.

## E) İnsan kararı
`tercih_savunulabilir`, `sorun` (yönergeye göre; gerekçe zorunlu), `kanıt_yetersiz`, `yanlış_alarm`. İsterseniz kendi etki kodunuzu (`--effect`) ekleyin; kartın önerisi silinmez.
