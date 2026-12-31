"""İki asansörün kontrolü: kısa vadeli benzetimle ileriye bakan denetleyici.

Her karar anında:
  1. Görünen bilgiden (basılı düğmeler, kabindeki hedefler, boş yer) kimlerin nereye gittiği tahmin edilir.
     Günün türü (sabah / öğle / akşam) söylenmez; basılan düğmelerden olasılık olarak çıkarılır.
  2. Basit bir kural bir durak önerir: süreye oranla en çok yolcuya yarayan kat.
  3. Diğer duraklar ve iki duraklı planlar, olası yolcular ve yeni gelenlerle oynatılan
     kısa geleceklerde bu öneriyle karşılaştırılır. Biri belirgin biçimde iyiyse o seçilir.
Plan, yeni bir bilgi geldiğinde (düğme, öbür asansörün işi) her katta yeniden gözden geçirilir.

Rastgelelik sabit tohumludur: aynı gün her zaman aynı sonucu verir.
"""
import random
from math import exp, log

KAT, YER, KATSURE, KAPISURE = 12, 8, 2, 4
ARALIK = 7.0          # yeni yolcular arası ortalama saniye
YOGUNLUK_SONU = 900   # bundan sonra yeni yolcu beklenmez

UFUK = 15             # benzetimde kaç saniyelik yeni yolcu hesaba katılır
TURLAR = (10, 14, 24) # her elemede oynatılan gelecek sayısı (artarsa az daha iyi, çok daha yavaş)
BINIS = 0.75          # basit kuralda bekleyen yolcunun, inecek yolcuya göre ağırlığı
SABIT = 2.0           # basit kuralda durağın sabit süresi
ELE, GUVEN = 1.0, 1.5 # adayı bırakmak / öneriyi değiştirmek için gereken belirginlik (standart hata)
PARK = ([0, 0], [0, 6], [4, 8])   # iş yokken bekleme katları: sabah, öğle, akşam
SONSUZ = 10 ** 9


# ---------------------------------------------------------------- yolcu tahmini
def _gun_tablolari():
    """Her gün türü için P(biniş katı, iniş katı). Az bir pay da her çifte dağıtılır ki alışılmadık gün şaşırtmasın."""
    ust = range(1, KAT)
    tablolar = []
    for giristen, girise in ((.85, 0.), (.35, .35), (0., .85)):
        t = [[.03 / (KAT * (KAT - 1)) if a != b else 0. for b in range(KAT)] for a in range(KAT)]
        for a in ust:
            t[0][a] += .97 * giristen / 11
            t[a][0] += .97 * girise / 11
            for b in ust:
                if a != b:
                    t[a][b] += .97 * (1 - giristen - girise) / 110
        tablolar.append(t)
    return tablolar


GUNLER = _gun_tablolari()
CIFTLER = [(a, b) for a in range(KAT) for b in range(KAT) if a != b]


class Tahmin:
    """Günün türüne dair inanç ve ondan türeyen dağılımlar."""

    def __init__(self):
        self.puan = [0.0, 0.0, 0.0]
        self.guncelle()

    def gor(self, olasiliklar):
        self.puan = [p + log(o) for p, o in zip(self.puan, olasiliklar)]
        en = max(self.puan)
        self.puan = [max(p - en, -8.0) for p in self.puan]
        self.guncelle()

    def guncelle(self):
        w = [exp(p) for p in self.puan]
        top = sum(w)
        w = self.agirlik = [x / top for x in w]
        t = self.t = [[sum(w[g] * GUNLER[g][a][b] for g in range(3)) for b in range(KAT)] for a in range(KAT)]
        birikim, s = [], 0.0
        for a, b in CIFTLER:
            s += t[a][b]
            birikim.append(s)
        self.birikim = birikim
        self.inis = [sum(t[a][b] for a in range(KAT)) for b in range(KAT)]
        self.yon = {}
        for a in range(KAT):
            for ad, katlar in (("yukari", range(a + 1, KAT)), ("asagi", range(0, a))):
                if katlar:
                    p = [t[a][b] for b in katlar]
                    self.yon[a, ad] = (list(katlar), p, sum(p))


# ---------------------------------------------------------------- kısa benzetim
TERS = [[1.0 / (KATSURE * abs(f - y) + SABIT) for f in range(KAT)] for y in range(KAT)]


def _oyna(yer, ic, yuk, biter, hedef, bekleyen, gelen, kalan, park, ben=0, sonra=-1):
    """Verilen durumdan, bilinen herkes inene kadar oynatır; iniş anlarının toplamını döner.

    hedef[i] >= 0: i, biter[i] anında o katta kapısını açmış olacak. -1: o anda yeni karar verecek.
    sonra >= 0: ben numaralı asansörün ilk duraktan sonra gideceği durak. Gerisini basit kural seçer.
    """
    toplam, g, ng = 0, 0, len(gelen)
    sonraki = gelen[0][0] if ng else SONSUZ
    bosta = [-1, -1]                    # boştaysa ne zamandan beri
    while True:
        i = 0 if biter[0] <= biter[1] else 1
        t = biter[i]
        while sonraki <= t:
            _, a, b = gelen[g]
            bekleyen[a].append(b)
            g += 1
            sonraki = gelen[g][0] if g < ng else SONSUZ
        k = hedef[i]
        benim = ic[i]
        y = yer[i]
        if k >= 0:
            yer[i] = y = k
            n = benim[k]
            if n:
                toplam += n * t
                kalan -= n
                if not kalan:
                    return toplam
                yuk[i] -= n
                benim[k] = 0
            q = bekleyen[k]
            if q:
                al = YER - yuk[i]
                if len(q) <= al:
                    for b in q:
                        benim[b] += 1
                    yuk[i] += len(q)
                    bekleyen[k] = []
                else:
                    for b in q[:al]:
                        benim[b] += 1
                    yuk[i] = YER
                    bekleyen[k] = q[al:]
            hedef[i] = -1
        elif bosta[i] >= 0:             # boşta park yerine doğru süzülüyordu
            adim = (t - bosta[i] + 1) // KATSURE
            y += max(-adim, min(adim, park[i] - y))
            yer[i] = y
            bosta[i] = -1
        en, sec, f = 0.0, -1, 0
        o = hedef[1 - i]
        if sonra >= 0 and i == ben:     # denenen planın ikinci durağı
            if benim[sonra] or bekleyen[sonra]:
                sec = sonra
            sonra = -1
        if sec >= 0:
            pass
        elif yuk[i] < YER:
            for n, q, c in zip(benim, bekleyen, TERS[y]):
                if q:
                    if f != o:
                        n += BINIS * len(q)
                    p = n * c
                    if p > en:
                        en, sec = p, f
                elif n:
                    p = n * c
                    if p > en:
                        en, sec = p, f
                f += 1
        else:
            for n, c in zip(benim, TERS[y]):
                if n and n * c > en:
                    en, sec = n * c, f
                f += 1
        if sec >= 0:
            hedef[i] = sec
            biter[i] = t + KATSURE * abs(sec - y) + KAPISURE
        else:
            bosta[i] = t
            s = sonraki
            if o >= 0 and biter[1 - i] < s:
                s = biter[1 - i]
            biter[i] = s if s > t else t + 1


# ---------------------------------------------------------------- denetleyici
class Kontrol:
    def __init__(self):
        self.r = random.Random(12345)
        self.tahmin = Tahmin()
        self.son = -1
        self.basilan = {}                                  # (kat, yön) -> basılma anı
        self.eylem = [None, None]
        self.bitis = [0, 0]
        self.plan = [-1, -1]
        self.bilgi = [None, None]
        self.onceki = [set(), set()]

    def gozle(self, i, d):
        s = d["saniye"]
        yeni = {}
        for k, c in d["cagrilar"].items():
            for ad in ("yukari", "asagi"):
                if c[ad] is not None:
                    an = yeni[k, ad] = s - c[ad]
                    if self.basilan.get((k, ad)) != an:
                        self.tahmin.gor([sum(g[k][b] for b in (range(k + 1, KAT) if ad == "yukari" else range(k))) for g in GUNLER])
        self.basilan = yeni
        x = d["asansorler"][i]
        ic = set(x["hedefler"])
        if self.eylem[i] == "kapi":
            k = x["kat"]
            for b in ic - self.onceki[i]:
                self.tahmin.gor([g[k][b] / sum(g[k][c] for c in (range(k + 1, KAT) if b > k else range(k))) for g in GUNLER])
        self.onceki[i] = ic
        self.eylem[i] = None

    def ornekle(self, d):
        """Görünen duruma uyan rastgele bir gerçek durum ve gelecek üretir."""
        r, T, s = self.r, self.tahmin, d["saniye"]
        ic, yuk = [], []
        for x in d["asansorler"]:
            c = [0] * KAT
            h = x["hedefler"]
            for f in h:
                c[f] = 1
            n = YER - x["bos_yer"]
            if n > len(h):
                for f in r.choices(h, [T.inis[f] for f in h], k=n - len(h)):
                    c[f] += 1
            ic.append(c)
            yuk.append(n)
        bek = [[] for _ in range(KAT)]
        for k, c in d["cagrilar"].items():
            for ad in ("yukari", "asagi"):
                yas = c[ad]
                if yas is None:
                    continue
                katlar, p, top = T.yon[k, ad]
                n, u = 1, r.expovariate(1.0)
                while u < top * yas / ARALIK:              # ilk basandan sonra aynı yöne gelenler
                    n += 1
                    u += r.expovariate(1.0)
                bek[k] += r.choices(katlar, p, k=n)
            if len(bek[k]) > YER:
                r.shuffle(bek[k])
        gelen, t = [], float(s)
        son = min(s + UFUK, YOGUNLUK_SONU)
        while True:
            t += r.expovariate(1 / ARALIK)
            if t > son:
                break
            a, b = r.choices(CIFTLER, cum_weights=T.birikim)[0]
            gelen.append((int(t) + 1, a, b))
        return ic, yuk, bek, gelen, sum(yuk) + sum(map(len, bek)) + len(gelen)

    def karar(self, i, d):
        s = d["saniye"]
        self.gozle(i, d)
        A = d["asansorler"]
        o = 1 - i
        yer, dolu = A[i]["kat"], YER - A[i]["bos_yer"]
        cagri = d["cagrilar"]
        park = PARK[max(range(3), key=self.tahmin.agirlik.__getitem__)]

        # öbür asansör: sürmekte olan işi ve bilinen planı
        if A[o]["mesgul"]:
            if self.eylem[o] == "kapi":
                o_hedef, o_yer, o_biter = A[o]["kat"], A[o]["kat"], self.bitis[o]
            else:
                o_yer = A[o]["kat"] + (1 if self.eylem[o] == "yukari" else -1)
                o_biter = self.bitis[o]
                p = self.plan[o]
                if p >= 0 and (p in A[o]["hedefler"] or p in cagri):
                    o_hedef = p
                    o_biter += KATSURE * abs(p - o_yer) + KAPISURE
                else:
                    o_hedef = -1
        else:
            o_hedef, o_yer, o_biter = -1, A[o]["kat"], s

        # yolda ve yeni bir bilgi yoksa plana devam
        bilgi = (tuple(sorted(self.basilan.items())), self.plan[o], A[o]["hedefler"], A[o]["bos_yer"], self.eylem[o] == "kapi")
        p = self.plan[i]
        if p >= 0 and p != yer and bilgi == self.bilgi[i]:
            return self.yap(i, s, "yukari" if p > yer else "asagi")
        self.bilgi[i] = bilgi

        # adaylar: (durak, kapı açılacak mı[, sonraki durak]). İlki basit kuralın seçimi.
        n = len(A[i]["hedefler"])
        en, ilk, aday = 0.0, None, []
        for f in range(KAT):
            w = dolu / n if f in A[i]["hedefler"] else 0.0
            if f in cagri and A[i]["bos_yer"]:
                aday.append((f, True))
                if f != o_hedef:
                    for ad, yas in cagri[f].items():
                        if yas is not None:
                            w += BINIS * (1 + yas * self.tahmin.yon[f, ad][2] / ARALIK)
            elif w:
                aday.append((f, True))
            if w * TERS[yer][f] > en:
                en, ilk = w * TERS[yer][f], (f, True)
        if not dolu:
            p = park[i]
            bos = (p, False)
            aday.append(bos)
            if ilk is None:
                ilk = bos
        dur = [a[0] for a in aday if a[1]]
        aday += [(f, True, g) for f in dur for g in dur if f != g]     # iki duraklı planlar

        fark = {a: [0.0, 0.0] for a in aday if a != ilk}  # basit seçime göre fark: toplam, kareler toplamı
        for adet in TURLAR:
            if not fark:
                break
            for _ in range(adet):
                ic, yuk, bek, gelen, kalan = self.ornekle(d)
                if not kalan:
                    continue
                sonuc = []
                for a in [ilk, *fark]:
                    f, kapi = a[:2]
                    y, h, b, pk = [0, 0], [-1, -1], [0, 0], list(park)
                    y[o], h[o], b[o] = o_yer, o_hedef, o_biter
                    y[i] = yer
                    if kapi and f == o_hedef and f not in A[o]["hedefler"] and self.eylem[o] != "kapi":
                        # öbürünün gittiği çağrıyı ben alırsam o yeniden seçsin
                        h[o], b[o] = -1, max(self.bitis[o], s)
                    if kapi:
                        h[i], b[i] = f, s + KATSURE * abs(f - yer) + KAPISURE
                    else:                                  # park: bir adım at, sonra yeniden bak
                        y[i] = yer + (f > yer) - (f < yer)
                        b[i] = s + (KATSURE if f != yer else 1)
                    sonuc.append(_oyna(y, [ic[0][:], ic[1][:]], yuk[:], b, h, [q[:] for q in bek], gelen, kalan, pk, i, a[2] if len(a) > 2 else -1))
                for v, x in zip(fark.values(), sonuc[1:]):
                    x -= sonuc[0]
                    v[0] += x
                    v[1] += x * x
            # umutsuz adayları ele
            fark = {a: v for a, v in fark.items() if v[0] < ELE * (v[1] + 1.0) ** .5}
        secim, en = ilk, 0.0
        for a, v in fark.items():
            if v[0] < -GUVEN * (v[1] + 1.0) ** .5 and v[0] < en:
                en, secim = v[0], a
        f, kapi = secim[:2]
        self.plan[i] = f if kapi else -1
        if f == yer:
            k = "kapi" if kapi else "bekle"
        else:
            k = "yukari" if f > yer else "asagi"
        return self.yap(i, s, k)

    def yap(self, i, s, k):
        if k != "bekle":
            self.eylem[i] = k
            self.bitis[i] = s + (KAPISURE if k == "kapi" else KATSURE)
        return k


_k = None


def karar(asansor, durum):
    global _k
    if _k is None or durum["saniye"] < _k.son:             # yeni gün
        _k = Kontrol()
    _k.son = durum["saniye"]
    return _k.karar(asansor, durum)
