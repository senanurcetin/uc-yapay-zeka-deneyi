"""İki kabinin çağrılarını birlikte paylaştıran çevrimiçi asansör denetleyicisi."""

_KAT = 12
_KAPASITE = 8
_KAPI = 4
_YOL = 2
_HAREKET = {1: "yukari", -1: "asagi", 0: "bekle"}

# Bir kat kümesinin k. biti, k. katı temsil eder.
_BIT = [1 << k for k in range(_KAT)]
_ALT = [b - 1 for b in _BIT]
_UST = [(1 << _KAT) - 2 * b for b in _BIT]

_isler = [("bekle", 0), ("bekle", 0)]
_inisler = [{}, {}]
_binen = [0, 0]  # giriş, diğer katlar
_son = -1
_plan = None


def _konum(i, kabin, simdi):
    """Önceki düğmelerden yükü, son komuttan kalan hareket süresini çıkar."""
    kat = kabin["kat"]
    sayi = _KAPASITE - kabin["bos_yer"]
    eski = _inisler[i]
    hedefler = kabin["hedefler"]
    kalan = sum(eski.get(k, 0) for k in hedefler)
    _binen[int(kat != 0)] += max(0, sayi - kalan)

    # Her basılı düğmeye en az bir kişi düşer. Aynı hedefe giden ek
    # yolcuları, önceki dağılıma ve girişe dönüş ağırlığına göre paylaştır.
    dagilim = {k: eski.get(k, 1) for k in hedefler}
    fark = sayi - sum(dagilim.values())
    if fark > 0 and 0 in dagilim:
        dagilim[0] += fark
    elif fark and dagilim:
        if fark < 0:
            oran = (sayi - len(dagilim)) / (sum(dagilim.values()) - len(dagilim))
            for k in dagilim:
                dagilim[k] = 1 + (dagilim[k] - 1) * oran
        else:
            for k in dagilim:
                dagilim[k] += fark / len(dagilim)
    _inisler[i] = dagilim

    hedef = 0
    inis = [0] * _KAT
    for k, adet in dagilim.items():
        inis[k] = adet
        hedef |= _BIT[k]

    islem, bitis = _isler[i]
    t = max(0, bitis - simdi)
    if t and islem == "kapi":
        # Rota kapı süresini ekleyecek. Geçen kısmı iki kez sayma.
        t -= _KAPI
        hedef |= _BIT[kat]
    elif t:
        kat += 1 if islem == "yukari" else -1
    return kat, t, inis, hedef


def _rota(kat, t, yolcular, hedef, cagri, talepler, yon):
    """Bir kabin için tahmini toplam yolcu süresini ve ilk işlemi bul."""
    inis = yolcular.copy()
    ilk = None
    maliyet = 0
    yuk = sum(inis)
    while hedef or cagri:
        burada = _BIT[kat]
        ileri = (hedef | cagri) & (_UST[kat] if yon > 0 else _ALT[kat])
        yukari, asagi, ust = talepler[kat]
        uygun = yukari if yon > 0 else asagi
        # Ters yön çağrısı dönüşe kalabilir. Kapı açılırsa iki yön de biner.
        if hedef & burada or (cagri & burada and (uygun or not ileri)):
            if ilk is None:
                ilk = "kapi"
            t += _KAPI
            maliyet += t * inis[kat]
            yuk -= inis[kat]
            inis[kat] = 0
            hedef &= ~burada
            if cagri & burada:
                cagri ^= burada
                yuk += yukari + asagi
                if yuk > _KAPASITE:
                    # Sığmayan yolcular için yaklaşık bir ek tur.
                    maliyet += 65 * (yuk - _KAPASITE)
                if yukari:
                    inis[ust] += yukari
                    hedef |= _BIT[ust]
                    t += 3 * (yukari - 1)  # olası ara duraklar
                if asagi:
                    inis[0] += asagi
                    hedef |= _BIT[0]
            continue
        if not ileri:
            yon = -yon
            continue
        if ilk is None:
            ilk = _HAREKET[yon]
        # Sıradaki durağa atla. Gerçek kabine yalnızca ilk komut verilir.
        yeni = (ileri & -ileri).bit_length() - 1 if yon > 0 else ileri.bit_length() - 1
        t += _YOL * abs(kat - yeni)
        kat = yeni

    # Kabinin yeni çağrılara erken dönebilmesine de küçük bir ağırlık ver.
    return maliyet + 0.55 * t, ilk


def _secenek(konum, cagri, talepler):
    kat, _, _, hedef = konum
    duraklar = hedef | cagri
    if not duraklar & _ALT[kat] and not cagri & _BIT[kat]:
        return _rota(*konum, cagri, talepler, 1)
    if not duraklar & _UST[kat] and not cagri & _BIT[kat]:
        return _rota(*konum, cagri, talepler, -1)
    a = _rota(*konum, cagri, talepler, 1)
    b = _rota(*konum, cagri, talepler, -1)
    return a if a[0] <= b[0] else b


def _planla(kabinler, cagrilar, simdi):
    x, y = [_konum(i, k, simdi) for i, k in enumerate(kabinler)]
    giris = (_binen[0] + 2) / (sum(_binen) + 5)
    talepler = [(0, 0, 0)] * _KAT
    serbest = 0
    sabit = [0, 0]

    # Altı çağrı katı en fazla 64 paylaşım demek. Birikme olursa eski
    # çağrılar ve kabinlerin ulaştığı katlar önce değerlendirilir.
    katlar = cagrilar.keys()
    if len(cagrilar) > 6:
        def oncelik(k):
            yas = max(v for v in cagrilar[k].values() if v is not None)
            return yas + 10 * (k in (x[0], y[0]))

        katlar = sorted(katlar, key=oncelik, reverse=True)[:6]

    for k in katlar:
        yu = cagrilar[k]["yukari"]
        asg = cagrilar[k]["asagi"]
        # İlk kişi kesin. Düğme basıldıktan sonra gelenleri tahmin et.
        hiz = giris / 7 if k == 0 else 0.006
        u = 0 if yu is None else 1 + (yu + _KAPI) * hiz
        a = 0 if asg is None else 1 + (asg + _KAPI) * 0.01
        # Yukarı grubunun beklenen en yüksek durağı. Binişten sonra
        # bu tahminin yerini kabindeki gerçek düğmeler alır.
        ust = round((_KAT - 1) - (_KAT - 2 - k) / (1 + u))
        talepler[k] = u, a, ust
        if k == x[0] and x[1] <= 0 and x[3] & _BIT[k]:
            sabit[0] |= _BIT[k]
        elif k == y[0] and y[1] <= 0 and y[3] & _BIT[k]:
            sabit[1] |= _BIT[k]
        else:
            serbest |= _BIT[k]

    # İlk kabine verilen her alt kümeyi ve diğer kabine kalanını dene.
    en_iyi = float("inf")
    maske = serbest
    while True:
        m, a = _secenek(x, sabit[0] | maske, talepler)
        n, b = _secenek(y, sabit[1] | (serbest ^ maske), talepler)
        if m + n < en_iyi:
            en_iyi = m + n
            kararlar = [a, b]
        if not maske:
            break
        maske = (maske - 1) & serbest

    ikisi_bos = kararlar == [None, None]
    for i, eylem in enumerate(kararlar):
        if eylem is None:
            kat = kabinler[i]["kat"]
            diger = kabinler[1 - i]["kat"]
            if ikisi_bos:
                alt_kabin = 0 if x[0] <= y[0] else 1
                park = 0 if i == alt_kabin else 7
            else:
                park = 0 if giris > 0.6 or (giris > 0.2 and diger > 3) else 7
            kararlar[i] = _HAREKET[(park > kat) - (park < kat)]
    return kararlar


def karar(asansor, durum):
    """Aynı saniyedeki iki çağrı için tek bir ortak plan kullan."""
    global _son, _plan
    simdi = durum["saniye"]
    if simdi < _son or (simdi == 0 and asansor == 0):
        _isler[:] = [("bekle", 0)] * 2
        _binen[:] = [0, 0]
        _inisler[:] = [{}, {}]
        _son = -1
    if simdi != _son:
        _plan = _planla(durum["asansorler"], durum["cagrilar"], simdi)
        _son = simdi

    eylem = _plan[asansor]
    kabin = durum["asansorler"][asansor]
    if eylem == "kapi" and not kabin["bos_yer"] and kabin["kat"] not in kabin["hedefler"]:
        fark = min((k - kabin["kat"] for k in kabin["hedefler"]), key=abs)
        eylem = "yukari" if fark > 0 else "asagi"
    _isler[asansor] = (eylem, simdi + {"kapi": _KAPI, "bekle": 0}.get(eylem, _YOL))
    return eylem
