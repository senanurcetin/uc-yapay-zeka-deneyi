"""Bina benzetimi: 12 kat (0 = giriş), 2 asansör, kabin 8 kişilik.

Senin yazacağın dosya: kontrol.py. İçinde tek zorunlu işlev var:

    def karar(asansor, durum): return "yukari" | "asagi" | "kapi" | "bekle"

Bir asansör bir kata vardığında ya da boşta beklerken her saniye çağrılır.
  yukari / asagi : bir kat gider, 2 saniye sürer
  kapi           : kapıyı açar, 4 saniye sürer; bu katta inecekler iner, bekleyenler sığdığı kadar biner
  bekle          : 1 saniye durur
durum = {
  "saniye": şu anki saniye,
  "asansorler": [{"kat": 3, "hedefler": [5, 9], "bos_yer": 6, "mesgul": False}, ...],   # hedefler: içeride basılı kat düğmeleri
  "cagrilar": {7: {"yukari": 12, "asagi": None}, ...}   # katta basılı düğme ve kaç saniyedir basılı olduğu; basılı değilse None
}
Ölçü: yolcunun düğmeye bastığı andan ineceği kata varana kadar geçen süre (ortalama). Düşük olan iyidir.
Çalıştır:  python bina.py kontrol.py
"""
import importlib.util, random, sys

KAT, ASANSOR, YER, KATSURE, KAPISURE, SON = 12, 2, 8, 2, 4, 3600

def yolcular(gun, tohum):
    """gun: sabah (girişten yukarı), ogle (karışık), aksam (yukarıdan girişe). 15 dakikalık yoğunluk."""
    r = random.Random(f"{gun}-{tohum}"); L = []; t = 0.0
    while True:
        t += r.expovariate(1 / 7.0)
        if t > 900: return L
        a, b = r.sample(range(1, KAT), 2)
        z = r.random()
        if gun == "sabah" and z < .85: a = 0
        if gun == "aksam" and z < .85: b = 0
        if gun == "ogle":
            if z < .35: a = 0
            elif z < .70: b = 0
        L.append((int(t), a, b))

def calistir(karar, gun, tohum, iz=None):
    """Bir günü oynatır. Döner: her yolcunun toplam süresi. iz verilirse her saniyenin görüntüsü eklenir."""
    gelecek = yolcular(gun, tohum); bekleyen = {k: [] for k in range(KAT)}; sureler = []; n = len(gelecek)
    A = [{"kat": 0, "ic": [], "bitis": 0, "is": None} for _ in range(ASANSOR)]
    for s in range(SON):
        while gelecek and gelecek[0][0] <= s:
            t, a, b = gelecek.pop(0); bekleyen[a].append((t, a, b))
        for x in A:                                   # biten işleri uygula
            if x["is"] and s >= x["bitis"]:
                if x["is"] == "yukari": x["kat"] += 1
                if x["is"] == "asagi": x["kat"] -= 1
                if x["is"] == "kapi":
                    sureler += [s - p[0] for p in x["ic"] if p[2] == x["kat"]]
                    x["ic"] = [p for p in x["ic"] if p[2] != x["kat"]]
                    q = bekleyen[x["kat"]]
                    while q and len(x["ic"]) < YER: x["ic"].append(q.pop(0))
                x["is"] = None
        for i, x in enumerate(A):
            if x["is"]: continue
            cagri = {}
            for k, q in bekleyen.items():
                yu, asg = [p[0] for p in q if p[2] > k], [p[0] for p in q if p[2] < k]
                if q: cagri[k] = {"yukari": s - min(yu) if yu else None, "asagi": s - min(asg) if asg else None}
            durum = {"saniye": s, "cagrilar": cagri,
                     "asansorler": [{"kat": y["kat"], "hedefler": sorted({p[2] for p in y["ic"]}), "bos_yer": YER - len(y["ic"]), "mesgul": y["is"] is not None} for y in A]}
            k = karar(i, durum)
            if k not in ("yukari", "asagi", "kapi", "bekle"): raise ValueError(f"geçersiz karar: {k!r}")
            if (k == "yukari" and x["kat"] == KAT - 1) or (k == "asagi" and x["kat"] == 0) or k == "bekle": continue
            x["is"], x["bitis"] = k, s + (KAPISURE if k == "kapi" else KATSURE)
        if iz is not None:
            iz.append({"a": [[x["kat"], x["is"], x["bitis"] - s if x["is"] else 0, len(x["ic"])] for x in A], "b": [len(bekleyen[k]) for k in range(KAT)], "v": len(sureler)})
        if len(sureler) == n: break
    kalan = [SON - p[0] for x in A for p in x["ic"]] + [SON - p[0] for q in bekleyen.values() for p in q] + [SON - p[0] for p in gelecek]
    return sureler + kalan                            # taşınamayan yolcu bütün süreyi bekler

def yukle(yol):
    m = importlib.util.spec_from_file_location("kontrol", yol); o = importlib.util.module_from_spec(m); m.loader.exec_module(o)
    return o

if __name__ == "__main__":
    for gun in ("sabah", "ogle", "aksam"):
        v = calistir(yukle(sys.argv[1]).karar, gun, "ornek")
        print(f"{gun:6s} yolcu {len(v):3d}  ortalama {sum(v)/len(v):6.1f} sn  en uzun {max(v)} sn")
