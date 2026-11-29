#!/usr/bin/env python3
"""BIST hisse puanlama v3.3.1. Kullanım: python3 puanla.py girdi.json

Girdi: tek şirket için bir JSON nesnesi ya da nesnelerden oluşan bir liste.
Bilinmeyen değerler null bırakılır; betik eksik ağırlığı kendisi hesaplar.
"""
import json
import sys
from decimal import Decimal, ROUND_HALF_UP

BANT = [(0.6, 1.0), (0.8, 0.8), (1.0, 0.6), (1.2, 0.4), (1.5, 0.2)]

# Tarihsel medyana girecek yıllar için sınırlar (3.4): kârın ya da FAVÖK'ün neredeyse sıfır olduğu
# yıllar çarpanı uçurur ve bugünü olduğundan ucuz gösterir; bu yıllar zarar yılları gibi dışarıda kalır.
TARIHSEL_UST = {"fk": 50.0, "fd_favok": 30.0, "pddd": None}
MIN_TARIHSEL_YIL = 2
ETIKET = {"fk": "F/K", "fd_favok": "FD/FAVÖK", "pddd": "PD/DD"}
EKSIK_ORAN = 0.25  # eksik kalemler puan evreninin bu oranını aşarsa "Yetersiz veri"
MIN_SEKTOR_SIRKET = 8   # 3.5: daha az rakip varsa sektör kıyası yapılmaz
MIN_SEKTOR_KARLI = 5    # 3.6: kâr eden rakip sayısı bundan azsa ROE sektör kıyası yapılmaz
DUSUK_HALKA_ACIKLIK = 15.0
MIN_SEKTOR_ORNEK = 5    # 3.5: bir çarpanın sektör medyanına giren değer bundan azsa o sektör kalemi hariç
KAYNAK_SAPMA = 0.30     # 3.4: Fintables değeri kendi hesaptan bundan fazla saparsa sektör kıyası tanım farkı yüzünden hariç


def medyan(a):
    a = sorted(a)
    n = len(a)
    if not n:
        return None
    return a[(n - 1) // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2


def oran_yuzde(deger, medyan_):
    """Düşük oran iyidir. Üst sınır dahil: 0,6 < x <= 0,8 -> %80."""
    if deger is None or medyan_ is None or medyan_ <= 0:
        return None
    if deger <= 0:  # zarar veya negatif FAVÖK: çarpan anlamsız
        return 0.0
    r = deger / medyan_
    for lim, p in BANT:
        if r <= lim:
            return p
    return 0.0


def esik_yuzde(x, esikler):
    """Yüksek değer iyidir. Alt sınır dahil. esikler: [(alt_sinir, yuzde), ...] azalan."""
    if x is None:
        return None
    for lim, p in esikler:
        if x >= lim:
            return p
    return 0.0


ROE_MUTLAK = [(30, 1.0), (20, 0.8), (15, 0.6), (10, 0.4), (5, 0.2)]
ROE_GORELI = [(1.5, 1.0), (1.2, 0.8), (1.0, 0.6), (0.8, 0.4), (0.5, 0.2)]
SNA_VERIM = [(10, 1.0), (7, 0.8), (5, 0.6), (3, 0.4), (0, 0.2)]
PIOTROSKI = {9: 1.0, 8: 1.0, 7: 0.8, 6: 0.6, 5: 0.4, 4: 0.2}
SNA_ISTIKRAR = {3: 1.0, 2: 0.6, 1: 0.2, 0: 0.0}
KAR_ISTIKRAR = {5: 1.0, 4: 0.67, 3: 0.33}
TEMETTU = {5: 1.0, 4: 0.75, 3: 0.5, 2: 0.25, 1: 0.25, 0: 0.0}


def nb_favok_yuzde(d):
    if d.get("net_nakit"):
        return 1.0
    if d.get("favok_negatif"):
        return 0.0
    x = d.get("net_borc_favok")
    if x is None:
        return None
    if x <= 0:
        return 1.0
    for lim, p in [(1, 0.8), (2, 0.6), (3, 0.4), (4, 0.2)]:
        if x < lim:
            return p
    return 0.0


SINIR_PAYI = 0.05  # eşiğe %5'ten yakın kalemler raporda "sınırda" diye işaretlenir


def sinir_notu(ad, maks, x, esikler, fn):
    """x bir eşiğe %5'ten yakınsa, eşiğin öbür yanında kalemin kaç puan alacağını söyleyen not.
    Puanı değiştirmez; yalnızca okumayı kolaylaştırır."""
    if x is None:
        return None
    for t in esikler:
        if t and abs(x - t) <= SINIR_PAYI * abs(t):
            alt, ust = fn(t * (1 - 1e-6)), fn(t * (1 + 1e-6))
            simdi = fn(x)
            diger = ust if simdi == alt else alt
            if diger == simdi:
                continue
            return ((f"Sınırda kalem: {ad} = {x:.2f}, eşik {t:g} (%{abs(x - t) / abs(t) * 100:.1f} uzakta). "
                     f"Eşiğin öbür yanında {maks * simdi:.1f} yerine {maks * diger:.1f} puan alırdı."),
                    maks * (diger - simdi))
    return None


def tarihsel_medyan(d, alan, notlar, haric):
    """*_tarihsel_degerler verilmişse uç yılları ayıklayıp medyanı hesaplar (3.4).
    Verilmemişse *_tarihsel_medyan alanını olduğu gibi kullanır."""
    degerler = d.get(f"{alan}_tarihsel_degerler")
    if degerler is None:
        return d.get(f"{alan}_tarihsel_medyan")
    ust = TARIHSEL_UST[alan]
    gecerli = [v for v in degerler if v is not None and v > 0 and (ust is None or v <= ust)]
    atilan = [v for v in degerler if v is not None and v not in gecerli]
    if atilan:
        notlar.append(f"Bilgi: {ETIKET[alan]} tarihsel medyanından uç değerler çıkarıldı: "
                      + ", ".join(f"{v:g}" for v in atilan)
                      + (f" (sınır {ust:g}; kâr veya FAVÖK neredeyse sıfır/negatif)" if ust else " (negatif)") + ".")
    if len(gecerli) < MIN_TARIHSEL_YIL:
        haric[f"{alan}_tarihsel"] = f"geçerli yıl {len(gecerli)} (< {MIN_TARIHSEL_YIL})"
        return None
    return medyan(gecerli)


def puanla(d):
    notlar = []
    sinirlar = []
    finansal = bool(d.get("finansal"))
    haric = dict(d.get("haric") or {})  # kalem anahtarı -> neden; hariç kalemler eksik sayılmaz
    kalemler = []  # (grup, ad, maks, yuzde_or_None, finansalda_haric, anahtar)

    # Sektör büyüklüğü (3.5): az rakipli sektörde medyan tek bir uç değerle oynar.
    ss = d.get("sektor_sirket_sayisi")
    kucuk_sektor = ss is not None and ss < MIN_SEKTOR_SIRKET
    if kucuk_sektor:
        for a in ("fk_sektor", "fd_favok_sektor", "pddd_sektor"):
            haric.setdefault(a, f"sektörde {ss} rakip (< {MIN_SEKTOR_SIRKET})")
        notlar.append(f"Bilgi: Sektörde yalnızca {ss} rakip var (< {MIN_SEKTOR_SIRKET}); sektör kıyasları yapılmadı, "
                      "kalan puan ölçeklendi.")
    # Çarpan başına örnek sayısı (3.5): medyana giren değer azsa medyan bir iki şirketle oynar.
    for alan in ("fk", "fd_favok", "pddd"):
        n = d.get(f"{alan}_sektor_n")
        if n is None and alan == "fk":
            n = d.get("sektor_karli_sayisi")
        if n is not None and n < MIN_SEKTOR_ORNEK:
            haric.setdefault(f"{alan}_sektor", f"medyana giren {n} değer (< {MIN_SEKTOR_ORNEK})")
    # Tanım farkı (3.4, 3.8): sektör kıyasındaki Fintables değeri kendi hesaptan çok saparsa iki kaynak aynı şeyi ölçmüyor.
    for alan in ("fk", "fd_favok", "pddd"):
        kendi = d.get(f"{alan}_tarihsel_guncel") or d.get(alan)
        ft = d.get(f"{alan}_sektor_guncel")
        if kendi and ft and kendi > 0 and ft > 0 and abs(ft / kendi - 1) > KAYNAK_SAPMA and f"{alan}_sektor" not in haric                 and not (alan == "fd_favok" and (d.get("azinlik_payi_orani") or 0) > 0.2):  # 3.16: fark beklenir
            haric[f"{alan}_sektor"] = "tanım farkı"
            notlar.append(f"UYARI: {ETIKET[alan]} tanım farkı. Kendi hesap {kendi:g}, Fintables {ft:g} (%{abs(ft / kendi - 1) * 100:.0f} sapma); "
                          "sektör kıyası yapılmadı (3.4). Nedeni çoğunlukla FAVÖK tanımı (ör. diğer faaliyet gelir/giderleri), azınlık payı veya dönem farkı.")

    # Faaliyet zararı (3.13): kârın tamamı faaliyet dışıysa kâra dayalı çarpanlar ucuzluk göstermez.
    fko_ = d.get("faaliyet_kari_orani")
    fz = (not finansal) and fko_ is not None and fko_ <= 0

    # Değerleme 35. Aynı kaynak ilkesi: tarihsel ve sektör kıyası için güncel değer,
    # kıyas medyanıyla aynı kaynaktan/tanımdan gelmeli.
    def g(alan, tur):
        v = d.get(f"{alan}_{tur}_guncel")
        return d.get(alan) if v is None else v
    med_t = {a: tarihsel_medyan(d, a, notlar, haric) for a in ("fk", "fd_favok", "pddd")}
    tanim = [("F/K – tarihsel", 6, "fk", "tarihsel"), ("F/K – sektör", 6, "fk", "sektor"),
             ("FD/FAVÖK – tarihsel", 6, "fd_favok", "tarihsel"), ("FD/FAVÖK – sektör", 6, "fd_favok", "sektor"),
             ("PD/DD – tarihsel", 5.5, "pddd", "tarihsel"), ("PD/DD – sektör", 5.5, "pddd", "sektor")]
    for ad, maks, alan, tur in tanim:
        v = g(alan, tur)
        m = med_t[alan] if tur == "tarihsel" else d.get(f"{alan}_sektor_medyan")
        anahtar = f"{alan}_{tur}"
        y_ = 0.0 if (fz and alan == "fk") else oran_yuzde(v, m)
        kalemler.append(("Değerleme", ad, maks, y_, alan == "fd_favok", anahtar))
        if fz and alan == "fk":
            continue
        if anahtar not in haric and v is not None and m and m > 0 and v > 0 and not (finansal and alan == "fd_favok"):
            sinirlar.append(sinir_notu(ad, maks, v / m, [lim for lim, _ in BANT], lambda r: oran_yuzde(r, 1.0)))

    # Kârlılık ve kalite 30
    roe = d.get("roe")
    med = d.get("roe_sektor_medyan")
    karli = d.get("sektor_karli_sayisi")
    zarar_orani = d.get("sektor_zarar_orani")
    if karli is None and zarar_orani is not None and ss is not None:
        karli = round(ss * (1 - zarar_orani))
    sektorsuz = (med is None or med <= 0 or kucuk_sektor or (karli is not None and karli < MIN_SEKTOR_KARLI))
    if roe is None:
        kalemler.append(("Kârlılık", "ROE", 15, None, False, "roe"))
    elif roe < 0 or fz:
        kalemler.append(("Kârlılık", "ROE", 15, 0.0, False, "roe"))
        if fz:
            notlar.append("UYARI: Faaliyet zararı. Son 12 ay faaliyet kârı sıfır veya negatif; F/K kalemleri ve ROE 0 puan aldı, "
                          "bant en fazla 'İzle' (3.13).")
    elif sektorsuz:
        neden = ("sektör küçük" if kucuk_sektor else
                 f"kâr eden rakip {karli} (< {MIN_SEKTOR_KARLI})" if karli is not None and karli < MIN_SEKTOR_KARLI
                 else "sektör medyanı yok veya ≤ 0")
        notlar.append(f"ROE: sektör kıyası yapılmadı ({neden}); mutlak puan 2 ile çarpıldı.")
        kalemler.append(("Kârlılık", "ROE (mutlak ×2)", 15, esik_yuzde(roe, ROE_MUTLAK), False, "roe"))
        sinirlar.append(sinir_notu("ROE (mutlak ×2)", 15, roe, [lim for lim, _ in ROE_MUTLAK], lambda v: esik_yuzde(v, ROE_MUTLAK)))
    else:
        kalemler.append(("Kârlılık", "ROE – mutlak", 7.5, esik_yuzde(roe, ROE_MUTLAK), False, "roe"))
        kalemler.append(("Kârlılık", "ROE – sektöre göre", 7.5, esik_yuzde(roe / med, ROE_GORELI), False, "roe_sektor"))
        sinirlar.append(sinir_notu("ROE – mutlak", 7.5, roe, [lim for lim, _ in ROE_MUTLAK], lambda v: esik_yuzde(v, ROE_MUTLAK)))
        sinirlar.append(sinir_notu("ROE – sektöre göre (oran)", 7.5, roe / med, [lim for lim, _ in ROE_GORELI], lambda v: esik_yuzde(v, ROE_GORELI)))
    f = d.get("piotroski")
    kalemler.append(("Kârlılık", "Piotroski F-Skoru", 15, None if f is None else PIOTROSKI.get(int(f), 0.0), True, "piotroski"))

    # Nakit ve bilanço 25
    sv = d.get("sna_verimi")
    kalemler.append(("Nakit/Bilanço", "SNA verimi", 8, esik_yuzde(sv, SNA_VERIM) if sv is None or sv >= 0 else 0.0, True, "sna"))
    py = d.get("sna_pozitif_yil")
    kalemler.append(("Nakit/Bilanço", "SNA istikrarı", 5, None if py is None else SNA_ISTIKRAR.get(int(py), 0.0), True, "sna_istikrar"))
    kalemler.append(("Nakit/Bilanço", "Net borç/FAVÖK", 12, nb_favok_yuzde(d), True, "nb_favok"))
    if not finansal:
        if sv is not None and sv > 0:
            sinirlar.append(sinir_notu("SNA verimi (%)", 8, sv, [10, 7, 5, 3], lambda v: esik_yuzde(v, SNA_VERIM)))
        nb = d.get("net_borc_favok")
        if nb is not None and nb > 0 and not d.get("net_nakit") and not d.get("favok_negatif"):
            sinirlar.append(sinir_notu("Net borç/FAVÖK", 12, nb, [1, 2, 3, 4], lambda v: nb_favok_yuzde({"net_borc_favok": v})))
        kov = d.get("sna_kira_oncesi_verimi")
        if kov is not None and sv is not None and abs(kov - sv) >= 1:
            notlar.append(f"Bilgi: Kira anapara ödemeleri düşülmeden SNA verimi %{kov:.1f} olurdu; puan kira sonrası "
                          f"%{sv:.1f} ile verildi (adım 4).")
        bv = d.get("sna_bakim_verimi")
        if bv is not None:
            notlar.append(f"Bilgi: Bakım yatırımı amortismana eşit sayılırsa (büyüme yatırımı hariç) SNA verimi yaklaşık %{bv:.1f}. Puana girmez.")

    # İstikrar 10
    ky = d.get("karli_yil_5")
    kalemler.append(("İstikrar", "Kâr istikrarı", 6, None if ky is None else KAR_ISTIKRAR.get(int(ky), 0.0), False, "kar_istikrar"))
    ty = d.get("temettu_yil_5")
    kalemler.append(("İstikrar", "Temettü sürekliliği", 4, None if ty is None else TEMETTU.get(int(ty), 0.0), False, "temettu"))

    kazanilan = mevcut = eksik = evren = 0.0
    satirlar = []
    for grup, ad, maks, y, fin_haric, anahtar in kalemler:
        if finansal and fin_haric:
            satirlar.append((grup, ad, maks, "finansal şirket – hariç"))
            continue
        evren += maks  # şirkete uygulanan puan evreni (finansalda hesaplanmayan kalemler dışarıda)
        if anahtar in haric:
            satirlar.append((grup, ad, maks, f"hariç ({haric[anahtar]})"))
            continue
        if y is None:
            eksik += maks
            satirlar.append((grup, ad, maks, "veri yok"))
            continue
        mevcut += maks
        kazanilan += maks * y
        satirlar.append((grup, ad, maks, round(maks * y, 1)))

    # Enflasyon muhasebesi kazancı (3.10; puanı etkilemez)
    po = d.get("parasal_kazanc_orani")
    if po is not None and po > 0.5 and d.get("fk") and d["fk"] > 0:
        fko0 = d.get("faaliyet_kari_orani")
        if fko0 is not None and fko0 >= 0.8:
            notlar.append(f"Net parasal pozisyon kazancı dönem kârının %{po*100:.0f}'i, ama faaliyet kârı ÷ vergi öncesi kâr = %{fko0*100:.0f}: "
                          f"kazanç büyük ölçüde enflasyonla şişen finansman giderleriyle dengeleniyor, kâr faaliyet kaynaklı. Kazanç hariç F/K gösterilmedi.")
        else:
            # Kazanç kârı aşarsa kazanç hariç şirket zararda; F/K hesaplanamaz.
            haric_fk = ("kazanç hariç şirket zararda" if po >= 1
                        else f"kazanç hariç F/K yaklaşık {d['fk'] / (1 - po):.1f}")
            if d.get("negatif_isletme_sermayesi") and not fz:
                notlar.append(f"Bilgi: Net parasal pozisyon kazancı dönem kârının %{po*100:.0f}'i. Şirketin ticari borçları stok ve ticari "
                              f"alacaklarının toplamını aşıyor (negatif işletme sermayesi): enflasyonda tedarikçi finansmanından doğan bu kazanç "
                              f"büyük ölçüde yapısal. Üst sınır olarak: {haric_fk}.")
            else:
                notlar.append(f"UYARI: Net parasal pozisyon kazancı dönem kârının %{po*100:.0f}'i; {haric_fk} "
                              f"(vergi etkisi yok sayıldı; puana girmez).")

    # Kâr kalitesi (3.13; puanı etkilemez): faaliyet kârı ÷ vergi öncesi kâr ve net kâr ÷ vergi öncesi kâr
    fko = d.get("faaliyet_kari_orani")
    iko = d.get("istirak_kari_orani")  # 3.13: özkaynak yöntemiyle değerlenen yatırımların kârı ÷ vergi öncesi kâr
    istirak = iko is not None and iko >= 0.5
    if fko is not None and fko < 0.5:
        if fko > 0 and d.get("fk") and d["fk"] > 0:
            ek = f"Kâr faaliyet kârı düzeyinde olsaydı F/K yaklaşık {d['fk'] / fko:.1f} olurdu (yaklaşık; puana girmez)."
        else:
            ek = "Faaliyet kârı sıfır veya negatif; kârın tamamı faaliyet dışı kalemlerden geliyor."
        if istirak:
            kaynak = (f"kârın çoğu özkaynak yöntemiyle değerlenen iştiraklerden (iştirak kârı vergi öncesi kârın %{iko * 100:.0f}'i). "
                      "Holdinglerde bu asıl iştir, ama nakit temettüyle gelmedikçe kâğıt üstünde kalır.")
        else:
            kaynak = "kârın çoğu yatırım geliri, değerleme kazancı veya finansman gibi faaliyet dışı kalemlerden."
        notlar.append(f"UYARI: Kâr kalitesi düşük. Faaliyet kârı ÷ vergi öncesi kâr = %{fko * 100:.0f}; {kaynak} {ek}")
    ino = d.get("istirak_nakit_orani")
    if istirak and ino is not None:
        notlar.append(f"Bilgi: Son 12 ayda iştiraklerden alınan nakit temettü, iştirak kârının %{ino * 100:.0f}'i"
                      + ("; iştirak kârının çoğu nakde dönmüyor." if ino < 0.5 else ".") + " Puana girmez (3.13).")
    nvo = d.get("net_kar_vergi_oncesi_orani")
    if nvo is not None and nvo > 1.2 and d.get("fk") and d["fk"] > 0:
        notlar.append(f"UYARI: Kârın bir kısmı vergi gelirinden. Net kâr vergi öncesi kârın %{nvo * 100:.0f}'i (ertelenmiş vergi geliri vb.). "
                      f"%25 olağan vergiyle F/K yaklaşık {d['fk'] * nvo / 0.75:.1f} olurdu (puana girmez).")

    # Bayat veri (3.12)
    dfd = d.get("donem_sonrasi_fiyat_degisimi")
    bayat = []
    if dfd is not None and dfd <= -50:
        bayat.append(f"bilanço döneminden bu yana fiyat %{-dfd:.0f} düştü")
    if d.get("tablo_gecikti"):
        bayat.append("yasal süresi geçtiği halde yeni dönem tablosu açıklanmadı")
    if bayat:
        notlar.append("UYARI: Veri güvenilirliği düşük (bayat veri): " + "; ".join(bayat) +
                      ". Rakamlar şirketin bugünkü durumunu yansıtmıyor olabilir.")
    dsi = d.get("donem_sonrasi_islem")  # 3.12: bilanço tarihinden sonra imzalanan veya tamamlanan önemli alım/satım
    if dsi:
        notlar.append(f"UYARI: Dönem sonrası önemli işlem ({dsi}). Tablolar bu işlemi henüz yansıtmıyor; puana girmez (3.12).")

    # Fon yoğunlaşması (3.14)
    fy = d.get("fon_yogunlasma_orani")
    fon_veto = False
    if fy is not None and fy >= 0.2:
        if d.get("fon_tasfiyede"):
            fon_veto = True
            ek = "Bu fonlar tasfiyede veya işleme kapalı; zorunlu satış fiyatı sert etkileyebilir."
        else:
            ek = "Fonların toplu satışı fiyatı sert etkileyebilir."
        notlar.append(f"UYARI: Fon yoğunlaşması. Tek bir portföy şirketinin fonları halka açık payların "
                      f"yaklaşık %{min(fy, 1) * 100:.0f}'ini tutuyor. {ek}")

    # Halka açıklık (3.18) ve dönem içi seyrelme (3.19)
    ha = d.get("halka_aciklik")
    if ha is not None and ha < DUSUK_HALKA_ACIKLIK:
        notlar.append(f"Bilgi: Halka açıklık %{ha:g} (< %{DUSUK_HALKA_ACIKLIK:g}). Dolaşımdaki pay az; fiyat oluşumu ve likidite "
                      "zayıf olabilir, büyük alım-satımlar fiyatı sert etkileyebilir. Puana girmez.")
    if d.get("donem_ici_seyrelme"):
        sa = d.get("donem_ici_seyrelme_aciklama")
        notlar.append("UYARI: Dönem içi seyrelme" + (f" ({sa})" if sa else "") +
                      ". Son tam yıldan sonra bedelli, tahsisli ya da dönüştürmeyle yeni pay çıktı veya çıkması kararlaştırıldı; "
                      "Piotroski 7. testi başarısız sayıldı (3.19).")

    # Holding bilgileri (puana girmez)
    if d.get("banka_konsolide"):
        notlar.append("Bilgi: Holding konsolide tablolarında banka/finans şirketi var; borç, nakit akışı ve FAVÖK "
                      "banka kalemleriyle karıştığı için finansal şirket yoluyla puanlandı.")
    hnn, hna = d.get("holding_net_nakit"), d.get("holding_net_nakit_aciklama")
    if hnn is not None:
        notlar.append(f"Bilgi: Holding solo net {'nakit' if hnn >= 0 else 'borç'} {abs(hnn):,.0f} milyon TL"
                      + (f" ({hna})" if hna else "") + ". Puana girmez.")
    elif hna:
        notlar.append(f"Bilgi: Holding solo net nakit/borç: {hna}. Puana girmez.")
    nad = d.get("nad_iskontosu")
    if nad is not None:
        yon = "iskontolu" if nad >= 0 else "primli"
        notlar.append(f"Bilgi: Hisse net aktif değerine göre %{abs(nad):.1f} {yon} işlem görüyor"
                      + (f" ({d['nad_kaynak']})" if d.get("nad_kaynak") else "") + ". Puana girmez.")

    # Azınlık payları (3.16) ve konsolidasyon değişikliği (3.17)
    ap = d.get("azinlik_payi_orani")
    if ap is not None and ap > 0.2 and not finansal:
        notlar.append(f"Bilgi: Azınlık payları toplam özkaynağın %{ap * 100:.0f}'i. FD/FAVÖK (tarihsel kıyas) ve SNA verimi "
                      "azınlık payları eklenerek hesaplandı (3.16); sektör kıyası Fintables'ın azınlıksız değeriyle yapıldı.")
    if d.get("konsolidasyon_degisikligi"):
        ka = d.get("konsolidasyon_aciklama")
        notlar.append("UYARI: Konsolidasyon değişikliği" + (f" ({ka})" if ka else "") +
                      ". Piotroski kıyaslamaları ve tarihsel medyanlar farklı şirket yapılarını karşılaştırıyor olabilir.")
    if d.get("dongusel_zirve"):
        notlar.append("UYARI: Döngüsel zirve (3.3). F/K, FD/FAVÖK ve ROE normalize kâr ve FAVÖK'le hesaplandı.")
    if d.get("doviz_bazli"):
        notlar.append("Bilgi: Fonksiyonel para birimi döviz. İş Yatırım yıl sonu rakamları açıklanan değere döndürüldü (3.9); "
                      "yıllar arası kıyaslar ham TL rakamlarla yapıldıysa kur etkisi içerir.")
        kaynak = d.get("net_borc_favok_kaynak")
        if kaynak == "tl" and not d.get("net_nakit") and not finansal:
            notlar.append("UYARI: Net borç/FAVÖK TL rakamlarla hesaplandı; döviz bazlı şirkette TL oranı kur farkı yüzünden "
                          "döviz oranından yüksek çıkabilir (adım 4). Döviz bazlı oranı şirket açıklamasından veya kur hesabıyla doğrula.")
        elif kaynak is None and d.get("net_borc_favok") is not None and not d.get("net_nakit") and not finansal:
            notlar.append("UYARI: Net borç/FAVÖK kaynağı (net_borc_favok_kaynak) yazılmadı; döviz bazlı şirkette oranın şirket "
                          "açıklamasından mı, kur hesabından mı, TL rakamlardan mı geldiği bilinmiyor (adım 4). Kaynağı yaz.")

    # Yönetim riski (3.11b) ve hukuki risk (3.11)
    yonetim = bool(d.get("yonetim_riski"))
    if yonetim:
        neden = d.get("yonetim_riski_aciklama")
        notlar.append("UYARI: Yönetim riski" + (f" ({neden})" if neden else "") + ". Bant en fazla 'İzle'.")
    hukuki = bool(d.get("hukuki_risk"))
    if hukuki:
        neden = d.get("hukuki_risk_aciklama")
        notlar.append("UYARI: Hukuki veya yönetim riski" + (f" ({neden})" if neden else "") +
                      ". Puan geçersiz; bant 'Değerlendirilemez'.")

    sinirlar = [s for s in sinirlar if s]
    notlar.extend(s[0] for s in sinirlar)
    sonuc = {"kod": d.get("kod"), "satirlar": satirlar, "notlar": notlar}
    # Eksik veri eşiği: puan evreninin %25'i (sanayide 100 → 25 puan, finansal şirkette 48 → 12 puan).
    # Finansalda hesaplanmayan kalemler eksik sayılmaz; eşik yalnızca bulunamayan veriler içindir.
    esik = evren * EKSIK_ORAN
    if eksik > esik:
        sonuc.update(toplam=None, bant="Değerlendirilemez" if hukuki else "Yetersiz veri", vetolar=[], veto_kosullari=[])
        notlar.append(f"Eksik kalemlerin ağırlığı {eksik:g} puan (> {esik:g}, puan evreni {evren:g} puanın %25'i); puan verilmedi.")
        return sonuc
    if finansal:
        notlar.append("Finansal şirket: FD/FAVÖK, Piotroski, SNA ve Net borç/FAVÖK hariç; kalan puan 100'e ölçeklendi.")
    if eksik > 0:
        notlar.append(f"Eksik kalemler ({eksik:g} puan) hariç tutuldu; kalan puan 100'e ölçeklendi.")
    hk = [k for k in haric if any(k == a for *_, a in kalemler)]
    if hk:
        notlar.append(f"Hariç tutulan kalemler: {', '.join(hk)}; kalan puan 100'e ölçeklendi.")
    # Yuvarlama: önce 2 basamağa (kayan nokta gürültüsünü siler), sonra yarım yukarı.
    # Python'un round() fonksiyonu 54,5'i 54'e yuvarlar; bant sınırında bu kabul edilemez.
    toplam = int(Decimal(str(round(kazanilan / mevcut * 100, 2))).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if mevcut else None
    if toplam is None:
        sonuc.update(toplam=None, bant="Yetersiz veri", vetolar=[], veto_kosullari=[])
        return sonuc

    ham_bant = "Güçlü aday" if toplam >= 75 else ("İzle" if toplam >= 55 else "Fırsat yok")
    # Duyarlılık (v3.2): sınırdaki kalemler eşiğin öbür yanına geçseydi toplam hangi aralıkta olurdu.
    if sinirlar:
        bnd = lambda t: "Güçlü aday" if t >= 75 else ("İzle" if t >= 55 else "Fırsat yok")
        yuv = lambda x: int(Decimal(str(round(x / mevcut * 100, 2))).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        alt = yuv(kazanilan + sum(min(s[1], 0) for s in sinirlar))
        ust = yuv(kazanilan + sum(max(s[1], 0) for s in sinirlar))
        if alt != ust:
            bantlar = sorted({bnd(alt), bnd(ust), ham_bant}, key=["Fırsat yok", "İzle", "Güçlü aday"].index)
            if len(bantlar) > 1:
                notlar.insert(0, f"UYARI: Bant duyarlı. Sınırdaki kalemler eşiğin öbür yanına geçerse toplam {alt}–{ust} arası; "
                                 f"bant {' / '.join(bantlar)} olabilir.")
            else:
                notlar.append(f"Bilgi: Duyarlılık: sınırdaki kalemlerle toplam {alt}–{ust} arası; bant değişmiyor.")
    bant = ham_bant
    kosullar = []  # (metin, tavan)
    if hukuki:
        kosullar.append(("Hukuki veya yönetim riski (kayyum, SPK yaptırımı, borsa tedbiri) → Değerlendirilemez", "Değerlendirilemez"))
    if d.get("ozkaynak_negatif"):
        kosullar.append(("Özkaynak negatif → Fırsat yok", "Fırsat yok"))
    if d.get("son12ay_zarar"):
        kosullar.append(("Son 4 çeyrekte net zarar → en fazla İzle", "İzle"))
    if not finansal and nb_favok_yuzde(d) == 0.0:
        kosullar.append(("Net borç/FAVÖK puanı 0 → en fazla İzle", "İzle"))
    if fz:
        kosullar.append(("Faaliyet zararı (kârın tamamı faaliyet dışı) → en fazla İzle", "İzle"))
    if not finansal and f is not None and int(f) <= 2:
        kosullar.append(("Piotroski F-Skoru ≤ 2 → en fazla İzle", "İzle"))
    if bayat:
        kosullar.append(("Bayat veri → en fazla İzle", "İzle"))
    if fon_veto:
        kosullar.append(("Tasfiyedeki fonlarda yoğunlaşma → en fazla İzle", "İzle"))
    if yonetim:
        kosullar.append(("Yönetim riski (hâkim ortak veya yönetim hakkında adli tedbir) → en fazla İzle", "İzle"))
    sira = {"Güçlü aday": 3, "İzle": 2, "Fırsat yok": 1, "Değerlendirilemez": 0}
    vetolar, etkisiz = [], []
    for metin, tavan in kosullar:
        if sira[tavan] < sira[ham_bant]:   # koşul bandı düşürüyor: etkili veto
            vetolar.append(metin)
            if sira[tavan] < sira[bant]:
                bant = tavan
        else:                                # puan zaten bu tavanın altında: yalnızca bilgi
            etkisiz.append(metin)
    sonuc.update(toplam=toplam, bant=bant, vetolar=vetolar, veto_kosullari=etkisiz)
    return sonuc


def yazdir(s):
    print(f"\n=== {s['kod']} ===")
    print(f"{'Grup':<14}{'Kalem':<26}{'Maks':>6}  Puan")
    for grup, ad, maks, p in s["satirlar"]:
        print(f"{grup:<14}{ad:<26}{maks:>6g}  {p}")
    gecersiz = " (geçersiz)" if s["bant"] == "Değerlendirilemez" and s["toplam"] is not None else ""
    print(f"TOPLAM: {s['toplam']}{gecersiz}  |  BANT: {s['bant']}")
    for v in s.get("vetolar", []):
        print("VETO:", v)
    for v in s.get("veto_kosullari", []):
        print("NOT: Veto koşulu var ama bandı değiştirmedi:", v)
    for n in s["notlar"]:
        print("NOT:", n)


if __name__ == "__main__":
    # Windows konsolu (cp1254 vb.) "→", "≤" gibi karakterleri yazamayıp çöküyordu.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    veri = json.load(open(sys.argv[1], encoding="utf-8"))
    for d in veri if isinstance(veri, list) else [veri]:
        yazdir(puanla(d))
