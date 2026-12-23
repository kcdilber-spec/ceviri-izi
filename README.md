# Çeviri İzi | Translation Trace
**Evidence-grounded annotation of cultural and narrative shifts in translation**

Çeviri İzi, Prof. Dr. Kadir Can Dilber'in KCD Research Lab bünyesindeki yerel araştırma prototipidir. Edebî kaynak metin ile çevirisini yan yana getirir; kültürel kodlar, hitap, ritüel, kiplik ve anlatıdaki yargı sahibine ilişkin inceleme adaylarını kanıt aralıklarıyla gösterir. Araştırmacının yorumunu ve sürümlü karar geçmişini saklar.

Translation Trace is a local, rule-based research prototype for examining cultural and narratological shifts in aligned source and target texts. It records evidence spans and human annotations rather than producing translations or a translation-quality score. Automated candidate generation is limited to Turkish↔English; other language pairs support manually authored cards.

## Durum / Status
**0.4.0 — araştırma prototipi.** Python 3.11, 3.12 ve 3.13 (Linux) üzerinde 129 yazılım testi yerelde ve GitLab CI'da geçmektedir. Sözlükte 73 kültürel öğe, 16 akrabalık terimi kümesi ve 43 kalıp ifade vardır; 0.4 ile eklenenler uzman gözden geçirmesi bekleyen adaylardır. 0.3.0-rc3 sürümünde bilinen 10 çiftlik pilotta 8/8 eski atıf uyarısının korunduğu doğrulanmıştı. Bu sonuçlar çeviri doğruluğu veya bağımsız bilimsel geçerlik ölçümü değildir. Pakette tarihî pasajlar yerine tamamen kurmaca kaynak-kapısı test girdileri kullanılır. Mac/Safari görsel kabulü ve yeni uzman kör testi henüz yapılmadı.

- Kanıt ile yorum ayrı tutulur.
- Üç bağlam kipi: odak, önceki, geriye dönük bütün metin.
- İnceleme kararları metin/kural revizyonuna bağlanır; eski onaylar sessizce aktarılmaz.
- Python standart kütüphanesi dışında bağımlılık, model veya API gerektirmez.
- Yerel inceleme sunucusu; ağ servisi olarak yayınlanmamalıdır.

## Kullanım / Quick start
Python 3.11+ tavsiye edilir. Depo klasöründe:
```bash
python3 -B izi.py analyze examples/sentetik_tr_en.json --md rapor.md --html rapor.html --json rapor.json
python3 -B izi.py serve examples/sentetik_tr_en.json kararlar.jsonl
```
Açın: http://127.0.0.1:8765/ · Durdurmak için Ctrl+C. Örnek tamamen kurmacadır; akademik veri değildir. Karar kaydını özel tutun.

```bash
python3 -B izi.py --version
python3 -B izi.py analyze examples/sentetik_tr_en.json --csv kartlar.csv   # kartları tablo programında kodlamak için
python3 -B izi.py --help
python3 -B scripts/run_tests.py --suite main --junit reports/main.xml
python3 -B scripts/run_tests.py --suite legacy --junit reports/legacy.xml
python3 -B scripts/run_tests.py --suite context --junit reports/context.xml
```

## Bilimsel yöntem / Method
[Bilimsel çerçeve](SCIENTIFIC_FRAMEWORK.md) · [Kod kitabı](CODEBOOK.md) · [Mimari](ARCHITECTURE.md) · [Değerlendirme planı](evaluation/PLAN.md) · [Veri politikası](DATA_POLICY.md)

The software does not establish a translator's intention, cultural correctness, audience response or scholarly validity. Candidate flags require a researcher’s assessment. No public corpus or blind benchmark is bundled.

## Atıf / Citation
Tüm sürümler: [10.5281/zenodo.25524151](https://doi.org/10.5281/zenodo.25524151). Sürüm 0.3.0-rc3: [10.5281/zenodo.25524152](https://doi.org/10.5281/zenodo.25524152). Sürüm 0.4.0'ın DOI'si, sürüm GitHub kopyasında yayımlanınca Zenodo'da oluşur. Atıf bilgisi için [CITATION.cff](CITATION.cff). Hakemli yayın iddiası yoktur.

## Lisans / License
Kod, [MIT lisansı](LICENSE) kapsamında hazırlanmıştır. Üçüncü taraf edebî pasajlar ve özel karar günlükleri bu pakete dahil değildir.
