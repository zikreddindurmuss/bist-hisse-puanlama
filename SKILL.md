---
name: "bist-hisse-puanlama"
description: "Kullanıcı bir BIST şirketi veya hisse kodu verip alım fırsatı olup olmadığını sorduğunda: 9 kriterle 100 üzerinden puanla ve bant ver."
---

# BIST Hisse Puanlama (v3.3.1)

Kullanıcı bir veya birden fazla BIST şirketi (ad ya da hisse kodu) verdiğinde, her şirketi aşağıdaki 4 grup ve 9 kriterle 100 üzerinden puanla. Sonuç bir analizdir, yatırım tavsiyesi değildir; nihai karar kullanıcınındır. Skill bir değer taramasıdır: "şirket ucuz ve sağlam mı" sorusunu cevaplar, "büyüme bugünkü fiyatı hak ediyor mu" sorusunu cevaplamaz. Yeniden fiyatlanmış büyüme şirketleri bu yüzden düşük puan alabilir; bunu raporda belirt.

| Grup | Kriterler | Puan |
|---|---|---|
| Değerleme | F/K (12), FD/FAVÖK (12), PD/DD (11) | 35 |
| Kârlılık ve kalite | ROE (15), Piotroski F-Skoru (15) | 30 |
| Nakit ve bilanço | Serbest nakit akışı (13), Net borç/FAVÖK (12) | 25 |
| İstikrar | Kâr istikrarı (6), Temettü sürekliliği (4) | 10 |

Puanları asla kafadan verme. Ham verileri bir JSON dosyasına yaz ve bu dosyanın sonundaki `puanla.py` betiğini çalıştır. Betik her kalemi, toplamı, bandı ve vetoları hesaplar. Aynı veriler her zaman aynı puanı verir.

## 1. Şirketi netleştir
- Hisse kodunu ve sektörünü belirle (ör. "Türk Hava Yolları" → THYAO).
- Banka, sigorta, faktoring, leasing gibi finansal şirketse JSON'da `"finansal": true` yap. Bu şirketlerde FD/FAVÖK, Piotroski, SNA ve Net borç/FAVÖK hesaplanmaz; betik kalan puanı 100'e ölçekler. Hesaplanmayan bu kalemler (52 puan) eksik veri sayılmaz; eksik veri eşiği kalan 48 puanlık evrene uygulanır (12 puan).
- **Bankalar (3.20):** BDDK kararıyla TMS 29 uygulamayan bankaların tabloları ham gelir; TÜFE faktörü uygulanmaz. İş Yatırım'da `UFRS` grubundan gelir ve kalem kodları farklıdır: 1Z aktif toplamı, 2O özkaynaklar, 3Z net dönem kârı.
- **Banka konsolide eden holdingler** (ör. Yapı Kredi'yi konsolide eden Koç, Akbank'ı konsolide eden Sabancı): konsolide tablolarda finans sektörü kalemleri varsa (İş Yatırım'da 1AD/1BA "Finans Sektörü Faaliyetlerinden Alacaklar" veya 2AAGB/2BC "Finans Sektörü Faaliyetlerinden Borçlar" sıfırdan farklı ve toplam varlıkların %10'unu aşıyorsa) net borç, nakit akışı ve FAVÖK banka mevduat ve kredileriyle karışır. Bu şirketleri de `"finansal": true` ve `"banka_konsolide": true` ile puanla. Holding solo (yalnızca holding şirketinin) net nakit veya borcunu holdingin yatırımcı sunumundan bul ve `holding_net_nakit` (milyon TL; net borçsa negatif) ile `holding_net_nakit_aciklama` (ör. "815 milyon USD, 2025 sonu") alanlarına yaz (tutar yalnızca dövizle açıklanmışsa `holding_net_nakit` alanını `null` bırakıp açıklamaya yaz); betik bilgi satırı olarak gösterir. Finans kalemi olmayan ya da payı küçük olan holdingler sanayi yoluyla puanlanır.
- **Azınlık payı yüksek şirketler** (ör. CCOLA'yı %50,3 payla konsolide eden AEFES): azınlık payları (2ODA) toplam özkaynağın (2N) %20'sini aşıyorsa piyasa değeri yalnızca ana ortaklığın payını yansıtırken FAVÖK, net borç ve nakit akışı bağlı ortaklıkların tamamını içerir. Bu şirketlerde 3.16'yı uygula.
- Ad belirsizse (birden fazla şirkete uyuyorsa) kullanıcıya hangisi olduğunu sor.
- **Fonksiyonel para birimini her şirkette kontrol et (zorunlu).** Fintables'ın finansal tablo sayfaları (`fintables.com/sirketler/KOD/finansal-tablolar/gelir-tablosu`) döviz kullanan şirketlerde "Bu şirketin finansal tablolarında kullandığı fonksiyonel para birimi USD'dir" yazar (ör. THYAO, EREGL, ENKAI). Sektöre bakarak tahmin etme: EREGL bir sanayi şirketi olduğu halde USD kullanır. Döviz kullanan şirketlerde JSON'da `"doviz_bazli": true` yap; 3.9 ve Net borç/FAVÖK kuralları bu bilgiye bağlıdır.

## 2. Veriyi topla
Kaynaklar ve pratik notlar:
- **İş Yatırım mali tablo servisi (birincil kaynak):** Tam bilanço, gelir tablosu ve nakit akışı, dört dönem yan yana. Tarayıcıda `https://www.isyatirim.com.tr/tr-tr/analiz/hisse/Sayfalar/sirket-karti.aspx?hisse=KOD` sayfasını aç ve aynı sayfada şu JavaScript'i çalıştır (dönemleri ihtiyaca göre değiştir; bir çağrıda en fazla 4 dönem):
  ```js
  const kod='KOD', grup='XI_29', pb='TRY';
  const d=[[2026,9],[2025,9],[2025,12],[2024,12]];
  const q=d.map(([y,p],i)=>`year${i+1}=${y}&period${i+1}=${p}`).join('&');
  const j=await (await fetch(`/_layouts/15/IsYatirim.Website/Common/Data.aspx/MaliTablo?companyCode=${kod}&exchange=${pb}&financialGroup=${grup}&${q}`)).json();
  j.value.map(x=>[x.itemCode,x.itemDescTr.trim(),x.value1,x.value2,x.value3,x.value4].join(' | ')).join('\n')
  ```
  Kullanılan kalem kodları: 1A dönen varlıklar, 1AA nakit ve nakit benzerleri, 1AB kısa vadeli finansal yatırımlar, 1BC uzun vadeli finansal yatırımlar, 1BL toplam varlıklar, 2AA kısa vadeli finansal borçlar, 2A kısa vadeli yükümlülükler, 2BA uzun vadeli finansal borçlar, 2N özkaynaklar (azınlık dahil toplam), 2O ana ortaklığa ait özkaynaklar, 2ODA azınlık payları, 2OA ödenmiş sermaye, 3C satışlar, 3D brüt kâr, 3DF faaliyet kârı, 3HAC özkaynak yöntemiyle değerlenen yatırımların kâr/zararlarındaki paylar, 3I vergi öncesi kâr, 3L dönem kârı (azınlık dahil), 3Z ana ortaklık net kârı, 4B amortisman, 4C işletme faaliyetlerinden nakit akışı, 4CAI sabit sermaye yatırımları, 4CAJ diğer yatırım faaliyetlerinden nakit, 4CAK yatırım faaliyetlerinden nakit akışı (toplam). Banka gibi finansal şirketlerde `XI_29` boş dönerse `UFRS` grubunu dene. Rakamların enflasyon düzeltmesi durumu için 3.7 ve 3.9'a bak.
  Ek kalem kodları: 1AC ticari alacaklar, 1AF stoklar, 2AAGAA kısa vadeli ticari borçlar (3.10), 4CBD diğer finansman faaliyetleri (kira ödemelerini de içerir ama faiz gibi başka kalemler de vardır; kira anapara için tek başına kullanma).
- **İş Yatırım şirket kartı** (aynı sayfa, WebFetch ile de açılır; uzunsa `offset` ile devamını oku): fiyat, piyasa değeri, net borç, cari F/K, FD/FAVÖK, PD/DD, halka açıklık. Özet rakamları mali tablo servisiyle çapraz kontrol için kullan. Döviz kullanan şirketlerde kartın cari oranları şişik gelir (ör. THYAO kartta F/K 3,0, gerçeği 3,8); bu şirketlerde çapraz kontrolü Fintables'la yap (3.2).
- **Temettü geçmişi:** Şirket kartındaki temettü tablosu sayfa açılınca yüklenir; aynı sayfada şu kodla dağıtım tarihleri alınır (`textContent` kullan, `innerText` ayrıştırılmış belgede boş döner):
  ```js
  const h=await (await fetch('/tr-tr/analiz/hisse/Sayfalar/sirket-karti.aspx?hisse=KOD')).text();
  const doc=new DOMParser().parseFromString(h,'text/html'); let t=[];
  doc.querySelectorAll('table').forEach(tb=>{const x=tb.textContent.replace(/\s+/g,' ');
    if(/Dağ\. Tarihi/.test(x)) t=[...x.matchAll(/KOD ?(\d\d\.\d\d\.\d{4})/g)].map(m=>m[1]);}); [...new Set(t)]
  ```
- **Fintables rakip analizi** (`fintables.com/sirketler/KOD/rakip-analizi`): sektördeki tüm şirketlerin F/K, PD/DD, FD/FAVÖK değerleri. WebFetch ile açılmaz; doğrudan tarayıcıyla aç ve sayfa metnini oku (sayfa geç yüklenir; liste boşsa birkaç saniye bekleyip tekrar oku). Sektör medyanlarını bu listeden 3.5'e göre kendin hesapla. Şirketin sektörü kendi rakip analizi sayfasındaki gruptur; bir şirket başka bir şirketin sayfasında farklı grupta görünebilir (ör. SASA Kimya listesinde de var ama kendi sayfasında İmalat).
- **Fintables finansal tablolar** (`fintables.com/sirketler/KOD/finansal-tablolar/nakit-akim-tablosu`, `.../bilanco`, `.../gelir-tablosu`): TMS 29 uygulayan şirketlerde başlıklar "2026/9" ve altında "E" biçimindedir ve bütün dönemler en son dönemin parasıyla (düzeltilmiş) gösterilir; döviz kullanan şirketlerde açıklanan ham TL rakamlar gösterilir. İki işe yarar: (a) kira anapara ödemeleri satırı ("Kira Sözleşmelerinden Kaynaklanan Borç Ödemelerine İlişkin Nakit Çıkışları", adım 4); (b) İş Yatırım'ın eski yıl sütunlarının hangi parayla geldiğini doğrulamak (3.7, 3.9). Tabloyu tarayıcıda okumak için:
  ```js
  const rows=[...document.querySelectorAll('tr')].map(r=>[...r.querySelectorAll('td,th')].map(c=>c.innerText.trim()));
  const h=rows[0].map(x=>x.replace(/\s*E$/,'')); const want=['2026/9','2025/12','2025/9','2024/12','2023/12'];
  const pick=re=>{const r=rows.find(r=>re.test(r[0]||''));return r?want.map(w=>r[h.indexOf(w)]):null};
  JSON.stringify({kira:pick(/^Kira Sözleşmelerinden/),isl:pick(/^(İşletme Faaliyetlerinden Nakit Akışları|Faaliyetlerden Elde Edilen Nakit Akışları)/)})
  ```
- **Stockanalysis** (`stockanalysis.com/quote/ist/KOD/financials/ratios`): yalnızca çapraz kontrol ve yedek kaynak. Verisi aylarca geride kalabilir (sayfa altındaki güncelleme tarihine bak; ör. Kasım 2026'da Ağustos verisi, yani ilk 6 ayın rakamları); "Current" sütununu güncel değer olarak kullanma.
- **KAP**: tutarlar çeliştiğinde esas kaynak. Aracı kurum bilanço değerlendirmeleri (QNB, GCM, İş Yatırım vb.) ikinci kaynak olarak kullanılabilir.
- **Hukuki risk taraması (her şirkette zorunlu):** Şirket adı ve hâkim ortağıyla "kayyum", "SPK suç duyurusu", "işlem yasağı", "tedbir" ve "soruşturma" araması yap; şirketin KAP özel durum açıklamalarına ve son SPK bültenlerine bak. Fintables şirket sayfası Borsa İstanbul tedbirini "Tedbirli" etiketiyle gösterir. Şirketin KAP sayfasında görünen "SPK İşlem Yasağı Nedeniyle Pay Duyurusu" bildirimleri MKK'nın genel duyurularıdır: işlem yasağı getirilen yatırımcıların paylarının "borsada işlem görmeyen" tipe dönüştürüldüğü şirketleri listeler ve tek seferde onlarca şirketi etiketler (ör. ARSAN, Temmuz ve Aralık 2025). Bu duyuru şirket ya da hâkim ortağı hakkında bir karar değildir ve tek başına 3.11'i tetiklemez; yasaklı kişilerden biri hâkim ortak veya yönetimdense 3.11 ya da 3.11b'ye göre değerlendir.
- **Fiyat, piyasa değeri ve pay sayısı (HisseTekil):** İş Yatırım sayfasında `await (await fetch('/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil?hisse=KOD&startdate=GG-AA-YYYY&enddate=GG-AA-YYYY')).json()` her işlem günü için kapanışı (`HGDG_KAPANIS`), o günkü gerçek piyasa değerini (`PD`, TL) ve pay sayısını (`SERMAYE`) verir. Yıl sonu piyasa değerlerini buradan al (aralığın son günü; ör. 24-12 ile 31-12 arası). Yıl sonları arasında `SERMAYE` değiştiyse sermaye artırımı olmuştur; bedelli mi bedelsiz mi olduğunu KAP'tan kontrol et (Piotroski 7. test ve 3.19).
- **Net parasal pozisyon kazancı (3.10):** İş Yatırım servisinde yoktur. "KOD 2026 9 aylık net parasal pozisyon" araması bilanço haberlerinden rakamı verir; bulunamazsa KAP finansal raporunun gelir tablosuna bak. Bulunamazsa `null` bırak.
- **Fon payları ve halka açıklık:** Halka açıklık oranı İş Yatırım şirket kartındadır; JSON'a `halka_aciklik` olarak yaz (3.18). Fonların payı için KAP'ta portföy yönetim şirketlerinin "Pay Alım Satım Bildirimi" eşik bildirimlerine (fonların toplam payı %5, %10, %15… eşiğini geçtiğinde ya da altına indiğinde yapılır) ve şirket kartındaki ortaklık yapısına bak; "KOD portföy pay oranı" araması da işe yarar.

Toplanacaklar (en güncel bilanço dönemi):
- Fiyat, piyasa değeri, özkaynak, son 12 ay net kâr, son 12 ay FAVÖK, net borç
- F/K, FD/FAVÖK, PD/DD: güncel değer, şirketin tarihsel medyanı, sektör medyanı
- ROE, sektör ROE medyanı (yalnızca kâr eden rakiplerden), sektördeki rakip sayısı, kâr eden rakip sayısı ve zarar eden şirket oranı
- Her çarpanın sektör medyanına giren değer sayısı: `fk_sektor_n`, `fd_favok_sektor_n`, `pddd_sektor_n` (3.5; medyanı hesaplarken say, atlama)
- Net borç/FAVÖK ve kaynağı: `net_borc_favok_kaynak` = `"sirket"`, `"hesap"` veya `"tl"` (adım 4; döviz kullanan şirketlerde zorunlu, TL kullananlarda `"tl"`)
- Kira anapara ödemeleri (Fintables nakit akım tablosu), halka açıklık, son tam yıldan sonraki sermaye artırımları
- Piotroski için iki dönemlik tablolar (adım 4)
- Son 12 ay ve son 3 yılın serbest nakit akışı
- Son 5 tam yılın net kârları ve bu yılların kârından dağıtılan nakit temettüler (ödeme tarihleriyle)

Bulunamayan bir veriyi asla tahmin etme; JSON'da `null` bırak. Betik eksik ağırlığı hesaplar: eksik kalemler şirkete uygulanan puan evreninin %25'ini aşmıyorsa kalan puan 100'e ölçeklenir, aşıyorsa sonuç "Yetersiz veri" olur. Puan evreni sanayi şirketlerinde 100 puandır (eşik 25 puan); finansal şirketlerde hesaplanmayan kalemler (FD/FAVÖK, Piotroski, SNA, Net borç/FAVÖK; 52 puan) evrenden baştan çıkar, evren 48 puan, eşik 12 puandır. Bu kalemler eksik sayılmaz; eşik yalnızca bulunamayan veriler içindir.

## 3. Veri güvenilirliği kuralları
Bu kurallar puanlamadan önce uygulanır ve sonuçları raporun notlarında belirtilir.

**3.1 Gerçek son 12 ay.** Son 12 ay rakamlarını mümkünse şöyle hesapla: bu yılın dönem toplamı + geçen yılın tamamı − geçen yılın aynı dönemi. Dokuz ayı 4/3 ile çarparak yıllıklandırmayı yalnızca geçen yılın dönem verisi bulunamazsa yap ve raporda belirt; çeyrekler arası dalgalanmalar bu yöntemi yanıltır.

**3.2 Çapraz kontrol.** Son 12 ay net kârını iki yoldan hesapla: KAP rakamlarından (3.1) ve piyasa değeri ÷ F/K'dan. F/K'yı TL kullanan şirketlerde İş Yatırım şirket kartından, döviz kullanan şirketlerde Fintables'tan al (İş Yatırım kartı bu şirketlerde son yıl sonunu enflasyonla şişirdiği için yanlış F/K gösterir). İkisi arasındaki fark %10'u aşarsa raporun başına "Veri güvenilirliği düşük" uyarısı koy ve hangisini neden kullandığını yaz.

**3.3 Döngüsel zirve.** Bayrak üç koşulun hepsi sağlanınca açılır: (a) son 12 ay net kârı pozitif; (b) son 12 ay net kârı son tam yılın net kârının 2 katından fazla (son tam yıl zarar ya da sıfırsa bu koşul sağlanmış sayılır); (c) son 12 ay net kârı, son 4 tam yılın net kârlarının medyanının da 2 katından fazla. Bütün yıllar 3.7'ye göre son dönemin parasına taşınır; TL kullanan şirketlerde TMS 29 öncesi yıllar (2021 ve öncesi) karşılaştırılamadığı için 2022–2025 kullanılır. Bayrak açıksa F/K ve ROE'yi **normalize kârla** hesapla: son 12 ay ile son 4 tam yılın net kârlarının medyanı (beş değerin ortancası). Ortalama kullanılmaz: dönemlerden biri büyük bir zarar ya da olağanüstü bir zirve olduğunda ortalama anlamsızlaşır, medyan tek bir uç değerden etkilenmez. Aynı kontrolü FAVÖK için yap (3.8'deki formülle) ve bayrak açıksa FD/FAVÖK'ü normalize FAVÖK'le hesapla. JSON'da `"dongusel_zirve": true` yap; normalize edilmemiş değerleri de raporda göster.
Neden üç koşul: yalnızca son yılla kıyaslamak toparlanmayı zirve sanır (ör. KCHOL: 2024 kârı neredeyse sıfır olduğu için 2026 toparlanması zirve sayılıyordu), yalnızca çok yıllık medyanla kıyaslamak istikrarlı büyüyen şirketi zirve sanır (ör. ASELS); son 12 ay zarardayken bayrak açmak anlamsızdır (ör. SASA). Döviz kullanan şirketlerde yıllar şirketin USD rakamlarıyla karşılaştırılır; USD rakamı yoksa ham TL rakamlarla karşılaştır ve raporda belirt.

**3.4 Tarihsel medyan dönemi.** Fonksiyonel para birimi TL olan şirketlerde 2023 öncesi bilançolar enflasyona göre düzeltilmediği için tarihsel medyanı yalnızca 2023 ve sonraki yıl sonu değerleriyle hesapla. Fonksiyonel para birimi döviz olan şirketlerde son 5 yıl sonunu kullan. Güncel değeri medyana katma.
**Uç yıllar.** Kârın ya da FAVÖK'ün neredeyse sıfır olduğu yıllar çarpanı uçurur ve bugünkü değeri olduğundan ucuz gösterir (ör. EREGL 2025 F/K 326, SASA 2023–2025 FD/FAVÖK 32–36). Bu yüzden F/K'sı 50'yi, FD/FAVÖK'ü 30'u aşan yıllar, zarar ya da negatif FAVÖK yılları gibi medyana girmez; PD/DD'de yalnızca negatif değerler çıkar. Geriye 2'den az geçerli yıl kalırsa tarihsel kıyas yapılmaz ve kalem hariç tutulur (eksik sayılmaz). Yıllık değerleri JSON'a liste olarak yaz (`fk_tarihsel_degerler`, `fd_favok_tarihsel_degerler`, `pddd_tarihsel_degerler`; zarar yılı için `null`); betik ayıklamayı ve medyanı kendisi yapar.

**Aynı kaynak ilkesi.** Bir güncel değer yalnızca aynı tanımla hesaplanmış değerlerle kıyaslanır:
- *F/K ve PD/DD (tarihsel):* Tarihsel değerleri kendin hesapla: yıl sonu piyasa değeri (HisseTekil `PD` alanı; yoksa Stockanalysis "Market Cap" satırı) ÷ o yılın ham ana ortaklık net kârı (3Z) / ham ana ortaklık özkaynağı (2O). Ham rakamları 3.7 (TL) veya 3.9 (döviz) ile bul. Güncel F/K ve PD/DD de ana ortaklık rakamlarıyla hesaplanır. Stockanalysis'in kendi PE ve PB oranlarını doğrudan kullanma: PB toplam özkaynakla (azınlık dahil) hesaplanabiliyor, TMS 29 yıllarında PE ise sonraki yılın raporundaki yeniden düzenlenmiş kârı kullanabiliyor (ör. AEFES 2025: Stockanalysis PB 0,43, ana ortaklık özkaynağıyla 0,86; 2023 PE 2,55, açıklanan kârla 3,68). Bu oranları yalnızca çapraz kontrol için kullan.
- *FD/FAVÖK (tarihsel):* Sitelerin FAVÖK tanımları farklı olduğundan tarihsel değerleri kendin hesapla: her yıl sonu için (yıl sonu piyasa değeri + net borç) ÷ (faaliyet kârı 3DF + amortisman 4B). Net borç = 2AA + 2BA − 1AA − 1AB. Azınlık payı kuralı (3.16) uygulanıyorsa her yılın FD'sine o yılın ham azınlık paylarını (2ODA) da ekle. Yıl sonu piyasa değeri HisseTekil `PD` alanından alınır; bütün kalemler 3.7 (TL) veya 3.9 (döviz) ile ham değere döndürülür. Güncel FD/FAVÖK de aynı formülle hesaplanır. Döviz kullanan şirketlerde de aynı yöntem uygulanır; Stockanalysis'in EV/EBITDA değerleri güncel olmayabileceği ve tanımı farklı olduğu için yalnızca çapraz kontrol içindir.
- *Sektör kıyası:* Rakiplerin değerleri Fintables'tan geldiği için şirketin de Fintables'taki kendi değeri kullanılır. Döngüsel zirve bayrağı açıksa (3.3) normalize değer kullanılır. Fintables'ın FD'si azınlık paylarını içermediği için 3.16 uygulansa da sektör kıyasında şirketin Fintables değeri kullanılır; bunu raporda not et.
- *Tanım farkı kontrolü (v3.2):* Şirketin Fintables'taki değeri kendi hesabından %30'dan fazla saparsa iki kaynak aynı şeyi ölçmüyor demektir (ör. MGROS FD/FAVÖK: kendi hesap 7,75, Fintables 2,34. FD iki kaynakta aynı; fark FAVÖK'te. Kendi hesaptaki faaliyet kârı esas faaliyetlerden diğer gelir ve giderleri (3DD, 3DE) içerir, Fintables'ın FAVÖK'ü içermez. MGROS'ta bu kalem son 12 ayda net −23 milyar TL, çoğunlukla vadeli alımların vade farkı gideri; kendi FAVÖK 9,8, Fintables'ın ima ettiği FAVÖK 32,8 milyar TL). Betik o çarpanın sektör kalemini hariç tutar ve not yazar; sapma nedenini (FAVÖK tanımı, azınlık payı, dönem farkı) raporda belirt. Nedeni bulmak için Fintables'ın ima ettiği FAVÖK'ü (FD ÷ Fintables çarpanı) brüt kâr − pazarlama, genel yönetim ve Ar-Ge giderleri + amortisman ile karşılaştır. Azınlık payı kuralı (3.16) uygulanan şirketlerde FD/FAVÖK farkı beklenir (ör. AEFES: 5,44 ve 2,76); betik bu şirketlerde FD/FAVÖK için kontrolü atlar. Sektör medyanını kendi tanımınla yeniden hesaplayamıyorsan sektör kıyasını zorlama.
Betikte bu ayrım için `fk_tarihsel_guncel`, `fk_sektor_guncel`, `fd_favok_tarihsel_guncel`, `fd_favok_sektor_guncel`, `pddd_tarihsel_guncel`, `pddd_sektor_guncel` alanları vardır; verilmezse ana alan kullanılır.

**3.5 Sektör medyanı.** Sektör medyanlarını Fintables rakip listesinden şu kurallarla hesapla:
- Şirketin kendisini, bağlı ortaklıklarını (şirketin konsolide ettiği halka açık şirketler; ör. AEFES'te CCOLA, EREGL'de ISDMR) ve hâkim ortağını çıkar; aynı kâr iki kez sayılmasın.
- Aynı şirketin farklı pay grupları (ör. KRDMA, KRDMB, KRDMD) tek şirket sayılır: piyasa değeri ve çarpanları aynı olan satırlardan biri kalır.
- F/K ve FD/FAVÖK medyanına yalnızca pozitif değerleri kat. PD/DD medyanına negatif değerleri (negatif özkaynaklı şirketler, ör. BIZIM) katma.
- Hiçbir verisi olmayan satırları (piyasa değeri ve üç çarpanın hepsi boş; çoğunlukla işlem sırası kapalı şirketler, ör. Holding grubunda DAGHL) çıkar ve rakip sayısına katma.
- Kalan rakip sayısını `sektor_sirket_sayisi`, kâr eden (F/K'sı pozitif) rakip sayısını `sektor_karli_sayisi` olarak yaz. Rakip sayısı 8'den azsa sektör kıyası yapılmaz: betik F/K, FD/FAVÖK ve PD/DD'nin sektör kalemlerini hariç tutar ve ROE'yi mutlak puanla değerlendirir (ör. TCELL'in 5 rakipli grubunda F/K medyanı 61 çıkıyor).
- **Çarpan başına örnek sayısı (v3.2):** Rakip sayısı 8'i geçse bile bir çarpanın medyanına giren geçerli değer azsa medyan bir iki şirketle oynar (ör. SISE'nin 9 rakipli grubunda yalnızca 2 şirket kârlı, F/K medyanı 57,5 çıkıyor ve SISE F/K–sektörden tam puan alıyordu). Her çarpan için medyana giren değer sayısını `fk_sektor_n`, `fd_favok_sektor_n`, `pddd_sektor_n` alanlarına yaz; 5'ten azsa betik o çarpanın sektör kalemini hariç tutar. `fk_sektor_n` verilmezse `sektor_karli_sayisi` kullanılır.
- Sektör grubu şirketle doğrudan karşılaştırılabilir değilse (ör. tek rafineri geniş bir kimya grubunda, savunma şirketi 84 şirketlik "İmalat" grubunda) bunu raporda not et.

**3.6 Sektör ROE medyanı.** Her rakibin ROE'sini PD/DD ÷ F/K ile hesapla ve medyanı **yalnızca kâr eden rakiplerden** al (zarar edenleri katmak 2026 BIST ortamında sektörlerin çoğunda medyanı sıfırın altına itiyordu). Kâr eden rakip sayısı 5'ten azsa ya da sektör küçükse (3.5) betik sektör kıyasını atlar ve mutlak ROE puanını 2 ile çarpar. Zarar oranını (`sektor_zarar_orani`) yine raporda bilgi olarak göster.

**3.7 Enflasyon düzeltmesi (TÜFE).** TL kullanan şirketlerde İş Yatırım servisinden gelen sütunlar şu parayla gelir (11 şirketlik testte hepsinde doğrulandı):
| Sütun | Hangi parayla | Ham değere çevirmek için | Son dönemin parasına taşımak için |
|---|---|---|---|
| En son dönem ve geçen yılın aynı dönemi (ör. 9A26, 9A25) | son dönem | gerekmez (yalnızca son 12 ay hesabında kullanılır) | zaten son dönem |
| En son yıl sonu (ör. 2025) | son dönem | ÷ 1,2432 | zaten son dönem |
| Bir önceki yıl sonu (ör. 2024) | bir sonraki yıl sonu (Aralık 2025), çünkü 2025 raporundaki karşılaştırmalı rakam | ÷ 1,3089 | × 1,2432 |
| İki önceki yıl sonu (ör. 2023) | Aralık 2024 | ÷ 1,4438 | × 1,6272 |
| Üç önceki yıl sonu (ör. 2022) | Aralık 2023 | ÷ 1,6477 | × 2,3494 |
| 2021 ve öncesi | ham, TMS 29 öncesi | gerek yok | karşılaştırılamaz; yalnızca kâr/zarar işareti için kullan |
Faktörler TÜİK'in Aralık yıllık TÜFE değişimlerinden zincirlenir: 2023 %64,77, 2024 %44,38, 2025 %30,89; Aralık 2025 → Eylül 2026 %24,32. Yeni bir dönemde tabloyu aynı mantıkla güncelle: faktör = her ara yıl için (1 + Aralık yıllık değişimi) × (1 + son dönemin "bir önceki yılın Aralık ayına göre" değişimi).
Yani "eski yıl sonları ham gelir" varsayımı yanlıştır: AEFES'in İş Yatırım'daki 2024 kârı (17,17 milyar TL) haberlerde de "2024'te açıklanan" diye geçer, ama aslında 2025 raporundaki karşılaştırmalı rakamdır; açıklanan ham kâr 13,12 milyar TL'dir.
**Doğrulama (zorunlu):** Fintables'ın düzeltilmiş tablolarında bütün yıllar son dönemin parasıyladır. Her eski yıl için Fintables değeri ÷ İş Yatırım değeri yukarıdaki "son dönemin parasına taşımak için" sütunuyla tutmalı (±%1; ör. işletme nakit akışıyla kontrol et). Tutmazsa oranı o şirkete özgü faktör olarak kullan ve raporda belirt.

**3.8 FAVÖK tanımı.** FAVÖK'ü her şirkette ve her dönemde aynı formülle hesapla: faaliyet kârı (3DF) + amortisman (4B). Bu FAVÖK TFRS 16 sonrasıdır (kira giderini içermez, kullanım hakkı amortismanı geri eklenir); tutarlı olması için net borçta kira yükümlülükleri finansal borçla birlikte kalır (İş Yatırım 2AA ve 2BA kira yükümlülüklerini içerir). Bu formüldeki faaliyet kârı esas faaliyetlerden diğer gelir ve giderleri (3DD, 3DE; vade farkı, ticari kur farkı, karşılıklar) içerir. Fintables'ın FAVÖK'ü bu kalemleri dışarıda bırakır (Eylül 2026 verisiyle MGROS, SISE ve BIMAS'ta FD/FAVÖK farkını %1 içinde açıkladı; SISE'de kalem net gelir olduğu için Fintables değeri daha yüksek); kalemlerin büyük olduğu şirketlerde (ör. vadeli alımla çalışan perakendeciler) iki değer çok sapabilir. 3.4'teki tanım farkı kontrolü bunu yakalar. Özet sayfalardaki ve aracı kurum raporlarındaki FAVÖK tanımları birbirini tutmayabilir; onları yalnızca çapraz kontrol için kullan. Tarihsel FD/FAVÖK değerleri de bu formülle hesaplanır (3.4); sektör medyanı Fintables'ın tanımıyla geldiği için sektör kıyasında şirketin Fintables değeri kullanılır.

**3.9 Döviz bazlı şirketlerde İş Yatırım rakamları.** Fonksiyonel para birimi döviz olan şirketlerde TMS 29 uygulanmaz, ama İş Yatırım servisi yıl sonu TL rakamlarını yine de şişirir ve faktör şirketten şirkete değişir: en son yıl sonu son dönem faktörüyle (÷ 1,2432), daha eski yıl sonları şirkete göre farklı oranlarla (testte 2024 için THYAO 1,134, ENKAI 1,303, EREGL 1,309; 2023 sütunları ham). Bu yüzden her yıl sonu için oranı Fintables'tan bul: Fintables bu şirketlerde açıklanan ham TL rakamları gösterir; oran = İş Yatırım değeri ÷ Fintables değeri (ör. işletme nakit akışıyla). O yılın bütün kalemlerini bu orana böl. Ara dönem (9 ay vb.) rakamları ham gelir. Son 12 ay = bu yılın dönemi + (son yıl sonu ÷ 1,2432) − geçen yılın aynı dönemi. Servisin `exchange=USD` seçeneği şişirilmiş TL rakamlarını kura böldüğü için şirketin kendi dolar tablolarıyla tutmaz; dolar bazlı veri gerekiyorsa şirketin açıkladığı USD tablolarını (KAP, yatırımcı sunumu) kullan.

**3.10 Enflasyon muhasebesi kazancı.** KAP gelir tablosundaki "Net Parasal Pozisyon Kazançları (Kayıpları)" satırını son dönem için bul (İş Yatırım servisinde ayrı satır olarak yok; KAP raporu, bilanço haberleri veya aracı kurum değerlendirmeleri kullanılabilir). Kazancı aynı dönemin konsolide dönem kârına (3L, azınlık payları dahil) böl: parasal kazanç konsolide bir rakamdır, ana ortaklık kârına (3Z) bölmek azınlık payı yüksek şirketlerde oranı şişirir (ör. AEFES 9A26: 3L'ye göre %73, 3Z'ye göre %141). Kazanç bu kârın %50'sinden fazlaysa raporun başına "Kârın çoğu enflasyon muhasebesi kazancı" uyarısı koy ve F/K'yı bu kazanç hariç de göster: F/K ÷ (1 − kazanç ÷ net kâr). Bu değer vergi etkisini yok saydığı için yaklaşıktır ve puana girmez. Oranı JSON'a `parasal_kazanc_orani` olarak yaz (kayıpsa 0); betik uyarıyı kendisi üretir. İstisna 1: kâr kalitesi oranı (3.13) 0,8 ve üstündeyse uyarı verilmez ve kazanç hariç F/K gösterilmez; betik yalnızca bilgi notu yazar. Kazanç kârın %100'ünü aşarsa kazanç hariç şirket zarardadır; betik bu durumda kazanç hariç F/K yerine "kazanç hariç zarar" yazar. İstisna 2 (negatif işletme sermayesi; yalnızca faaliyet kârı pozitifse geçerlidir, faaliyet zararında istisna uygulanmaz ve 3.13'teki faaliyet zararı kuralı işler): kısa vadeli ticari borçlar (2AAGAA) stoklar (1AF) ile ticari alacakların (1AC) toplamını aşıyorsa `"negatif_isletme_sermayesi": true` yap. Bu şirketlerde (ör. gıda perakendecileri: BIMAS'ta kazanç kârın %84'ü) parasal kazanç büyük ölçüde tedarikçi finansmanından doğan yapısal bir kazançtır; betik uyarı yerine bilgi notu yazar ve kazanç hariç F/K'yı yalnızca üst sınır olarak gösterir. Net parasal borç pozisyonu yüksek şirketlerde parasal kazancın karşılığı enflasyonla şişen faiz ve kur giderleridir; vergi öncesi kâr faaliyet kârı düzeyindeyse bu iki kalem birbirini büyük ölçüde götürür ve kazancı tek başına çıkarmak kârı olduğundan düşük gösterir (ör. FROTO: kazanç net kârın %88'i, faaliyet kârı ÷ vergi öncesi kâr 1,01).

**3.11 Hukuki ve yönetim riski.** Şirkete veya hâkim ortağına kayyum (TMSF dahil) atanmışsa, şirket ya da hâkim ortağı hakkında son 12 ayda SPK suç duyurusu veya işlem yasağı kararı varsa, payda Borsa İstanbul tedbiri (brüt takas, tek fiyat, kredili işlem veya açığa satış yasağı) uygulanıyorsa ya da işlem sırası kapatılmışsa JSON'da `"hukuki_risk": true` yap ve nedenini `hukuki_risk_aciklama` alanına kısaca yaz. Betik puanı hesaplar ama geçersiz sayar ve bandı "Değerlendirilemez" yapar. Bu durumda finansal tablolar şirketin gerçek durumunu göstermeyebilir; rapor riskin kaynağını en üstte açıklar. Yalnızca bir grup şirketi hakkında karar varsa ve şirket o şirketin hâkim ortağı değilse kural uygulanmaz, ama raporda not edilir.

**3.11b Yönetim riski.** 3.11'deki koşullar yoksa ama son 12 ayda hâkim ortak, yönetim kurulu başkanı veya üst yönetim hakkında bir adli soruşturma kapsamında tedbir kararı verilmişse (mal varlığı tedbiri veya dondurma, yurt dışına çıkış yasağı, gözaltı, tutuklama, adli kontrol) ya da şirketin kendisi hakkında adli tedbir kararı verilmişse JSON'da `"yonetim_riski": true` yap ve kısa nedenini `yonetim_riski_aciklama` alanına yaz. Tedbir sonradan kaldırılmış olsa da kural son 12 ay boyunca uygulanır, çünkü soruşturma sürüyor olabilir. Betik puanı geçerli sayar, raporun başına "Yönetim riski" uyarısı koyar ve bandı en fazla "İzle" yapar. Kapsam: şirketin kendisi, hâkim ortağı (holdingse holdingin kendisi), şirketin ve hâkim ortağın yönetim kurulu başkanı, yönetim kurulu üyeleri ve genel müdürü/CEO'su. Bağlı ortaklıkların ya da grup şirketlerinin yöneticileri kapsam dışıdır (ör. Koç'a bağlı Divan'ın genel müdürünün Ekim 2025'te şüpheli sıfatıyla ifade vermesi KCHOL için yönetim riski değildir); bunları notlarda belirt. Yalnızca idari para cezası, hakkında karar olmayan basın haberi, tedbir kararı olmadan "şüpheli" sıfatıyla ifade verme veya şirketin yalnızca yatırımcı olarak etkilendiği bir dosya (ör. tasfiyedeki bir fonda yatırımı olması) da bu kural için yeterli değildir; bunları notlarda belirt. Hâkim ortak veya yönetim hakkında arama yaparken 2. adımdaki hukuki risk taramasına "yurt dışı çıkış yasağı", "gözaltı" ve "mal varlığı tedbiri" terimlerini de ekle.

**3.12 Bayat veri.** Son bilanço döneminin sonundaki kapanış fiyatını bul ve bugünkü fiyatla karşılaştır; değişimi yüzde olarak `donem_sonrasi_fiyat_degisimi` alanına yaz (sermaye değişikliği olduysa fiyatı düzelt). Ayrıca bir sonraki dönemin tablosu yasal süresi geçtiği halde açıklanmadıysa `"tablo_gecikti": true` yap. Yasal süreler, konsolide tablolar için dönem sonundan itibaren: 3 ve 9 ay 40 gün, 6 ay 60 gün, yıllık 70 gün (konsolide olmayanlarda 10 gün kısa). Fiyat %50'den fazla düştüyse ya da tablo gecikmişse betik "Veri güvenilirliği düşük" uyarısı verir ve bandı en fazla "İzle" yapar: çöküşten önceki rakamlar şirketi olduğundan ucuz gösterir.
**Dönem sonrası önemli işlem (bilgi, v3.3).** Bilanço döneminin sonundan bugüne, toplam varlıkların %10'unu aşan bir bağlı ortaklık, iştirak ya da varlık alımı veya satışı için sözleşme imzalandıysa ya da işlem tamamlandıysa (KAP'ta "Finansal Duran Varlık Satışı", "Finansal Duran Varlık Edinimi", "Maddi Duran Varlık Satışı" bildirimleri) kısa açıklamayı `donem_sonrasi_islem` alanına yaz (ör. "Armadaş %39,1 payının satış sözleşmesi, 26.11.2026; bedel açıklanmadı"). İşlem bedeli açıklanmadıysa KAP bildirimi satılan varlığın kayıtlı değerinin aktif toplamına oranını verir; eşiği onunla ölç. Betik uyarı satırı yazar, puanı değiştirmez: tablolar işlemi henüz yansıtmaz.

**3.13 Kâr kalitesi.** Son 12 ay faaliyet kârını (3DF) son 12 ay vergi öncesi kâra (3I) böl ve `faaliyet_kari_orani` olarak yaz (vergi öncesi kâr sıfır veya negatifse `null`). Oran 0,5'in altındaysa kârın çoğu yatırım geliri, değerleme kazancı, kur farkı veya enflasyon muhasebesi kazancı gibi faaliyet dışı kalemlerden geliyor demektir; betik uyarı verir ve kâr faaliyet kârı düzeyinde olsaydı F/K'nın ne olacağını gösterir. Ayrıca son 12 ay ana ortaklık net kârını (3Z) son 12 ay vergi öncesi kâra (3I) böl ve `net_kar_vergi_oncesi_orani` olarak yaz. **Faaliyet zararı (v3.2):** Oran sıfır veya negatifse (son 12 ayda faaliyet zararı var, kârın tamamı faaliyet dışı kalemlerden geliyor; ör. MGROS 9A26: faaliyet kârı ÷ vergi öncesi kâr −2,04, kârın tamamı parasal kazanç) F/K'nın iki kalemi ve ROE, şirket zarardaymış gibi 0 puan alır ve bant en fazla "İzle" olur. Kâr faaliyetten gelmediği sürece bu kâra dayalı çarpanlar ucuzluk göstermez. PD/DD, FD/FAVÖK ve nakit kalemleri normal puanlanır. Oran 1,2'yi aşıyorsa kârın bir kısmı vergi gelirinden (çoğunlukla ertelenmiş vergi geliri) geliyor demektir (ör. EREGL: net kâr vergi öncesi kârın %161'i); betik uyarı verir ve %25 olağan vergiyle F/K'nın ne olacağını gösterir. Bu değerler yaklaşıktır ve puana girmez.
**İştirak kârı (v3.3).** Özkaynak yöntemiyle değerlenen yatırımlardan kâr payı (3HAC) olan şirketlerde son 12 ay 3HAC'yi son 12 ay vergi öncesi kâra (3I) böl ve `istirak_kari_orani` olarak yaz (vergi öncesi kâr sıfır veya negatifse `null`). Oran 0,5 ve üstündeyse kârın çoğu iştiraklerden geliyor demektir; holdinglerde bu asıl iştir ve betiğin kâr kalitesi uyarısı kaynağı "yatırım geliri, değerleme kazancı" yerine iştirak kârı olarak yazar. Bu şirketlerde asıl soru iştirak kârının nakde dönüşüp dönüşmediğidir: son 12 ayda alınan nakit temettüyü (Fintables nakit akım tablosundaki "Alınan Temettüler" satırları; işletme ve yatırım bölümlerindeki satırların toplamı, son 12 ay = bu yılın dönemi + son yıl − geçen yılın aynı dönemi) son 12 ay 3HAC'ye böl ve `istirak_nakit_orani` olarak yaz. Betik bilgi satırı yazar; puana girmez. Örnek: ARSAN'da son 12 ay iştirak kârı 929 milyon TL, vergi öncesi kârın %70'i.

**3.14 Fon yoğunlaşması.** KAP bildirimlerinden, kurucusu aynı olan yatırım fonlarının (aynı portföy yönetim şirketi) şirketteki en büyük toplam payını bul ve halka açıklık oranına böl; sonucu `fon_yogunlasma_orani` olarak yaz (ör. fonlar %10, halka açıklık %25 → 0.4; bildirim yoksa `null`). Bu fonlar SPK kararıyla işleme kapatılmış ya da tasfiyeye alınmışsa ya da portföy şirketi hakkında SPK veya adli soruşturma varsa `"fon_tasfiyede": true` yap. Oran 0,2 ve üstündeyse betik "Fon yoğunlaşması" uyarısı verir; fonlar tasfiyedeyse bandı en fazla "İzle" yapar, çünkü zorunlu satışlar dolaşımdaki payların büyük kısmını piyasaya sürebilir. Bildirimler yalnızca %5 eşiklerinde yapıldığından en son bildirimdeki oranı kullan ve tarihini raporda yaz.

**3.15 Holding iskontosu (yalnızca holdingler, bilgi).** Holdinglerin asıl değerleme ölçütü net aktif değere (NAD) göre iskontodur. Holding NAD'ını kendisi açıklıyorsa (yatırımcı ilişkileri sayfası veya sunumu) onu kullan. Açıklamıyorsa şöyle hesapla: NAD = halka açık iştiraklerin bugünkü piyasa değeri × holdingin doğrudan ve dolaylı payı + halka açık olmayan iştiraklerin holding payına düşen defter değeri (özkaynak) + holding solo net nakit (net borçsa düş). İskonto (%) = (1 − holding piyasa değeri ÷ NAD) × 100; holding NAD'ın üstünde işlem görüyorsa sonuç negatiftir (prim). `nad_iskontosu` alanına yaz, kaynağı ve tarihi `nad_kaynak` alanına kısaca yaz (ör. "şirket açıklaması, 30.09.2026" veya "kendi hesap, 6 halka açık iştirak"). Betik bilgi satırı olarak gösterir, puana girmez: tarihsel iskonto ortalaması tutarlı biçimde bulunamadığı için eşik konmadı. Raporda holdingin geçmiş iskonto aralığı biliniyorsa yanına yaz. İştiraklerin hiçbiri halka açık değilse ve holding NAD açıklamıyorsa kendi hesap tamamen defter değerlerine dayanır ve PD/DD'nin söylediğinden yeni bir şey söylemez; bu durumda `nad_iskontosu` alanını `null` bırak ve nedenini notlarda yaz (ör. ARSAN: Akedaş, Armadaş ve diğer iştirakler halka açık değil).

**3.16 Azınlık payları.** Azınlık payları (2ODA) toplam özkaynağın (2N) %20'sini aşıyorsa oranı (2ODA ÷ 2N) `azinlik_payi_orani` alanına yaz ve şunları uygula:
- *FD:* FD = piyasa değeri + net borç + azınlık payları (2ODA, son dönem). Güncel FD/FAVÖK ve tarihsel FD/FAVÖK medyanı (3.4) bu tanımla hesaplanır; güncel değer `fd_favok_tarihsel_guncel` alanına yazılır. Sektör kıyası Fintables değeriyle kalır (3.4).
- *SNA verimi:* son 12 ay SNA ÷ (piyasa değeri + azınlık payları).
- *Net borç/FAVÖK:* değişmez; borç da FAVÖK de konsolidedir.
- *F/K, PD/DD, ROE:* değişmez; hepsi ana ortaklık rakamlarıyla hesaplanır.
Betik bilgi notu yazar. Azınlık payının piyasa değeri yerine defter değerini kullanmak bir yaklaşımdır: halka açık bağlı ortaklık defter değerinin çok üstünde işlem görüyorsa FD hâlâ düşük kalır; bunu raporda not et.

**3.17 Konsolidasyon değişikliği.** Son iki tam mali yıl arasında önemli bir bağlı ortaklık konsolidasyona girdiyse ya da çıktıysa (satışların veya toplam varlıkların %15'inden fazlası; ör. AEFES'in Rusya bira operasyonları 1 Ocak 2025'te konsolidasyon dışına çıkıp finansal yatırıma dönüştü) `konsolidasyon_degisikligi: true` yap ve `konsolidasyon_aciklama` alanına kısaca yaz. Piotroski testlerinde (adım 4) şirket karşılaştırmalı proforma rakam açıklıyorsa önceki yıl için onları kullan; açıklamıyorsa kıyaslamalı testlerin (3, 5, 6, 8, 9) sonucunu yine raporla ama raporda "konsolidasyon etkili" diye işaretle. Tarihsel medyandaki eski yılların farklı bir şirket yapısını yansıttığını da not et. Betik uyarı satırı yazar, puanı değiştirmez. Eşiği ölçmek için KAP finansal raporundaki işletme birleşmeleri (edinim) ya da bağlı ortaklık satışı ve durdurulan faaliyetler dipnotunu kullan; edinilen veya çıkan şirketin varlıkları ve hasılatı orada yazar. Yalnızca nakit akım tablosundaki kontrol edinimi çıkışına ya da toplam varlıklardaki sıçramaya bakarak bayrak açma: sıçrama yeniden değerlemeden veya iştirak değer artışından da gelebilir. Dipnota ulaşılamıyorsa bayrağı açma ve raporda "konsolidasyona giren veya çıkan şirket var, büyüklüğü doğrulanamadı" diye not et (ör. ARSAN 2025: Zorlu Faktoring ve bir varlık yönetim şirketi konsolidasyona girdi).

**3.18 Halka açıklık (bilgi).** Halka açıklık oranını `halka_aciklik` alanına yüzde olarak yaz. %15'in altındaysa betik likidite notu yazar (ör. ENKAI %8): dolaşımdaki pay az olduğunda fiyat oluşumu zayıflar ve büyük alım-satımlar fiyatı sert etkileyebilir. Puana girmez. Şirketin geri aldığı kendi payları (KAP'ta "Payların Geri Alınmasına İlişkin Bildirim") sermayenin %5'ini aşıyorsa oranı raporda bilgi olarak yaz (ör. ARSAN %7,8). Piyasa değeri ve çarpanlar yine toplam pay sayısıyla hesaplanır: tarihsel değerler (HisseTekil `PD`) ve sektör değerleri (Fintables) toplam payla geldiği için yalnızca güncel değeri dolaşımdaki payla hesaplamak aynı kaynak ilkesini (3.4) bozar ve şirketi olduğundan ucuz gösterir.

**3.19 Dönem içi seyrelme.** Piotroski'nin 7. testi son iki tam yıla bakar ve bu yılki seyrelmeyi görmez. Son tam yıl sonundan bugüne bedelli sermaye artırımı, tahsisli satış veya paya dönüştürülebilir tahvil dönüşümüyle pay sayısı en az %2 arttıysa ya da böyle bir artırım için yönetim kurulu kararı alınmışsa (KAP'ta "Sermaye Artırımı - Azaltımı İşlemlerine İlişkin Bildirim"; HisseTekil `SERMAYE` alanındaki değişim de ipucudur) `"donem_ici_seyrelme": true` yap, kısa açıklamayı `donem_ici_seyrelme_aciklama` alanına yaz ve Piotroski'nin 7. testini başarısız say (JSON'daki `piotroski` değerini buna göre ver). Bedelsiz artırım ve pay bölünmesi seyrelme değildir. Örnek: SASA 2026'da tahvil dönüşümüyle sermayesini 43,8'den 52,5 milyar TL'ye çıkardı ve hâkim ortağa 7,185 milyar TL'lik tahsisli bedelli artırım kararı aldı.

**3.20 Bankalar.** BDDK kararıyla TMS 29 uygulamayan bankaların tabloları ham gelir: 3.7'deki faktörler uygulanmaz, son 12 ay ve tarihsel değerler doğrudan tablolardan hesaplanır. İş Yatırım'da `financialGroup=UFRS` kullan; kalem kodları: 1Z aktif toplamı, 2O özkaynaklar, 3Z net dönem kârı. Bankalar finansal şirket yoluyla puanlanır. Takipteki kredi oranı ve sermaye yeterlilik oranı bulunursa raporda bilgi olarak göster; puana girmez.

## 4. Kriterler ve veri tanımları
Betik bütün eşikleri kendi içinde uygular. Oran kıyaslarında ortak ölçek: oran = güncel değer ÷ kıyas medyanı; ≤0,6 → %100, 0,6–0,8 → %80, 0,8–1,0 → %60, 1,0–1,2 → %40, 1,2–1,5 → %20, >1,5 → %0 (üst sınır dahil). Kalem puanı = maksimum puan × yüzde. Toplam puan yarım yukarı yuvarlanır (54,5 → 55).

**F/K (12 = tarihsel 6 + sektör 6), FD/FAVÖK (12 = 6 + 6), PD/DD (11 = 5,5 + 5,5).** Zarar eden ya da FAVÖK'ü negatif şirkette ilgili çarpan 0 puan alır.

**ROE (15).** Mutlak: ≥%30 → %100, %20–30 → %80, %15–20 → %60, %10–15 → %40, %5–10 → %20, <%5 → %0 (7,5 puan). Sektöre göre, ROE ÷ sektör medyanı: ≥1,5 → %100, 1,2–1,5 → %80, 1,0–1,2 → %60, 0,8–1,0 → %40, 0,5–0,8 → %20 (7,5 puan). ROE negatifse 0. Döngüsel zirve bayrağı açıksa normalize kârla hesapla.

**Piotroski F-Skoru (15).** Aşağıdaki 9 testin her biri sağlanırsa 1 puan. Karşılaştırma: son iki tam mali yıl; bu, Piotroski'nin yıllık tablolarla çalışan özgün yöntemidir. Her yılın oranlarını o yılın kendi tablosundaki kalemlerle hesapla; oranlar birimsiz olduğundan enflasyon düzeltmesi gerekmez. Veriyi İş Yatırım servisinden al (döviz bazlı şirketlerde şirketin USD tablolarından). Puan: 8–9 → %100, 7 → %80, 6 → %60, 5 → %40, 4 → %20, 0–3 → %0.
1. Aktif kârlılığı (net kâr ÷ toplam varlık) pozitif
2. İşletme faaliyetlerinden nakit akışı pozitif
3. Aktif kârlılığı bir önceki döneme göre arttı
4. İşletme nakit akışı net kârdan büyük
5. Uzun vadeli finansal borç ÷ toplam varlık azaldı
6. Cari oran (dönen varlık ÷ kısa vadeli yükümlülük) arttı
7. Bedelli sermaye artırımı veya yeni pay ihracı yok (bedelsiz sayılmaz)
8. Brüt kâr marjı arttı
9. Aktif devir hızı (satışlar ÷ toplam varlık) arttı
Hangi testlerin sağlandığını raporda tek satırda listele (ör. "1✓ 2✓ 3✗ …").

**Serbest nakit akışı (13).** SNA = işletme faaliyetlerinden nakit akışı − maddi ve maddi olmayan duran varlık alımları (CAPEX), yani 4C + 4CAI. İstisna (imtiyaz kuralı): en son dönemde diğer yatırım faaliyetlerinden nakit (4CAJ) negatifse önce bunun ne kadarının finansal yatırım olduğunu düş: düzeltilmiş tutar = |4CAJ| − finansal yatırım düzeltmesi − şirket ve pay alımları. Finansal yatırım düzeltmesi, aynı dönemdeki finansal yatırım artışı (1AB + 1BC, dönem sonu eksi önceki yıl sonu; artış yoksa 0) ile Fintables nakit akım tablosunun yatırım bölümündeki finansal varlık alımlarından ("Türev Araçlardan Nakit Çıkışları" ve "Başka İşletmelerin veya Fonların Paylarının veya Borçlanma Araçlarının Edinimi için Nakit Çıkışları" satırlarının toplamı) büyük olanıdır (ikisi çoğunlukla aynı alımı gösterir, toplanmaz). Şirket ve pay alımları aynı bölümdeki "Bağlı Ortaklıkların Kontrolünün Elde Edilmesine Yönelik Alışlara İlişkin Nakit Çıkışları", "Bağlı Ortaklıklarda İlave Pay Alımlarına İlişkin Nakit Çıkışları" ve iştirak veya iş ortaklığı pay alımı satırlarıdır; satır yoksa 0 al. Düzeltilmiş tutar sabit sermaye yatırımlarından (|4CAI|) büyükse yatırımların çoğu sabit sermaye kaleminin dışında yapılıyor demektir (ör. elektrik dağıtımı, otoyol, havalimanı gibi imtiyaz yatırımları). Bu durumda SNA'yı yatırım faaliyetlerinin tamamıyla hesapla: 4C + 4CAK. Fazla nakdini finansal varlıklara yatıran şirketler finansal yatırım düzeltmesi sayesinde, şirket satın alan şirketler de alım düzeltmesi sayesinde bu kurala takılmaz: şirket alımları olağan yolda da (4C + 4CAI) SNA'ya girmez ve tek bir alım imtiyaz yatırımı sayılmamalıdır (ör. ARSAN 9A26: 936 milyon TL'lik diğer yatırım çıkışının 637 milyonu bağlı ortaklık ek pay alımı, 299 milyonu türev; düzeltmesiz kuralla SNA verimi −%15,9, düzeltmeyle %1,0). **Kira ödemeleri (her şirkette):** SNA'dan kira anapara ödemelerini de düş: Fintables nakit akım tablosundaki "Kira Sözleşmelerinden Kaynaklanan Borç Ödemelerine İlişkin Nakit Çıkışları" satırı (son 12 ay = bu yılın dönemi + son yıl − geçen yılın aynı dönemi; TMS 29 uygulayan şirketlerde Fintables rakamları zaten son dönemin parasıyladır, döviz kullananlarda ham). TFRS 16 kira ödemelerini finansman faaliyetlerine koyduğu için düşülmezse havayolu, perakende ve telekom şirketlerinin SNA'sı olduğundan güçlü görünür (ör. THYAO: kira öncesi verim %18,5, kira sonrası −%4,9). Satır yoksa 0 al. Kira öncesi verimi `sna_kira_oncesi_verimi` alanına bilgi olarak yaz. Aynı tanımı istikrar hesabındaki 3 yıl için de kullan ve raporda hangi tanımın kullanıldığını belirt. Verim = son 12 ay SNA ÷ piyasa değeri (azınlık payı kuralı uygulanıyorsa ÷ (piyasa değeri + azınlık payları), 3.16): ≥%10 → %100, %7–10 → %80, %5–7 → %60, %3–5 → %40, %0–3 → %20, negatif → %0 (8 puan). İstikrar: son 3 yılda SNA'nın pozitif olduğu yıl sayısı: 3 → %100, 2 → %60, 1 → %20, 0 → %0 (5 puan). Büyüme yatırımı bilgisi: son 12 ayda sabit sermaye yatırımı (|4CAI|) amortismanın (4B) 2 katını aşıyorsa bakım SNA'sını da hesapla: işletme nakit akışı − amortisman (4C − 4B, bakım yatırımı amortismana eşit varsayılır). Verimini (÷ piyasa değeri, yüzde) JSON'a `sna_bakim_verimi` olarak yaz; betik bilgi satırı olarak gösterir, puana girmez.

**Net borç tanımı.** Net borç = 2AA + 2BA − 1AA − 1AB. Uzun vadeli finansal yatırımlar (1BC) normalde düşülmez; ancak dipnotta bunların önemli kısmının likit borçlanma araçları (devlet tahvili, eurobond, vadeli mevduat) olduğu görülüyorsa o kısmı da düş ve raporda belirt (ör. ENKAI'nin uzun vadeli menkul kıymet portföyü). İştirak payları, fonlar ve gayrimenkul yatırımları düşülmez. Dipnotu doğrulayamadıysan düşme, not et.

**Net borç/FAVÖK (12).** Net nakit (net borç ≤ 0) → %100, <1 → %80, 1–2 → %60, 2–3 → %40, 3–4 → %20, ≥4 → %0; FAVÖK negatifken net borç varsa %0. Fonksiyonel para birimi döviz olan şirketlerde oranı şirketin kendi para birimindeki rakamlarla hesapla (yatırımcı sunumu, KAP sonuç açıklaması veya aracı kurum değerlendirmesi); TL'ye çevrilmiş tablolarda net borç dönem sonu kurla, FAVÖK ortalama kurla çevrildiği için oran şişer. TL bazlı oranı raporda karşılaştırma için göster. Kaynak sırası (v3.2): (1) şirketin kendi açıkladığı döviz bazlı net borç ve FAVÖK (yatırımcı sunumu, KAP sonuç açıklaması); (2) kendin hesapla: dönem sonu net borcu (TL) dönem sonu TCMB döviz alış kuruna böl, son 12 ay FAVÖK'ünü çeyrek çeyrek hesaplayıp her çeyreği o çeyreğin ortalama kuruna böl ve topla; (3) ikisi de yapılamıyorsa TL bazlı oranı kullan. Kullandığın yolu `net_borc_favok_kaynak` alanına yaz (`"sirket"`, `"hesap"`, `"tl"`); döviz bazlı şirkette `"tl"` yazılırsa ya da alan boş bırakılırsa betik uyarı verir, çünkü TL değer kaybettiğinde net borç dönem sonu kurla, FAVÖK ortalama kurla çevrildiği için TL oranı döviz oranından yüksek çıkar.

**Kâr istikrarı (6).** Son 5 tam yılın kaçında net kâr edildi: 5 → %100, 4 → %67, 3 → %33, ≤2 → %0.

**Temettü sürekliliği (4).** Kâr istikrarındaki son 5 tam mali yılın (ör. 2026'da 2021–2025) kaçının kârından nakit temettü dağıtıldı. Bir yılın kârı genellikle ertesi yıl dağıtıldığı için pratikte içinde bulunulan yıl dahil son 5 takvim yılının (2026'da 2022–2026) kaçında ödeme yapıldığına bak. İçinde bulunulan yılın temettüsü ödenmişse ya da genel kurulda onaylanıp ödeme tarihi belirlenmişse sayılır. Puan: 5 → %100, 4 → %75, 3 → %50, 1–2 → %25, 0 → %0.

## 5. Bant ve veto kuralları
- 75–100: **Güçlü aday** (detaylı incelemeye değer)
- 55–74: **İzle**
- 0–54: **Fırsat yok**
- **Değerlendirilemez**: hukuki veya yönetim riski var (3.11); puan geçersiz

Kalibrasyon: her kriterde sektör ve kendi geçmiş ortalamasında olan bir şirket yaklaşık 54 puan alır; 55 "ortalamanın biraz üstü" çizgisidir. 75 ve üstü, kriterlerin çoğunda belirgin şekilde ortalamanın üstünde olmayı gerektirir. Toplam bir bant sınırına 1 puandan yakınsa raporda "sınırda" diye belirt. Betik ayrıca bir eşiğe %5'ten yakın kalemleri "Sınırda kalem" notuyla ve eşiğin öbür yanındaki puanıyla listeler; bunları raporun notlarına aktar.

Veto kuralları (betik uygular):
- Hukuki veya yönetim riski (3.11) → Değerlendirilemez (diğer bütün kuralların önüne geçer)
- Özkaynak negatif → Fırsat yok
- Bayat veri (3.12) → en fazla İzle
- Tasfiyedeki fonlarda yoğunlaşma (3.14) → en fazla İzle
- Yönetim riski (3.11b) → en fazla İzle
- Son 4 çeyrekte net zarar → en fazla İzle
- Net borç/FAVÖK puanı 0 → en fazla İzle
- Piotroski F-Skoru ≤ 2 → en fazla İzle

- Faaliyet zararı (3.13; faaliyet kârı ÷ vergi öncesi kâr ≤ 0) → en fazla İzle

**Duyarlılık (v3.2):** Betik, eşiğe %5'ten yakın bütün kalemler eşiğin öbür yanına geçseydi toplamın hangi aralıkta olacağını hesaplar. Bu aralık başka bir banda taşıyorsa "Bant duyarlı" uyarısı verir; bant değişmez ama raporun en üstüne yazılır.

Betik vetoları yalnızca bandı gerçekten düşürdüklerinde "VETO" olarak yazar; puan zaten tavanın altındaysa koşulu "bandı değiştirmedi" notuyla gösterir.

## 6. Betiği çalıştır
Betiği (bu dosyanın sonunda) `puanla.py` olarak kaydet. Ham verileri `girdi.json` dosyasına yaz ve `python3 puanla.py girdi.json` çalıştır. Birden fazla şirket için JSON'u liste olarak ver. Alanlar:

```json
{
  "kod": "KOD", "finansal": false, "doviz_bazli": false,
  "fk": 0, "fk_tarihsel_degerler": [], "fk_sektor_medyan": 0, "fk_sektor_n": null,
  "fd_favok": 0, "fd_favok_tarihsel_degerler": [], "fd_favok_sektor_medyan": 0, "fd_favok_sektor_n": null,
  "pddd": 0, "pddd_tarihsel_degerler": [], "pddd_sektor_medyan": 0, "pddd_sektor_n": null,
  "roe": 0, "roe_sektor_medyan": 0, "sektor_zarar_orani": 0,
  "sektor_sirket_sayisi": 0, "sektor_karli_sayisi": 0,
  "piotroski": 0,
  "sna_verimi": 0, "sna_kira_oncesi_verimi": 0, "sna_pozitif_yil": 0,
  "net_borc_favok": 0, "net_borc_favok_kaynak": "tl", "net_nakit": false, "favok_negatif": false,
  "karli_yil_5": 0, "temettu_yil_5": 0,
  "ozkaynak_negatif": false, "son12ay_zarar": false,
  "parasal_kazanc_orani": 0, "faaliyet_kari_orani": 0,
  "donem_sonrasi_fiyat_degisimi": 0, "tablo_gecikti": false,
  "hukuki_risk": false, "hukuki_risk_aciklama": null,
  "yonetim_riski": false, "yonetim_riski_aciklama": null,
  "fon_yogunlasma_orani": null, "fon_tasfiyede": false
}
```
Şablondaki `0` değerleri yer tutucudur; gerçek değeri yaz, bulunamazsa `null` bırak (`*_sektor_n` alanına `0` yazmak o sektör kalemini hariç tutar). Tarihsel ve sektör alanları (v3.1): `fk_tarihsel_degerler`, `fd_favok_tarihsel_degerler`, `pddd_tarihsel_degerler` (yıllık değer listeleri; verilirse betik uç yılları ayıklar ve medyanı kendisi hesaplar, `*_tarihsel_medyan` alanının yerine geçer); `sektor_sirket_sayisi`, `sektor_karli_sayisi` (3.5, 3.6). v3.2 alanları: `fk_sektor_n`, `fd_favok_sektor_n`, `pddd_sektor_n` (3.5, çarpan başına medyana giren değer sayısı); `net_borc_favok_kaynak` (adım 4, `"sirket"` / `"hesap"` / `"tl"`). `haric` alanı bir kalemi elle hariç tutmak içindir (ör. `{"fd_favok_sektor": "sektörde FD/FAVÖK verisi yok"}`); anahtarlar `fk_tarihsel`, `fk_sektor`, `fd_favok_tarihsel`, `fd_favok_sektor`, `pddd_tarihsel`, `pddd_sektor`. Hariç kalemler eksik sayılmaz, kalan puan ölçeklenir.
İsteğe bağlı alanlar (aynı kaynak ilkesi, 3.4): `fk_tarihsel_guncel`, `fk_sektor_guncel`, `fd_favok_tarihsel_guncel`, `fd_favok_sektor_guncel`, `pddd_tarihsel_guncel`, `pddd_sektor_guncel`. Bilgi alanları (puana girmez): `sna_bakim_verimi` (adım 4, serbest nakit akışı); holdinglerde `banka_konsolide`, `holding_net_nakit`, `holding_net_nakit_aciklama` (adım 1), `nad_iskontosu`, `nad_kaynak` (3.15); `azinlik_payi_orani` (3.16, oran olarak: %48 → `0.48`); `konsolidasyon_degisikligi`, `konsolidasyon_aciklama` (3.17); `doviz_bazli` (adım 1); `dongusel_zirve` (3.3); `negatif_isletme_sermayesi` (3.10); `net_kar_vergi_oncesi_orani`, `istirak_kari_orani`, `istirak_nakit_orani` (3.13); `donem_sonrasi_islem` (3.12); `halka_aciklik` (3.18); `donem_ici_seyrelme`, `donem_ici_seyrelme_aciklama` (3.19); `sna_kira_oncesi_verimi` (adım 4).
Yüzde değerleri yüzde olarak yaz (ROE %24,8 → `24.8`; oran 0,30 → `sektor_zarar_orani: 0.3`). Döngüsel zirve bayrağı açıksa `fk`, `fd_favok` ve `roe` alanlarına normalize değerleri yaz.

## 7. Rapor
Sonucu sohbette şu düzende ver:

**[KOD] – Şirket adı** | Sektör | Fonksiyonel para birimi | Veri dönemi | Fiyat ve tarih

(Varsa en üstte uyarılar: "Hukuki veya yönetim riski – puan geçersiz", "Bant duyarlı", "Faaliyet zararı", "Yönetim riski", "Veri güvenilirliği düşük", "Döngüsel zirve – normalize kâr kullanıldı", "Kârın çoğu enflasyon muhasebesi kazancı", "Kâr kalitesi düşük", "Kârın bir kısmı vergi gelirinden", "Fon yoğunlaşması", "Konsolidasyon değişikliği", "Dönem içi seyrelme", "Dönem sonrası önemli işlem")

| Grup | Kriter | Değer | Kıyas (tarihsel / sektör medyanı) | Puan |
|---|---|---|---|---|
| Değerleme | F/K | | | /12 |
| Değerleme | FD/FAVÖK | | | /12 |
| Değerleme | PD/DD | | | /11 |
| Kârlılık ve kalite | ROE | | | /15 |
| Kârlılık ve kalite | Piotroski F-Skoru | x/9 | | /15 |
| Nakit ve bilanço | Serbest nakit akışı | | | /13 |
| Nakit ve bilanço | Net borç/FAVÖK | | | /12 |
| İstikrar | Kâr istikrarı | x/5 yıl | | /6 |
| İstikrar | Temettü sürekliliği | x/5 yıl | | /4 |
| | **Toplam** | | | **/100** |

**Bant:** Güçlü aday / İzle / Fırsat yok / Değerlendirilemez (veto uygulandıysa hangisi). Değerlendirilemez durumunda tabloyu yine göster ama toplamın yanına "geçersiz" yaz.

- **Öne çıkanlar:** 2–3 madde
- **Riskler ve notlar:** uygulanan veri güvenilirliği kuralları (3.1–3.20) ve sonuçları, azınlık payı kuralı uygulandıysa azınlıksız FD/FAVÖK ve SNA verimi, kira öncesi SNA verimi, tarihsel medyandan çıkarılan uç yıllar, hariç tutulan sektör kalemleri ve nedeni, düşük halka açıklık, TMS 29 etkisi, tek seferlik kalemler, döviz bazlı oran kullanıldıysa TL bazlı karşılığı, Piotroski test dökümü, betiğin "Sınırda kalem" notları, bakım SNA verimi (varsa), holdinglerde solo net nakit ve NAD iskontosu, eksik veya çelişkili veriler
- **Kaynaklar:** kullanılan sayfalar

**Kısaca:** Raporu, teknik bilgisi olmayan bir okuyucunun da durumu anlayabileceği 2–3 cümlelik sade bir özetle bitir. Özet şu üç soruyu cevaplar:
1. Bulunan verilere göre şirket şu an ne durumda: kârına ve varlıklarına göre ucuz mu pahalı mı, kâr asıl işten mi geliyor, borcu ağır mı?
2. En önemli risk ya da uyarı ne?
3. Bant pratikte ne anlama geliyor ve okuyucu bir sonraki adımda neyi takip etmeli (ör. bir sonraki bilanço, süren bir hukuki süreç, borcun seyri)?

Yazım kuralları:
- Kısaltma ve teknik terim kullanma: "F/K" yerine "kârına göre fiyatı", "FAVÖK" yerine "faaliyetlerden elde ettiği nakit kâr", "net parasal pozisyon kazancı" yerine "enflasyon muhasebesinden gelen kâğıt üstü kâr" yaz.
- Yalnızca tablodaki puanlara ve notlara dayan; yeni bilgi ekleme, tabloyla çelişme.
- Al, sat, tut, hedef fiyat, "kaçırılmaz fırsat" gibi yönlendirici ifadeler kullanma. "Güçlü aday" bandı "alınmalı" değil, "detaylı incelemeye değer" demektir; "Fırsat yok" bandı "satılmalı" değil, "bu ölçütlere göre ucuz ve sağlam görünmüyor" demektir.
- "Değerlendirilemez" bandında rakamlardan değil, riskin kendisinden söz et.

Örnek (MGROS, 63, İzle): "Şirket asıl işinden şu an zarar ediyor; tablolardaki kârın tamamı enflasyon muhasebesinden gelen kâğıt üstü bir kazanç. Buna karşılık borcu az ve nakit üretiyor, bu yüzden puanı orta seviyede. Asıl işinin yeniden kâra geçip geçmediğini bir sonraki bilançoda görmek gerekir."

Son satır: "Bu bir analizdir, yatırım tavsiyesi değildir."

Birden fazla şirket verildiyse her biri için ayrı rapor yaz, sonunda puana göre sıralanmış kısa bir özet tablo ekle (Kod | Toplam | Bant).

## 8. İsteğe bağlı rapor kartı
Rapor sohbette bittikten sonra tek cümleyle sor: "Bu raporu paylaşılabilir tek sayfalık bir kart olarak da hazırlayayım mı?" Kullanıcı istemezse kart üretme; analiz zaten uzun sürer. Kart, ortamın desteklediği biçimde tek bir HTML sayfasıdır (yapıt / artifact); bu destek yoksa sormayı atla. Birden fazla şirkette her şirkete ayrı kart yapılır.

Kart yalnızca rapordaki bilgileri taşır: yeni veri toplanmaz, yeni yorum eklenmez, rakamlar rapor ve betik çıktısıyla birebir aynıdır. Yukarıdan aşağıya:
1. **Başlık:** hisse kodu (büyük), şirket adı; sektör, fonksiyonel para birimi, veri dönemi, fiyat ve fiyat tarihi.
2. **Puan:** toplam puan büyük yazıyla ve bant etiketi. Yanında 0–100 ölçek: 55 ve 75 bant sınırları işaretli, şirketin puanı bir çizgiyle, betiğin duyarlılık aralığı varsa gölgeyle gösterilir. Vetolar ve "bandı değiştirmedi" notları ölçeğin altında tek satırda.
3. **Uyarılar:** rapordaki üst uyarılar, her biri kısa bir etiket ve bir cümleyle.
4. **9 kriterlik döküm:** dört grup başlığı (grup puanı / grubun alınabilir puanı); her kriterde değer, kıyas medyanları, puan / maksimum ve puanla orantılı küçük bir çubuk. 0 alan kalemlerde neden (ör. "faaliyet zararı"), hariç kalemlerde "hariç" ve nedeni yazılır. Altında toplam satırı (kazanılan / mevcut puan ve 100'e ölçekli toplam).
5. **Öne çıkanlar:** rapordaki 2–3 madde, her biri kısa bir etiketle; olumsuzlar kırmızı, olumlular yeşil etiketli.
6. **Kısaca:** rapordaki sade özet, ayrı renkli bir kutuda ve gövde metninden büyük yazıyla.
7. **Alt bilgi:** "Bu bir analizdir, yatırım tavsiyesi değildir." (belirgin), analiz tarihi, kısa kaynak listesi ve puanın `puanla.py` ile hesaplandığı.

Tasarım kuralları:
- Bant renkleri sabittir: Fırsat yok kırmızı, İzle amber, Güçlü aday yeşil, Değerlendirilemez gri. Değerlendirilemez kartında puanın yanına "geçersiz" yazılır ve uyarı en üstte, puandan önce gelir.
- Renkleri değişken (token) olarak tanımla; kart açık ve koyu temada okunur olmalı. Rakamlarda eşit genişlikli rakam kullan (`font-variant-numeric: tabular-nums`); sayılar Türkçe biçimde yazılır (31,90 TL; %3,7).
- Telefon genişliğinde tek sütuna geçmeli, yatay kaydırma olmamalı.
- Şirketin logosunu, kurumsal renklerini veya yazı tipini kullanma; kart şirketin ya da bir aracı kurumun yayını gibi görünmemeli. Al, sat, tut, hedef fiyat gibi ifadeler ve "fırsat kaçmadan" gibi yönlendirici süslemeler kullanma.
- Başlık (`<title>`) "KOD Rapor Kartı" biçimindedir.

## Ek: puanla.py

```python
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
```