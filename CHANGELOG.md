# Changelog
## Geliştirme (0.4 için, yayımlanmadı)
- `analyze --csv`: kartlar tablo programında kodlanabilmesi için CSV olarak yazılır (her kart bir satır; kaynak/hedef alıntıları, son karar ve inceleyen). Formül gibi başlayan hücreler metin olarak işaretlenir.
- `--version` seçeneği eklendi.
## 0.3.0-rc3 — 2026-12-22
- Karşılaştırmada kaynak ve hedef muhatap kanıtları, bağlam kipleri, gerçek metin aralıkları ve veri kökeni kontrolü iyileştirildi.
- Önceki atıf uyarıları ve kaynak bağlantıları geri kazanıldı.
- Yerel teknik kabul: 114 test, bilinen gerçek pilotta 8/8 atıf uyarısı.
## GitLab yayını (22 Aralık 2026, herkese açık; Zenodo DOI 10.5281/zenodo.25524152)
- Analiz motoru bayt düzeyinde aynı; tarihî örnekler paket dışında, simüle eşdeğer test girdileri eklendi.
- GitLab JUnit raporları, Türkçe/İngilizce README, veri politikası ve atıf taslağı eklendi.
- MIT lisansı eklendi; bilimsel doğrulama ayrıdır.
- Belge düzeltmeleri: test sonucu ifadesi Python sürümleriyle netleştirildi, CanMT künyesi güncellendi, mimari belgesindeki dosya adı düzeltildi. Bilimsel çerçevedeki kaynak notları yeniden yazıldı; eski klasörlerin README'lerindeki iç notlar temizlendi ve bütünlük listesi güncellendi. Kod ve test girdileri değişmedi.
