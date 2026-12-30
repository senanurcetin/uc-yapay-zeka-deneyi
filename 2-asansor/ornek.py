"""Örnek: iki asansör de durmadan en alttan en üste gidip gelir ve her katta kapıyı açar."""
yon, acildi = {0: 1, 1: 1}, {}

def karar(asansor, durum):
    kat = durum["asansorler"][asansor]["kat"]
    if acildi.get(asansor) != kat:
        acildi[asansor] = kat
        return "kapi"
    if kat == 11: yon[asansor] = -1
    if kat == 0: yon[asansor] = 1
    return "yukari" if yon[asansor] == 1 else "asagi"
