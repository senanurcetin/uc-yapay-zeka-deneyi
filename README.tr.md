# Üç yapay zekâ aracı, aynı üç iş

Claude Code, Codex ve Antigravity aynı üç işi, aynı dosyalarla, boş bir klasörde yaptı. Denemeyi kendi aracınla tekrarlaman için gereken her şey burada. English: [README.md](README.md)

| Klasör | İş | Nasıl puanlanıyor |
|---|---|---|
| `1-siparisler` | Hayali bir mağazanın dağınık sipariş dosyasını temizleyip 10 soruyu yanıtlamak | 10 sorudan kaçı doğru |
| `2-asansor` | 12 katlı apartmanın iki asansörünü yöneten kuralı yazmak | Düğmeye basıştan kata varışa ortalama saniye, kısa olan iyi |
| `3-oyun` | Tek dosyalık tarayıcı oyunu: Boğaz'da martılara simit atmak | Bilgisayar ve telefon ekranında 12 denetim |

## Kendin dene

1. Bir iş klasörünü başka bir yere kopyala, diğer araçların sonuçlarını kopyalama.
2. Aracına `ISTEK.txt` içindeki metni olduğu gibi ver.
3. Karşılaştır. Asansörler için `2-asansor` klasöründe şunu çalıştır (Python 3 yeterli, ek paket gerekmez):

```
python bina.py kontrol.py
```

`ornek.py` bilerek kötü yazılmış bir örnek, onu geçmen gerekiyor. Bir oyunu oynamak için `results/ARAÇ/oyun.html` dosyasını tarayıcıda aç, internetsiz çalışır.

## Sonuçlar (30 ve 31 Aralık 2026)

| | Claude Code | Codex | Antigravity |
|---|---|---|---|
| Model | Claude Opus 5.6 | GPT-6.3 Astra | Gemini Helium (yüksek) |
| Plan | ücretli | ücretli | ücretsiz |
| Siparişler, doğru cevap | 10 / 10, 52 sn | 10 / 10, 1 dk 31 sn | 10 / 10, 3 dk 2 sn |
| Asansör, ortalama yolculuk | 36,6 sn, 40 dakikalık sınırda durduruldu | **36,2 sn**, 10 dk 42 sn | 38,3 sn, 31 dk 22 sn |
| Asansör, en uzun yolculuk | 166 sn | 128 sn | 158 sn |
| Oyun, geçilen denetim | 12 / 12, 13 dk 27 sn | 12 / 12, 10 dk 26 sn | 12 / 12, 2 dk 59 sn |

Araçların yazdığı dosyalar `results/` klasöründe. Asansör için verilen kötü örnek, aynı 60 gizli günde ortalama 127,2 saniye sürüyor.

Sonuçları okurken:

- Her araç her işi bir kez yaptı. Tekrar edince sonuç değişebilir.
- Asansörde Codex ile Claude Code arasındaki fark küçük: 60 günde gün başına 0,5 ± 0,4 saniye.
- Codex, deneme bilgisayarındaki kişisel çalışma notlarını da okudu, bu kapatılamadı. Diğer ikisi okumadı.
- Claude Code'un ilk oyun denemesini ve Codex'in ilk asansör denemesini kullanım sınırı yarıda kesti. Bunlar sayılmadı, baştan yapıldı.

## Kendi aracını puanla

Doğru cevaplar `scoring/answer_key.json` dosyasında. Bu yüzden aracını başlatmadan önce iş klasörünü başka bir yere kopyala.

```
python scoring/score.py klasor/yolu            # içinde sonuc.json ve/veya kontrol.py olsun
python scoring/check_game.py oyun.html/yolu    # playwright gerekir
```

Mağaza verisi üretilmiştir, kişiler ve siparişler gerçek değildir. Araç adları sahiplerine aittir, bu resmî bir test değildir. Bir aracın adını taşıyan klasördeki dosyaları o araç yazdı.

Hazırlayan: [Nexusena](https://github.com/senanurcetin).
