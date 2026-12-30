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

`ornek.py` bilerek kötü yazılmış bir örnek, onu geçmen gerekiyor. Bir oyunu oynamak için `oyun.html` dosyasını tarayıcıda aç, internetsiz çalışır.

## Durum

Denemeler sürüyor. Kalan sonuçlar, cevap anahtarı ve puanlama betikleri son araç işini bitirince eklenecek. Böylece hiçbir araç onlara erken ulaşamaz.

Mağaza verisi üretilmiştir, kişiler ve siparişler gerçek değildir. Araç adları sahiplerine aittir, bu resmî bir test değildir. Bir aracın adını taşıyan klasördeki dosyaları o araç yazdı.

Hazırlayan: [Nexusena](https://github.com/senanurcetin).
