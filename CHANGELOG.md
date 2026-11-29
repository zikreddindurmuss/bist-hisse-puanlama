# Değişiklik günlüğü

## 3.3.1 – 29 Kasım 2026
Eksik veri eşiği finansal şirketlere de uygulanıyor. 14 hissenin puanı ve bandı aynı (test girdisinde eşiği aşan şirket yok).
- Eksik veri eşiği oransal oldu: bulunamayan kalemler şirkete uygulanan puan evreninin %25'ini aşarsa sonuç "Yetersiz veri". Sanayi şirketlerinde evren 100 puan, eşik eskisi gibi 25 puan. Finansal şirketlerde (banka, sigorta, faktoring, leasing, banka konsolide eden holding) hesaplanmayan FD/FAVÖK, Piotroski, SNA ve Net borç/FAVÖK (52 puan) evrenden baştan çıkıyor; evren 48 puan, eşik 12 puan.
- Eski betik finansal şirketlerde eşiği hiç uygulamıyordu: F/K, PD/DD ve ROE bulunamayan bir banka yalnızca kâr istikrarı ve temettü kalemleriyle (10 puan) 100'e ölçeklenip "Güçlü aday" çıkabiliyordu. Artık "Yetersiz veri".
- README ve SKILL.md'de hesaplanmayan kalemlerin eksik veri sayılmadığı açıkça yazıldı. Bankalarda 52 puanın 25 puan eşiğini aştığı, bu yüzden her bankanın "Yetersiz veri" olması gerektiği yönündeki okuma yanlıştı: betik bu kalemleri hiçbir zaman eksik saymadı.

## 3.3.0 – 28 Kasım 2026
ARSAN (Arsan Holding) analizinde bulunan açıklar. 14 hissenin puanı ve bandı aynı (test girdisinde yeni alanlar yok); ARSAN 41 → 43, bant aynı (Fırsat yok).
- İmtiyaz kuralı (adım 4, serbest nakit akışı): diğer yatırım çıkışlarından şirket ve pay alımları (kontrol edinimi, bağlı ortaklıkta ilave pay, iştirak pay alımı) da düşülüyor. Finansal yatırım düzeltmesi bilançodaki artışla Fintables'taki türev ve finansal varlık alımı satırlarından büyük olanı. ARSAN'da 637 milyon TL'lik bağlı ortaklık pay alımı ve 299 milyon TL'lik türev çıkışı kuralı tetikleyip SNA verimini %1,0 yerine −%15,9 gösteriyordu. Şirket alımları olağan yolda da SNA'ya girmiyor. TAVHL'de son 12 ayda bu satırlar boş; etkilenmedi.
- İştirak kârı (3.13): `istirak_kari_orani` (özkaynak yöntemi kârı ÷ vergi öncesi kâr) 0,5 ve üstündeyse kâr kalitesi uyarısı kaynağı iştirak kârı olarak yazıyor. `istirak_nakit_orani` (alınan nakit temettü ÷ iştirak kârı) bilgi satırı olarak gösteriliyor. Puana girmez.
- Dönem sonrası önemli işlem (3.12): bilanço tarihinden sonra varlıkların %10'unu aşan alım veya satış `donem_sonrasi_islem` alanıyla uyarı satırına yazılıyor (ARSAN: Armadaş payının satışı). Puana girmez.
- Hukuki risk taraması: KAP'taki "SPK İşlem Yasağı Nedeniyle Pay Duyurusu" bildirimlerinin onlarca şirketi birden etiketleyen genel MKK duyuruları olduğu, tek başına 3.11'i tetiklemediği yazıldı.
- Konsolidasyon değişikliği (3.17): %15 eşiği işletme birleşmeleri dipnotuyla ölçülüyor; yalnızca varlık sıçramasına bakarak bayrak açılmıyor, doğrulanamazsa not ediliyor.
- Sektör medyanı (3.5): verisi tamamen boş satırlar rakip sayısına katılmıyor (ör. DAGHL).
- NAD iskontosu (3.15): iştiraklerin hiçbiri halka açık değilse ve holding NAD açıklamıyorsa iskonto hesaplanmıyor; defter değeri hesabı PD/DD'ye yeni bilgi eklemiyor.
- Geri alınmış paylar (3.18): sermayenin %5'ini aşarsa raporda bilgi olarak yazılıyor; çarpanlar aynı kaynak ilkesi gereği toplam payla hesaplanmaya devam ediyor.
- README (Claude Code kurulumu): zamanlanmış `git pull --ff-only` göreviyle otomatik güncelleme (Windows, macOS, Linux), repoyu başka klasöre klonlayanlar için skill klasörünü klona bağlama (junction / symlink) ve ZIP ile yüklenen kopyanın Claude Code'da aynı adlı ikinci skill olarak görünmesi notu eklendi.
- İncelenip uygulanmayanlar: Fintables tablo kodu (3.2.2'de zaten düzeltilmişti); FAVÖK'teki diğer faaliyet gelirleri için ayrı uyarı (3.4 tanım farkı kontrolü ve 3.8 bunu kapsıyor); finans şirketi konsolide eden banka dışı holdingler için ayrı kural (adım 1'deki "payı küçük olan holdingler sanayi yoluyla" kuralı kapsıyor).

## 3.2.2 – 28 Kasım 2026
Açıklama ve veri toplama düzeltmeleri. Puanlama kuralları değişmedi; 14 hissenin puanı ve bandı aynı.
- Fintables finansal tablo kodu düzeltildi (adım 2): sayfa başlıkları "2026/9" ve alt satırda "E" olarak geldiği için eski kod hiçbir dönemi bulamıyor, kira ödemeleri ve işletme nakit akışı boş dönüyordu.
- Fintables'ın FAVÖK tanımı MGROS, SISE ve BIMAS'ta doğrulandı: esas faaliyetlerden diğer gelir ve giderler FAVÖK'e katılmıyor; üç şirkette FD/FAVÖK farkını %1 içinde açıklıyor.
- TÜFE tablosunda 2022 yıl sonu için zincirleme faktör 2,3493 yerine 2,3494 (1,4438 × 1,3089 × 1,2432).
- FD/FAVÖK tanım farkının nedeni düzeltildi (3.4, 3.8). MGROS'ta 7,75 ile 2,34 arasındaki fark kira yükümlülüklerinden değil, Fintables'ın FAVÖK'e esas faaliyetlerden diğer gelir ve giderleri (çoğunlukla vadeli alımların vade farkı) katmamasından geliyor; FD iki kaynakta aynı. Betiğin tanım farkı uyarısındaki neden metni de buna göre güncellendi.
- README "Neden var?" bölümündeki genel ifadeler kaynaklı rakamlarla düzeltildi: TMS 29 banka dışı şirketlerde 2023 yıl sonundan beri uygulanıyor; 41 borsa şirketi kayıtlarını USD ya da EUR ile tutuyor ("raporluyor" değil, tablolar TL'ye çevrilerek sunuluyor).

## 3.2.1 – 28 Kasım 2026
Kullanıcı geri bildirimleri ve ilk uçtan uca kurulum testi. Puanlama kuralları değişmedi; 14 hissenin puanı ve bandı aynı.
- Sade özet: her rapor, teknik bilgisi olmayan okuyucu için 2–3 cümlelik bir "Kısaca" bölümüyle bitiyor. Bu bölüm şirketin durumunu, en önemli riski ve takip edilmesi gerekeni anlatıyor; al, sat, tut gibi yönlendirici ifadeler kullanmıyor.
- İsteğe bağlı rapor kartı (8. adım): rapordan sonra skill, sonucu paylaşılabilir tek sayfalık bir kart olarak da hazırlamayı öneriyor. Kart yalnızca rapordaki bilgileri taşıyor ve sabit bant renkleri kullanıyor; şirket logosu ya da kurumsal renkler kullanılmıyor.
- "Toplanacaklar" listesine ve 6. adımdaki JSON şablonuna v3.2 alanları (`fk_sektor_n`, `fd_favok_sektor_n`, `pddd_sektor_n`, `net_borc_favok_kaynak`) eklendi; analizde atlanmıyorlar. Şablondaki `*_sektor_n` alanları `null` oldu, çünkü `0` yazılırsa betik sektör kalemini hariç tutuyordu.
- Betik: döviz bazlı şirkette `net_borc_favok_kaynak` boş bırakılırsa uyarı veriliyor (testte THYAO ve EREGL). Windows konsolunda "→", "≤" gibi karakterlerde çökme giderildi; çıktı artık UTF-8.
- 2.x sürümleriyle üretilmiş şirket raporları `examples/eski-2x/` klasörüne taşındı; v3.2 puanlarıyla tutmadıkları raporların başında belirtildi.
- README: Türkçe sürüm artık varsayılan (`README.md`), İngilizcesi `README.en.md`. Kurulum adımları Claude'un güncel arayüzüne göre yeniden yazıldı. Gerçek kullanım örnekleri ve örnek rapor kartı görseli eklendi. Bilinen sınırlamalara tarayıcı gereksinimi ile analiz süresi ve kullanım harcaması eklendi.
- Uçtan uca test: Release ZIP'i Claude'a yüklenip yeni bir sohbette SISE puanlatıldı. Sonuç aynı verilerle yapılan analizle birebir tuttu (42, Fırsat yok). Analiz yaklaşık 5 dakika, rapor kartı yaklaşık 2 dakika sürdü.

## 3.2.0 – 27 Kasım 2026
TAVHL, MGROS ve SISE testinde bulunan altı açık kapatıldı.
- Betik hatası düzeltildi: net parasal pozisyon kazancı dönem kârını aştığında "kazanç hariç F/K" anlamsız bir sayı (ör. 1277) veriyordu; artık "kazanç hariç şirket zararda" yazıyor.
- Çarpan başına örnek sayısı (3.5): bir çarpanın sektör medyanına giren değer 5'ten azsa o sektör kalemi hariç tutuluyor (SISE'nin sektöründe F/K medyanı yalnızca 2 kârlı şirketten 57,5 çıkıyordu). Betiğe `fk_sektor_n`, `fd_favok_sektor_n` ve `pddd_sektor_n` alanları eklendi.
- Faaliyet zararı kuralı (3.13): faaliyet kârı ÷ vergi öncesi kâr sıfır veya negatifse F/K kalemleri ve ROE 0 puan alıyor, bant en fazla "İzle" oluyor. Negatif işletme sermayesi istisnası (3.10) artık faaliyet zararını örtmüyor (MGROS).
- Tanım farkı kontrolü (3.4, 3.8): şirketin Fintables değeri kendi hesabından %30'dan fazla saparsa o çarpanın sektör kıyası yapılmıyor (MGROS FD/FAVÖK: 7,75 ve 2,34). Azınlık payı kuralı uygulanan şirketlerde FD/FAVÖK için kontrol atlanıyor. FAVÖK'ün TFRS 16 sonrası tanımı ve kira yükümlülüklerinin net borçta kalması yazıya geçirildi.
- Döviz bazlı şirketlerde Net borç/FAVÖK için kaynak sırası ve kurla hesaplama yöntemi eklendi; TL bazlı oran kullanılırsa uyarı veriliyor. Betiğe `net_borc_favok_kaynak` alanı eklendi.
- Duyarlılık: sınırdaki kalemler eşiğin öbür yanına geçseydi toplamın hangi aralıkta olacağı hesaplanıyor; aralık başka banda taşıyorsa "Bant duyarlı" uyarısı veriliyor.
- 14 hissede test edildi (`examples/test-14-hisse-v3.2.json`): MGROS 71 → 63, SISE 48 → 42, BIMAS 68 → 70; diğerlerinin puanı ve hiçbir hissenin bandı değişmedi.

## 3.1.0 – 27 Kasım 2026
On BIST 30 hissesinde bulunan 17 açık kapatıldı.
- Fonksiyonel para birimi kontrolü zorunlu (EREGL bir sanayi şirketi olduğu halde USD kullanıyor). Döviz bazlı şirketlerde İş Yatırım yıl sonu rakamları Fintables'a bölünerek ham değere döndürülüyor (3.9).
- Döngüsel zirve (3.3) üç koşulla açılıyor: son 12 ay kârı pozitif, son yılın ve son 4 yıl medyanının 2 katından fazla. Normalize kâr ortalama yerine medyanla hesaplanıyor.
- Uç yıllar (3.4): F/K'sı 50'yi, FD/FAVÖK'ü 30'u aşan yıllar tarihsel medyana girmiyor; 2'den az geçerli yıl kalırsa kalem hariç tutuluyor. Betik yıllık değer listelerini (`*_tarihsel_degerler`) alıp ayıklamayı kendisi yapıyor.
- Sektör medyanı (3.5): en az 8 rakip şartı, pay grupları tekilleştiriliyor, negatif PD/DD medyana girmiyor. Sektör ROE medyanı (3.6) yalnızca kârlı rakiplerden; kârlı rakip 5'ten azsa mutlak ROE puanı 2 ile çarpılıyor.
- İş Yatırım sütunlarının hangi parayla geldiğini gösteren TÜFE tablosu (3.7) yeniden yazıldı ve Fintables'la doğrulama zorunlu hale geldi.
- Serbest nakit akışından kira anapara ödemeleri düşülüyor (THYAO: kira öncesi %18,5, sonrası −%4,9).
- Negatif işletme sermayesi istisnası (3.10), vergi geliri uyarısı (3.13), halka açıklık notu (3.18), dönem içi seyrelme (3.19) ve bankalar (3.20) kuralları eklendi.
- Yıl sonu piyasa değerleri İş Yatırım HisseTekil servisinden alınıyor.
- Vetolar yalnızca bandı gerçekten düşürdüklerinde "VETO" olarak yazılıyor.

## 3.0.0 – 27 Kasım 2026
AEFES analizinden çıkan dersler.
- Azınlık payları (3.16): azınlık payları özkaynağın %20'sini aşarsa FD ve SNA verimi azınlık payları eklenerek hesaplanıyor.
- Konsolidasyon değişikliği (3.17): önemli bir bağlı ortaklık konsolidasyona girip çıktıysa uyarı veriliyor.
- Net parasal pozisyon kazancı (3.10) ana ortaklık kârına değil konsolide dönem kârına bölünüyor.
- Tarihsel F/K ve PD/DD yıl sonu piyasa değeri ve ham ana ortaklık rakamlarıyla kendimiz hesaplanıyor; Stockanalysis oranları yalnızca çapraz kontrol için.
- Sektör medyanından bağlı ortaklıklar ve hâkim ortak da çıkarılıyor.

## 2.9.0 – 24 Kasım 2026
- Enflasyon muhasebesi kazancı uyarısı (3.10) kâr kalitesiyle (3.13) birlikte değerlendiriliyor: faaliyet kârı ÷ vergi öncesi kâr 0,8 ve üstündeyse uyarı verilmiyor ve "kazanç hariç F/K" gösterilmiyor, yalnızca bilgi notu yazılıyor. Borcu yüksek şirketlerde parasal kazancın karşılığı enflasyonla şişen finansman giderleri; ikisi birbirini götürdüğünde kazancı tek başına çıkarmak kârı olduğundan düşük gösteriyordu (FROTO: kazanç net kârın %88'i, kazanç hariç F/K yaklaşık 64, oysa faaliyet kârı ÷ vergi öncesi kâr 1,01). Puanlar değişmedi.

## 2.8.0 – 24 Kasım 2026
- Yönetim riski kuralı (3.11b): son 12 ayda hâkim ortak, yönetim kurulu başkanı veya üst yönetim hakkında adli tedbir (mal varlığı tedbiri, yurt dışı çıkış yasağı, gözaltı, tutuklama, adli kontrol) verilmişse rapor uyarı veriyor ve bant en fazla "İzle" oluyor. Tedbir kaldırılmış olsa da 12 ay boyunca geçerli. Kayyum veya SPK yaptırımı gibi daha ağır durumlar 3.11'de kalmaya devam ediyor ("Değerlendirilemez"). Betiğe `yonetim_riski` ve `yonetim_riski_aciklama` alanları eklendi.

## 2.7.0 – 24 Kasım 2026
- Banka konsolide eden holdingler (ör. Koç, Sabancı) finansal şirket yoluyla puanlanıyor: konsolide tablolardaki finans sektörü kalemleri toplam varlıkların %10'unu aşarsa net borç, nakit akışı ve FAVÖK banka mevduat ve kredileriyle karıştığı için FD/FAVÖK, Piotroski, SNA ve Net borç/FAVÖK hariç tutuluyor. Holding solo net nakit pozisyonu bilgi satırı olarak gösteriliyor.
- Holding iskontosu (net aktif değere göre) bilgi satırı olarak eklendi; puana girmiyor. Betiğe `banka_konsolide`, `holding_net_nakit`, `holding_net_nakit_aciklama`, `nad_iskontosu` ve `nad_kaynak` alanları eklendi.

## 2.6.0 – 23 Kasım 2026
- Eski yıl sonlarının doğrulanması: İş Yatırım bazı şirketlerde eski yıl sonlarını ham değil, sonraki yılın parasına taşınmış rakamlarla gösteriyor (MAGEN'de 2024). Tarihsel hesaplarda kullanılan her yıl sonu, şirketin o yıl açıkladığı ham net kârla karşılaştırılıyor; fark varsa ham değere döndürülüyor.
- Fon yoğunlaşması kuralı: aynı portföy şirketinin fonlarının payı halka açık payların %20'sini aşarsa uyarı veriliyor; bu fonlar tasfiyede veya işleme kapalıysa bant en fazla "İzle" oluyor. Betiğe `fon_yogunlasma_orani` ve `fon_tasfiyede` alanları eklendi.

## 2.5.0 – 23 Kasım 2026
- Hukuki ve yönetim riski vetosu: şirkete veya hâkim ortağına kayyum atanmışsa, SPK suç duyurusu veya işlem yasağı varsa ya da payda borsa tedbiri uygulanıyorsa bant "Değerlendirilemez" oluyor ve puan geçersiz sayılıyor. Her analizde hukuki risk taraması zorunlu.
- Bayat veri kuralı: bilanço döneminden bu yana fiyat %50'den fazla düştüyse ya da yeni dönem tablosu yasal süresinde açıklanmadıysa "Veri güvenilirliği düşük" uyarısı veriliyor ve bant en fazla "İzle" oluyor.
- Kâr kalitesi uyarısı: son 12 ay faaliyet kârı vergi öncesi kârın yarısından azsa uyarı veriliyor ve faaliyet kârı bazlı yaklaşık F/K gösteriliyor (puana girmez). İlk taslakta yatırım faaliyeti gelirinin payı ölçülecekti; THYAO'nun nakit varlıklarından gelen faiz ve kur gelirleri yüzünden yanlış alarm verdiği için faaliyet kârı oranına geçildi.
- Betiğe yeni alanlar: `hukuki_risk`, `hukuki_risk_aciklama`, `donem_sonrasi_fiyat_degisimi`, `tablo_gecikti`, `faaliyet_kari_orani`.
- TEHOL örneği eklendi: kurallar olmadan 75 (Güçlü aday) çıkan şirket artık "Değerlendirilemez". Diğer beş örneğe yeni alanlar eklendi; hiçbirinde yeni kural tetiklenmedi, puanlar değişmedi.

## 2.4.0 – 23 Kasım 2026
- Temettü sürekliliği penceresi netleştirildi: kâr istikrarıyla aynı 5 mali yılın (ör. 2021–2025) kârından dağıtım yapılan yıllar sayılıyor. Pratikte içinde bulunulan yıl dahil son 5 takvim yılındaki ödemelere bakılıyor; bu yılın temettüsü genel kurulda onaylanıp tarihi belirlenmişse sayılıyor.
- Betik, bir eşiğe %5'ten yakın kalemleri "Sınırda kalem" notuyla ve eşiğin öbür yanındaki puanıyla listeliyor. Puanı değiştirmez.
- Büyüme yatırımı bilgisi: son 12 ay yatırımı amortismanın 2 katını aşan şirketlerde bakım SNA verimi (işletme nakdi − amortisman) bilgi satırı olarak gösteriliyor; puana girmez. Betiğe isteğe bağlı `sna_bakim_verimi` alanı eklendi.
- Skill'in kapsamı açıkça yazıldı: bir değer taramasıdır, büyüme beklentisini fiyatlamaz.
- ASELS örneği eklendi (41, Fırsat yok). Diğer örneklerin puanları değişmedi; sınırda kalem notları eklendi.

## 2.3.0 – 23 Kasım 2026
- İmtiyaz kuralı düzeltildi: diğer yatırım faaliyetlerinden önce aynı dönemdeki finansal yatırım artışı düşülüyor. Nakdini finansal varlıklarda tutan şirketler (ör. BİM) artık kurala takılmıyor.
- Aynı kaynak ilkesi: tarihsel FD/FAVÖK değerleri güncel değerle aynı formülle hesaplanıyor; sektör kıyasında şirketin Fintables değeri kullanılıyor. Betiğe isteğe bağlı `*_tarihsel_guncel` ve `*_sektor_guncel` alanları eklendi.
- Enflasyon muhasebesi kazancı uyarısı: net parasal pozisyon kazancı net kârın yarısını aşarsa rapor uyarı veriyor ve kazanç hariç F/K'yı gösteriyor (puana girmez).
- Toplam puan yarım yukarı yuvarlanıyor; Python'un varsayılan yuvarlaması bant sınırında sonucu kayan nokta hatasına bırakıyordu.
- BIMAS örneği eklendi (65, İzle). Diğer örnekler: THYAO 57 → 55, TUPRS 62 → 61, ENJSA 42 → 45.

## 2.2.0 – 23 Kasım 2026
- Döngüsel zirve normalizasyonunda ortalama yerine medyan kullanılıyor; tek bir zarar ya da zirve yılı sonucu bozmuyor.
- İmtiyaz kuralı: diğer yatırım faaliyetleri sabit sermaye yatırımlarından büyükse SNA, yatırım faaliyetlerinin tamamıyla hesaplanıyor (elektrik dağıtımı, otoyol, havalimanı gibi şirketler için).
- ENJSA örneği eklendi (42, Fırsat yok). TUPRS medyan kuralıyla 72 → 62; THYAO değişmedi (57).

## 2.1.0 – 23 Kasım 2026
- Birincil veri kaynağı İş Yatırım mali tablo servisi oldu (tam bilanço, gelir tablosu, nakit akışı; tarayıcıdan çalıştırılan JavaScript parçası `SKILL.md` içinde).
- Eski yıllar TÜİK TÜFE değişim oranları zincirlenerek son dönemin parasına taşınıyor; faktör İş Yatırım'ın kendi düzeltmesiyle doğrulanıyor.
- FAVÖK her şirkette aynı formülle hesaplanıyor: faaliyet kârı + amortisman.
- Döviz bazlı şirketlerde İş Yatırım'ın enflasyonla şişirdiği yıl sonu TL rakamlarının düzeltilmesi kuralı eklendi.
- Piotroski karşılaştırması, özgün yönteme uygun olarak son iki tam mali yıl üzerinden yapılıyor.
- Örnekler yeniden hesaplandı: THYAO 57 (değişmedi), TUPRS 71 → 72.

## 2.0.0 – 23 Kasım 2026
- Kriter sayısı 5'ten 9'a çıktı ve puanlar dört gruba bölündü: Değerleme 35, Kârlılık ve kalite 30, Nakit ve bilanço 25, İstikrar 10.
- Yeni kriterler: FD/FAVÖK, Piotroski F-Skoru, kâr istikrarı, temettü sürekliliği.
- Puanlama deterministik bir Python betiğine taşındı (`scripts/puanla.py`, `SKILL.md` içinde de gömülü).
- Veri güvenilirliği kuralları eklendi: gerçek son 12 ay, çapraz kontrol, döngüsel zirve normalizasyonu, TMS 29 için tarihsel medyan dönemi, sektör medyanı ve sektör ROE kuralları.
- Yeni veto: Piotroski F-Skoru ≤ 2 ise bant en fazla "İzle".
- Eksik veri kuralı puan ağırlığına bağlandı (eksik kalemler 25 puanı aşarsa "Yetersiz veri").
- Örnekler v2 ile yeniden hesaplandı: THYAO 66 → 57 (İzle), TUPRS 82 → 71 (Güçlü aday → İzle).

## 1.1.0 – 23 Kasım 2026
- Döviz bazlı şirket kuralı eklendi: fonksiyonel para birimi TL olmayan şirketlerde Net borç/FAVÖK, şirketin kendi para birimindeki rakamlarla hesaplanır.
- Rapordaki "Riskler ve notlar" bölümüne hangi oranın kullanıldığı bilgisi eklendi.

## 1.0.0 – 23 Kasım 2026
- İlk sürüm: 5 kriter (ROE, PD/DD, F/K, serbest nakit akışı, Net borç/FAVÖK), 100 puanlık ölçek, üç bant ve veto kuralları.
