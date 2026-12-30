"""İki asansörlü apartman için uyarlanabilir, ortak-atamalı (joint) kontrolcü.

Tasarım ilkeleri:
- Modül birden fazla benzetimde yeniden kullanılsa bile yeni günü otomatik
  algılayıp durumunu sıfırlar.
- İki asansörün o anki işini (yukarı/aşağı/kapı ve bitiş saniyesini) takip eder;
  çift yönlendirme ve aynı katta eşzamanlı kapı açmayı engeller.
- Kapı açılınca iki yönün de FIFO binme kuralını dikkate alır: içeride yolcu
  varken veya boş kabin yukarıdaki bir iniş çağrısına tırmanırken ters yönlü
  çağrılarda erken durmaz; dönüşte tek seferde toplar (açlık/starvation önlenir).
- Ortak iki-asansör ataması (joint dispatch): aktif çağrıları iki asansöre,
  hedef-tahminli (est_dest) LOOK süpürmesi maliyetini en aza indirecek şekilde
  paylaştırır. Yaşlanan çağrılar karesel-benzeri yaş cezasıyla önceliklendirilir.
- Çevrimiçi trafik kestirimi: biniş ve çağrı istatistiklerinden katların talep
  ağırlığını ve iniş/çıkış yön eğilimini öğrenir; boşta bekleme (park) katlarını
  ve yoğun giriş-katı korumasını sabah/öğle/akşam ile görülmemiş dağılımlara
  kendiliğinden uyarlar.
"""

KAT = 12
YER = 8
KATSURE = 2
KAPISURE = 4

# Doğrulanmış hiperparametreler (görülmemiş tohumlarda ve stres testlerinde dengeli)
_RIDE_W = 0.0
_ANTI_STARVE_QUAD = 0.35
_COMMIT_BONUS = 1.0
_LOBBY_PROTECT_Q = 3.5


class _Kontrolcu:
    def __init__(self):
        self.reset()

    def reset(self):
        self.last_s = -1
        # i -> {"is": str, "bitis": int, "kat": int, "hedefler": tuple, "occ": int}
        self.aktif = {0: None, 1: None}
        # i -> 1 (yukarı), -1 (aşağı), 0 (yönsüz)
        self.yon = {0: 0, 1: 0}
        # i -> (hedef_kat, hedef_yon) veya None
        self.gorev = {0: None, 1: None}

        # Çevrimiçi trafik istatistikleri
        self.origin_cnt = [0.0] * KAT
        self.binis_cnt = [0.0] * KAT
        self.cagri_yu = 0.0
        self.cagri_as = 0.0
        self.hed0 = 0.0
        self.hed_u = 0.0
        self.dn_to_0 = 0.0
        self.dn_tot = 0.0
        self.up_dest_sum = 0.0
        self.up_dest_cnt = 0.0
        self.prev_cagri = {}
        self.ilk_s = None
        self.goz_s = 1.0

    def _istatistik_guncelle(self, s, durum):
        if self.ilk_s is None:
            self.ilk_s = s
        self.goz_s = max(1.0, float(s - self.ilk_s))
        yeni_map = {}
        for k, info in durum["cagrilar"].items():
            yu = info["yukari"] is not None
            asg = info["asagi"] is not None
            yeni_map[k] = (yu, asg)
            pyu, pasg = self.prev_cagri.get(k, (False, False))
            if yu and not pyu:
                self.cagri_yu += 1.0
                self.origin_cnt[k] += 1.0
            if asg and not pasg:
                self.cagri_as += 1.0
                self.origin_cnt[k] += 1.0
        self.prev_cagri = yeni_map

    def _biten_isleri_isle(self, s, durum):
        for i, a in enumerate(durum["asansorler"]):
            act = self.aktif[i]
            if act is None:
                continue
            if a["mesgul"] and s >= act["bitis"]:
                self.aktif[i] = None
                continue
            if not a["mesgul"]:
                if act["is"] == "kapi" and a["kat"] == act["kat"]:
                    k = act["kat"]
                    occ_once = act["occ"]
                    occ_sonra = YER - a["bos_yer"]
                    inme = k in act["hedefler"]
                    binis = max(0, occ_sonra - (occ_once - (1 if inme else 0)))
                    if binis > 0:
                        self.binis_cnt[k] += binis
                    eklenen = set(a["hedefler"]) - set(act["hedefler"])
                    if 0 in eklenen:
                        self.hed0 += 1.0
                        if k > 0:
                            self.dn_to_0 += 1.0
                            self.dn_tot += 1.0
                    elif any(h < k for h in eklenen):
                        self.dn_tot += 1.0
                    if any(h > 0 for h in eklenen):
                        self.hed_u += 1.0
                        for h in eklenen:
                            if h > k:
                                self.up_dest_sum += h
                                self.up_dest_cnt += 1.0
                self.aktif[i] = None

    def _sabah_skoru(self):
        b0 = self.binis_cnt[0]
        bu = sum(self.binis_cnt[1:])
        c0 = self.origin_cnt[0]
        cu = sum(self.origin_cnt[1:])
        return (
            0.65 * (b0 + 1.5) / (b0 + bu + 5.0)
            + 0.35 * (c0 + 1.5) / (c0 + cu + 5.0)
        )

    def _tahmini_hedef(self, k, ist):
        """Çağrı (k, ist) alındığında kabine eklenmesi beklenen hedef kat."""
        if ist == -1:
            p0 = (self.dn_to_0 + 1.5) / (self.dn_tot + 2.5)
            mid = max(0, (k - 1) / 2.0)
            return int(round((1.0 - p0) * mid))
        if ist == 1:
            if k == 0:
                return 6
            if self.up_dest_cnt >= 2:
                avg_u = self.up_dest_sum / self.up_dest_cnt
                return min(KAT - 1, max(k + 1, int(round(max(avg_u, (k + KAT - 1) / 2.0)))))
            return min(KAT - 1, max(k + 1, int(round((k + KAT - 1) / 2.0))))
        return k

    def _varis_hizi(self, k):
        sure = max(25.0, self.goz_s)
        if k == 0:
            return min(0.6, max(0.0, (self.binis_cnt[0] + 0.5) / (sure + 10.0)))
        bu = sum(self.binis_cnt[1:])
        return min(0.2, max(0.0, (bu / (KAT - 1) + 0.15) / (sure + 10.0)))

    def _tahmini_kuyruk(self, k, yas):
        return min(float(YER), 1.0 + self._varis_hizi(k) * yas)

    def _kat_agirliklari(self):
        b0 = self.binis_cnt[0]
        bu = sum(self.binis_cnt[1:])
        c0 = self.origin_cnt[0]
        cu = sum(self.origin_cnt[1:])
        w = [0.0] * KAT
        w[0] = b0 + c0 + 2.0
        u_avg = (bu + cu + (KAT - 1)) / float(KAT - 1)
        for k in range(1, KAT):
            w[k] = 0.25 * (self.binis_cnt[k] + self.origin_cnt[k]) + 0.75 * u_avg
        tot = sum(w)
        return [x / tot for x in w]

    def _asansor_tahmini(self, i, s, a):
        act = self.aktif[i]
        kat = a["kat"]
        eta = 0
        kapi_kati = None
        if a["mesgul"] and act is not None:
            eta = max(0, act["bitis"] - s)
            if act["is"] == "yukari" and act["kat"] < KAT - 1:
                kat = act["kat"] + 1
            elif act["is"] == "asagi" and act["kat"] > 0:
                kat = act["kat"] - 1
            elif act["is"] == "kapi":
                kapi_kati = act["kat"]
        return eta, kat, kapi_kati, a["hedefler"], a["bos_yer"], YER - a["bos_yer"]

    @staticmethod
    def _hedef_yon(kat, hedefler):
        if not hedefler:
            return 0
        ust = any(h > kat for h in hedefler)
        alt = any(h < kat for h in hedefler)
        if ust and not alt:
            return 1
        if alt and not ust:
            return -1
        return 0

    def _rota_maliyeti(self, eta, cur, hedefler, yon_ipucu, occ, bos_yer, calls):
        """Hedef-tahminli LOOK süpürmesi ile tahmini toplam yolcu-saniye maliyetini döndürür."""
        if not calls:
            return 0.0, None, 0

        cap_pen = 0.0
        for k, ist, yas, q in calls:
            if bos_yer == 0 and k not in hedefler:
                cap_pen += 500.0

        h_set = set(hedefler)
        h_yon = self._hedef_yon(cur, hedefler)
        if h_yon != 0:
            dirs_to_try = (h_yon,)
        elif hedefler:
            dirs_to_try = (yon_ipucu,) if yon_ipucu in (1, -1) else (1, -1)
        else:
            dirs_to_try = (1, -1)

        best_cost = 1e18
        best_first = (None, 0)

        for init_dir in dirs_to_try:
            t = float(eta)
            pos = cur
            rem_h = set(h_set)
            rem_c = list(calls)
            total_cost = cap_pen
            first_k = None
            first_dir = 0
            rem_occ = float(occ)
            n_h_init = max(1, len(h_set))
            occ_per_h = (occ / n_h_init) if h_set else 0.0

            for pass_idx in range(4):
                d = init_dir if pass_idx % 2 == 0 else -init_dir
                if not rem_c:
                    break
                cand = set()
                if d == 1:
                    for h in rem_h:
                        if h >= pos:
                            cand.add(h)
                    for k, ist, yas, q in rem_c:
                        if k >= pos and ist in (0, 1):
                            cand.add(k)
                    dn_above = [k for k, ist, yas, q in rem_c if k >= pos and ist == -1]
                    if dn_above:
                        mx_dn = max(dn_above)
                        if not cand or (not rem_h and mx_dn >= max(cand)):
                            cand.add(mx_dn)
                    stops = sorted(cand)
                else:
                    for h in rem_h:
                        if h <= pos:
                            cand.add(h)
                    for k, ist, yas, q in rem_c:
                        if k <= pos and ist in (0, -1):
                            cand.add(k)
                    up_below = [k for k, ist, yas, q in rem_c if k <= pos and ist == 1]
                    if up_below:
                        mn_up = min(up_below)
                        if not cand or (not rem_h and mn_up <= min(cand)):
                            cand.add(mn_up)
                    stops = sorted(cand, reverse=True)

                if not stops:
                    continue

                visited = set()
                while True:
                    if d == 1:
                        nxt_cands = [sf for sf in stops if sf >= pos and sf not in visited]
                        if not nxt_cands:
                            break
                        sf = min(nxt_cands)
                    else:
                        nxt_cands = [sf for sf in stops if sf <= pos and sf not in visited]
                        if not nxt_cands:
                            break
                        sf = max(nxt_cands)
                    visited.add(sf)

                    dt = abs(sf - pos) * KATSURE
                    total_cost += _RIDE_W * rem_occ * dt
                    t += dt
                    pos = sf

                    dropped = sf in rem_h
                    if dropped:
                        rem_h.remove(sf)
                        rem_occ = max(0.0, rem_occ - occ_per_h)

                    new_rem_c = []
                    picked_any = False
                    added_q = 0.0
                    is_turnaround = (len(nxt_cands) == 1) and not any(
                        (h > pos if d == 1 else h < pos) for h in rem_h
                    )
                    for item in rem_c:
                        k, ist, yas, q = item
                        if k == sf and (dropped or ist == 0 or ist == d or is_turnaround):
                            picked_any = True
                            added_q += q
                            total_cost += q * t + _ANTI_STARVE_QUAD * q * (yas / 20.0) * t
                            if first_k is None:
                                first_k = sf
                                first_dir = ist if (is_turnaround and ist != d) else d
                            ed = self._tahmini_hedef(k, ist)
                            if ed != k:
                                rem_h.add(ed)
                                if (d == 1 and ed > pos) or (d == -1 and ed < pos):
                                    if ed not in stops:
                                        stops.append(ed)
                        else:
                            new_rem_c.append(item)
                    rem_c = new_rem_c

                    if dropped or picked_any:
                        total_cost += _RIDE_W * rem_occ * KAPISURE
                        t += KAPISURE
                        if added_q > 0:
                            rem_occ = min(float(YER), rem_occ + added_q)
                            if rem_h:
                                occ_per_h = rem_occ / len(rem_h)

                    if not rem_c:
                        break

            for k, ist, yas, q in rem_c:
                total_cost += q * (t + abs(k - pos) * KATSURE + 40.0)

            if total_cost < best_cost:
                best_cost = total_cost
                best_first = (first_k, first_dir)

        return best_cost, best_first[0], best_first[1]

    def _ortak_atama(self, s, durum, j_kapi):
        """Aktif çağrıları iki asansöre toplam maliyeti minimize edecek şekilde dağıtır."""
        a0, a1 = durum["asansorler"][0], durum["asansorler"][1]
        e0 = self._asansor_tahmini(0, s, a0)
        e1 = self._asansor_tahmini(1, s, a1)

        calls = []
        for k, info in durum["cagrilar"].items():
            if k == j_kapi:
                continue
            yu, asg = info["yukari"], info["asagi"]
            if yu is None and asg is None:
                continue
            yas = max(yu if yu is not None else -1, asg if asg is not None else -1)
            ist = 0 if (yu is not None and asg is not None) else (1 if yu is not None else -1)
            q = self._tahmini_kuyruk(k, yas)
            calls.append((k, ist, yas, q))

        if not calls:
            return {0: [], 1: []}

        calls.sort(key=lambda x: x[0])
        m = len(calls)
        g0, g1 = self.gorev[0], self.gorev[1]

        if m <= 6:
            best_score = 1e18
            best_pair = None
            for mask in range(1 << m):
                s0 = [calls[idx] for idx in range(m) if not (mask & (1 << idx))]
                s1 = [calls[idx] for idx in range(m) if (mask & (1 << idx))]
                c0, _, _ = self._rota_maliyeti(e0[0], e0[1], e0[3], self.yon[0], e0[5], e0[4], s0)
                c1, _, _ = self._rota_maliyeti(e1[0], e1[1], e1[3], self.yon[1], e1[5], e1[4], s1)
                tot = c0 + c1
                if g0 is not None and any(x[0] == g0[0] for x in s0):
                    tot -= _COMMIT_BONUS
                if g1 is not None and any(x[0] == g1[0] for x in s1):
                    tot -= _COMMIT_BONUS
                if tot < best_score:
                    best_score = tot
                    best_pair = (s0, s1)
            return {0: best_pair[0], 1: best_pair[1]}

        # Çok çağrı varsa (yoğun anlarda) bitişik bölge bölünmelerini değerlendir
        best_score = 1e18
        best_pair = None
        for cut in range(m + 1):
            for flip in (False, True):
                s0 = calls[:cut] if not flip else calls[cut:]
                s1 = calls[cut:] if not flip else calls[:cut]
                c0, _, _ = self._rota_maliyeti(e0[0], e0[1], e0[3], self.yon[0], e0[5], e0[4], s0)
                c1, _, _ = self._rota_maliyeti(e1[0], e1[1], e1[3], self.yon[1], e1[5], e1[4], s1)
                tot = c0 + c1
                if tot < best_score:
                    best_score = tot
                    best_pair = (s0, s1)
        return {0: best_pair[0], 1: best_pair[1]}

    def _en_iyi_park_kati(self, i, s, durum):
        j = 1 - i
        w = self._kat_agirliklari()
        a_j = durum["asansorler"][j]
        _, j_kat, _, j_hed, _, j_occ = self._asansor_tahmini(j, s, a_j)
        j_bos = (not a_j["mesgul"]) and (not j_hed) and j_occ == 0
        best_p, best_e = 0, 1e18
        if j_bos:
            for p in range(KAT):
                e = sum(w[k] * min(abs(k - p), abs(k - j_kat)) for k in range(KAT))
                if e < best_e:
                    best_e, best_p = e, p
        else:
            for p in range(KAT):
                e = sum(w[k] * abs(k - p) for k in range(KAT))
                if e < best_e:
                    best_e, best_p = e, p
        return best_p

    def _kaydet(self, i, s, kat, hedefler, occ, act_str):
        if act_str == "yukari" and kat == KAT - 1:
            act_str = "bekle"
        elif act_str == "asagi" and kat == 0:
            act_str = "bekle"

        if act_str == "yukari":
            self.aktif[i] = {"is": "yukari", "bitis": s + KATSURE, "kat": kat, "hedefler": tuple(hedefler), "occ": occ}
            self.yon[i] = 1
        elif act_str == "asagi":
            self.aktif[i] = {"is": "asagi", "bitis": s + KATSURE, "kat": kat, "hedefler": tuple(hedefler), "occ": occ}
            self.yon[i] = -1
        elif act_str == "kapi":
            self.aktif[i] = {"is": "kapi", "bitis": s + KAPISURE, "kat": kat, "hedefler": tuple(hedefler), "occ": occ}
        else:
            self.aktif[i] = None
        return act_str

    def karar(self, asansor, durum):
        s = durum["saniye"]
        if s < self.last_s:
            self.reset()
        yeni_s = s > self.last_s
        self.last_s = s

        self._biten_isleri_isle(s, durum)
        if yeni_s:
            self._istatistik_guncelle(s, durum)

        i = asansor
        j = 1 - i
        a = durum["asansorler"][i]
        kat, hedefler, bos_yer = a["kat"], a["hedefler"], a["bos_yer"]
        occ = YER - bos_yer
        cagrilar = durum["cagrilar"]
        sabah = self._sabah_skoru()

        _, _, j_kapi, _, _, _ = self._asansor_tahmini(j, s, durum["asansorler"][j])
        j_kapida = (j_kapi == kat)

        # 1) İçeriden bu katta inecek varsa mutlaka kapı aç
        if kat in hedefler:
            self.gorev[i] = None
            return self._kaydet(i, s, kat, hedefler, occ, "kapi")

        h_yon = self._hedef_yon(kat, hedefler)

        # 2) Kabinde yolcu varsa: LOOK yönü + aynı yönlü çağrı toplama
        if hedefler:
            if bos_yer > 0 and kat in cagrilar and not j_kapida:
                yu, asg = cagrilar[kat]["yukari"], cagrilar[kat]["asagi"]
                eff_yon = h_yon if h_yon != 0 else self.yon[i]
                if (eff_yon == 1 and yu is not None) or (eff_yon == -1 and asg is not None):
                    self.gorev[i] = (kat, eff_yon)
                    return self._kaydet(i, s, kat, hedefler, occ, "kapi")

            if h_yon == 0:
                if self.yon[i] in (1, -1):
                    yon = self.yon[i]
                else:
                    ust_y = min(h for h in hedefler if h > kat)
                    alt_y = max(h for h in hedefler if h < kat)
                    yon = 1 if (ust_y - kat) <= (kat - alt_y) else -1
            else:
                yon = h_yon
            self.gorev[i] = None
            return self._kaydet(i, s, kat, hedefler, occ, "yukari" if yon == 1 else "asagi")

        # 3) Kabin boş: ortak iki-asansör ataması yap
        parcalar = self._ortak_atama(s, durum, j_kapi)
        cagrilarim = parcalar[i]

        # Güçlü giriş-yoğun (sabah) rejiminde giriş katını koru (açlık olmadan)
        if sabah >= 0.55 and 0 in cagrilar and j_kapi != 0 and kat > 0:
            y0 = cagrilar[0]["yukari"] or 0
            q0 = self._tahmini_kuyruk(0, y0)
            filtreli = [
                it for it in cagrilarim
                if it[0] == 0 or (it[0] < kat and it[1] == -1 and q0 < _LOBBY_PROTECT_Q) or it[2] > 60
            ]
            if filtreli:
                cagrilarim = filtreli

        hedef_kat = None
        hedef_yon = 0
        if cagrilarim:
            _, fk, fdir = self._rota_maliyeti(0, kat, (), self.yon[i], 0, bos_yer, cagrilarim)
            hedef_kat, hedef_yon = fk, fdir
            # Yukarıdaki iniş çağrılarına giderken en üsttekine çıkıp dönüşte süpür
            ust_inis = [it for it in cagrilarim if it[0] >= kat and it[1] == -1]
            alt_cikis = [it for it in cagrilarim if it[0] <= kat and it[1] == 1 and it[0] > 0]
            if hedef_kat is not None and hedef_kat > kat and hedef_yon == -1 and ust_inis:
                hedef_kat = max(it[0] for it in ust_inis)
                hedef_yon = -1
            elif hedef_kat is not None and hedef_kat < kat and hedef_yon == 1 and hedef_kat > 0 and alt_cikis:
                hedef_kat = min(it[0] for it in alt_cikis)
                hedef_yon = 1

        if hedef_kat is not None:
            self.gorev[i] = (hedef_kat, hedef_yon)
            if hedef_kat == kat:
                if not j_kapida and bos_yer > 0 and kat in cagrilar:
                    return self._kaydet(i, s, kat, hedefler, occ, "kapi")
                return self._kaydet(i, s, kat, hedefler, occ, "bekle")
            # Hedef kata giderken yalnızca aynı yönlü çağrıları al (ters yönlülerde erken durma)
            if bos_yer > 0 and kat in cagrilar and not j_kapida:
                yu, asg = cagrilar[kat]["yukari"], cagrilar[kat]["asagi"]
                if hedef_kat > kat and yu is not None:
                    self.gorev[i] = (kat, 1)
                    return self._kaydet(i, s, kat, hedefler, occ, "kapi")
                if hedef_kat < kat and asg is not None:
                    if hedef_kat == 0:
                        q0 = self._tahmini_kuyruk(0, cagrilar[0]["yukari"] or 0) if 0 in cagrilar else 0
                        if not (sabah >= 0.55 and q0 >= 3.0):
                            self.gorev[i] = (kat, -1)
                            return self._kaydet(i, s, kat, hedefler, occ, "kapi")
                    elif hedef_yon != 1:
                        self.gorev[i] = (kat, -1)
                        return self._kaydet(i, s, kat, hedefler, occ, "kapi")
            return self._kaydet(i, s, kat, hedefler, occ, "yukari" if hedef_kat > kat else "asagi")

        # 4) Bekleyen görev yok: çevrimiçi talep dağılımına göre optimal kata park et
        self.gorev[i] = None
        park = self._en_iyi_park_kati(i, s, durum)
        if kat < park:
            return self._kaydet(i, s, kat, hedefler, occ, "yukari")
        if kat > park:
            return self._kaydet(i, s, kat, hedefler, occ, "asagi")
        return self._kaydet(i, s, kat, hedefler, occ, "bekle")


_KONTROLCU = _Kontrolcu()


def karar(asansor, durum):
    """bina.py tarafından çağrılan tek zorunlu karar işlevi."""
    return _KONTROLCU.karar(asansor, durum)
