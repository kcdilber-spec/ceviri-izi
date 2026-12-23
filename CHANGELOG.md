# Changelog
## Geliştirme (0.4 için, yayımlanmadı)
- `analyze --csv`: kartlar tablo programında kodlanabilmesi için CSV olarak yazılır (her kart bir satır; kaynak/hedef alıntıları, son karar ve inceleyen). Formül gibi başlayan hücreler metin olarak işaretlenir.
- `--version` seçeneği eklendi.
- Sözlük adayları (uzman gözden geçirmesi bekliyor): 19 yeni kültürel öğe (ör. Türk kahvesi, mantı, semaver, hamam, mahalle, kahvehane, kız isteme, kısmet, hoca, kadı), 6 yeni akrabalık terimi kümesi (anneanne/babaanne, dede, görümce/baldız/elti, kayınbirader, kaynana/kayınvalide, kayınpeder), 7 Türkçe ve 4 İngilizce kalıp ifade. Kural sürümü `kural-0.4.0-dev1`.
- Sözlük ikinci dalga adayları: 16 kültürel öğe (lahmacun, pide, tarhana, gözleme, salep, boza, şerbet, nargile, kilim, mangal, çeyiz, Hıdrellez, Nevruz, kandil, adak, sadrazam/padişah), 6 Türkçe ve 4 İngilizce kalıp ifade.
- Sözlük üçüncü dalga adayları: 22 kültürel öğe (kebap, köfte, kaymak, pekmez, sucuk, pastırma, künefe, şalvar, fes, sedir, cumba, yalı, bedesten/Kapalıçarşı, kervansaray, cenaze namazı, asker uğurlama, lohusa, kurşun dökme, dilek ağacı, derviş, yeniçeri, molla), "torun" akrabalık terimi, 6 Türkçe ve 4 İngilizce kalıp ifade.
- Yeni istisnalar: yara/kol sarma gibi "sarmak" fiili ve "Dede Korkut" özel adı kart açmaz.
- Gündelik kullanım istisnaları: "hocam" hitabı ve "kurban olayım" gibi sevgi sözleri kavram kartı açmaz.
- Düzeltme: `nesne` ve `kültürel_gönderge` işlevli sözlük öğeleri artık hata vermeden kart üretir; her öğenin işlevinin kod kitabındaki boyutlardan biri olduğu test edilir.
## 0.3.0-rc3 — 2026-12-22
- Karşılaştırmada kaynak ve hedef muhatap kanıtları, bağlam kipleri, gerçek metin aralıkları ve veri kökeni kontrolü iyileştirildi.
- Önceki atıf uyarıları ve kaynak bağlantıları geri kazanıldı.
- Yerel teknik kabul: 114 test, bilinen gerçek pilotta 8/8 atıf uyarısı.
## GitLab yayını (22 Aralık 2026, herkese açık; Zenodo DOI 10.5281/zenodo.25524152)
- Analiz motoru bayt düzeyinde aynı; tarihî örnekler paket dışında, simüle eşdeğer test girdileri eklendi.
- GitLab JUnit raporları, Türkçe/İngilizce README, veri politikası ve atıf taslağı eklendi.
- MIT lisansı eklendi; bilimsel doğrulama ayrıdır.
- Belge düzeltmeleri: test sonucu ifadesi Python sürümleriyle netleştirildi, CanMT künyesi güncellendi, mimari belgesindeki dosya adı düzeltildi. Bilimsel çerçevedeki kaynak notları yeniden yazıldı; eski klasörlerin README'lerindeki iç notlar temizlendi ve bütünlük listesi güncellendi. Kod ve test girdileri değişmedi.
