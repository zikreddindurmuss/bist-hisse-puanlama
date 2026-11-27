# bist-hisse-puanlama

🇬🇧 [English](README.md) | 🇹🇷 **Türkçe**

Borsa İstanbul (BIST) şirketlerini 9 temel kritere göre 100 üzerinden puanlayan bir [Claude](https://claude.ai) skill'i.

> ⚠️ Bu skill bir analiz aracıdır, yatırım tavsiyesi vermez. Üretilen puanlar alım-satım kararı için tek başına yeterli değildir.

## Ne yapar?

Claude'a bir hisse kodu ya da şirket adı verdiğinizde (ör. `THYAO` veya "Tüpraş"), skill şunları yapar:

1. Şirketin tam mali tablolarını İş Yatırım'ın mali tablo servisinden çeker; çarpanları ve sektör verilerini İş Yatırım, Fintables ve Stockanalysis'ten toplar, tutarsızlıkta KAP'ı esas alır.
2. Verilere 20'yi aşkın güvenilirlik kuralı uygular ve şirketi hukuki risk açısından tarar (aşağıda).
3. Ham verileri bir JSON dosyasına yazıp deterministik bir Python betiğiyle (`scripts/puanla.py`) puanlar. Aynı veriler her zaman aynı puanı verir.
4. Toplam puana ve veto kurallarına göre bir bant verir: **Güçlü aday**, **İzle**, **Fırsat yok** ya da hukuki risk varsa **Değerlendirilemez**.
5. Sonucu kaynakları, riskleri ve veri notlarıyla birlikte tablo halinde raporlar.

Örnek çıktılar: [`examples/THYAO-2026-11-23.md`](examples/THYAO-2026-11-23.md), [`examples/TUPRS-2026-11-23.md`](examples/TUPRS-2026-11-23.md), [`examples/ENJSA-2026-11-23.md`](examples/ENJSA-2026-11-23.md), [`examples/BIMAS-2026-11-23.md`](examples/BIMAS-2026-11-23.md), [`examples/ASELS-2026-11-23.md`](examples/ASELS-2026-11-23.md), [`examples/TEHOL-2026-11-23.md`](examples/TEHOL-2026-11-23.md)

## Örnek çıktı

v3.2 ile MGROS (Eylül 2026 bilançosu). Şirketin son 12 aydaki kârının tamamı enflasyon muhasebesi kazancından geliyor, faaliyetleri ise zararda. Skill bunu yakalıyor: F/K ve ROE kalemleri 0 puan alıyor ve bant sınırlanıyor.

| Grup | Kalem | Maks | Puan |
|---|---|---|---|
| Değerleme | F/K – tarihsel | 6 | 0 (faaliyet zararı) |
| Değerleme | F/K – sektör | 6 | hariç (medyana 4 değer giriyor) |
| Değerleme | FD/FAVÖK – tarihsel / sektör | 12 | hariç (uç yıl, tanım farkı) |
| Değerleme | PD/DD – tarihsel / sektör | 11 | 11 |
| Kârlılık | ROE | 15 | 0 (faaliyet zararı) |
| Kârlılık | Piotroski F-Skoru (6/9) | 15 | 9 |
| Nakit/Bilanço | SNA verimi (kira sonrası %11,4) | 8 | 8 |
| Nakit/Bilanço | SNA istikrarı | 5 | 5 |
| Nakit/Bilanço | Net borç/FAVÖK (0,40) | 12 | 9,6 |
| İstikrar | Kâr / temettü istikrarı | 10 | 9 |
| | **Toplam (100'e ölçekli)** | | **63 – İzle** |

Notlar: "Faaliyet zararı – bant en fazla İzle", "Net parasal pozisyon kazancı kârın %476'sı; kazanç hariç şirket zararda", "FD/FAVÖK tanım farkı: kendi hesap 7,75, Fintables 2,34".

## Kriterler

| Grup | Kriter | Puan | Nasıl ölçülür |
|---|---|---|---|
| Değerleme (35) | F/K | 12 | Şirketin tarihsel medyanına (6) ve sektör medyanına (6) göre |
| | FD/FAVÖK | 12 | Tarihsel (6) + sektör (6) |
| | PD/DD | 11 | Tarihsel (5,5) + sektör (5,5) |
| Kârlılık ve kalite (30) | ROE | 15 | Mutlak (7,5) + sektöre göre (7,5) |
| | Piotroski F-Skoru | 15 | 9 maddelik bilanço kalitesi testi |
| Nakit ve bilanço (25) | Serbest nakit akışı | 13 | SNA verimi (8) + son 3 yılın istikrarı (5) |
| | Net borç / FAVÖK | 12 | Kaldıraç bantları; net nakit tam puan alır |
| İstikrar (10) | Kâr istikrarı | 6 | Son 5 tam yılın kaçında kâr edildi |
| | Temettü sürekliliği | 4 | Aynı 5 yılın kaçının kârından nakit temettü dağıtıldı |

Bütün eşikler [`SKILL.md`](SKILL.md) dosyasında ve betikte yazılıdır. Güncel sürüm: **v3.2** ([değişiklik günlüğü](CHANGELOG.md)).

## Bantlar ve vetolar

| Toplam puan | Bant |
|---|---|
| 75–100 | Güçlü aday |
| 55–74 | İzle |
| 0–54 | Fırsat yok |
| — | Değerlendirilemez (hukuki veya yönetim riski; puan geçersiz) |

Her kriterde sektör ve kendi geçmiş ortalamasında duran bir şirket yaklaşık 54 puan alır. 75 ve üstü için kriterlerin çoğunda ortalamanın belirgin şekilde üstünde olmak gerekir.

Kalemler kademeli puanlandığı için küçük bir fiyat hareketi bir kalemi eşiğin öbür yanına geçirebilir. Betik, bir eşiğe %5'ten yakın kalemleri "Sınırda kalem" notuyla ve eşiğin öbür yanındaki puanıyla raporlar; bu kalemler yüzünden toplam başka bir banda taşınabiliyorsa "Bant duyarlı" uyarısı verir.

Toplam puan ne olursa olsun:
- Şirkete veya hâkim ortağına kayyum atanmışsa, SPK suç duyurusu veya işlem yasağı varsa ya da payda borsa tedbiri uygulanıyorsa sonuç **Değerlendirilemez** olur.
- Özkaynak negatifse sonuç **Fırsat yok** olur.
- Son 12 ayda hâkim ortak veya üst yönetim hakkında adli tedbir (mal varlığı tedbiri, yurt dışı çıkış yasağı, gözaltı vb.) verilmişse, tedbir kaldırılmış olsa bile bant en fazla **İzle** olabilir.
- Son 4 çeyrekte net zarar varsa, son 12 ayda faaliyet zararı varsa (kârın tamamı faaliyet dışı kalemlerden geliyorsa), Net borç/FAVÖK puanı 0 ise, Piotroski F-Skoru 2 veya altındaysa, veri bayatsa (aşağıda kural 13) ya da halka açık payların büyük kısmı tasfiyedeki fonlardaysa (kural 15) bant en fazla **İzle** olabilir.

## Veri güvenilirliği kuralları

Önceki sürümlerin gerçek şirketlerde yaptığı hatalardan çıkarıldı:

1. **Gerçek son 12 ay:** Dokuz ayı yıllıklandırmak yerine "bu yılın dönemi + geçen yılın tamamı − geçen yılın aynı dönemi" kullanılır.
2. **Çapraz kontrol:** Net kâr hem KAP'tan hem piyasa değeri ÷ F/K'dan hesaplanır; %10'dan fazla fark varsa rapor uyarı verir.
3. **Döngüsel zirve:** Son 12 ay kârı pozitifse ve hem son tam yılın hem son 4 yılın medyanının 2 katını aşarsa F/K, ROE ve FD/FAVÖK normalize (medyan) kârla hesaplanır. Rafineri, havayolu, demir-çelik gibi döngüsel şirketlerin zirvede ucuz görünmesini engeller.
4. **Enflasyon muhasebesi ve uç yıllar:** TL kullanan şirketlerde tarihsel medyan yalnızca 2023 sonrası (TMS 29 uygulanan) yıllardan hesaplanır. Kârın veya FAVÖK'ün neredeyse sıfır olduğu yıllar (F/K > 50, FD/FAVÖK > 30) medyana girmez.
5. **Sektör medyanı:** Şirket, bağlı ortaklıkları ve hâkim ortağı hariç tutulur; F/K ve FD/FAVÖK medyanına yalnızca pozitif değerler girer. Sektörde 8'den az rakip varsa ya da bir çarpanın medyanına 5'ten az değer giriyorsa o sektör kıyası yapılmaz. Sektör ROE medyanı yalnızca kâr eden rakiplerden hesaplanır.
6. **Döviz bazlı şirketler:** Fonksiyonel para birimi her şirkette kontrol edilir (ör. THYAO ve EREGL USD, TAVHL EUR). Bu şirketlerde Net borç/FAVÖK şirketin kendi para birimindeki rakamlarla hesaplanır, çünkü TL'ye çevrilmiş oran kur farkı yüzünden şişer.
7. **Enflasyon düzeltmesi:** Eski yıllar, TÜİK'in TÜFE değişim oranları zincirlenerek son dönemin parasına taşınır. Hesaplanan faktör İş Yatırım'ın kendi düzeltmesiyle karşılaştırılarak doğrulanır; tarihsel hesaplarda kullanılan eski yıl sonları da şirketin açıkladığı ham rakamlarla kontrol edilir.
8. **Tek FAVÖK tanımı:** FAVÖK her şirkette faaliyet kârı + amortisman olarak hesaplanır; sitelerin farklı FAVÖK tanımları yalnızca çapraz kontrol için kullanılır.
9. **İmtiyaz şirketleri:** Yatırımların çoğu sabit sermaye kaleminin dışında kaydediliyorsa (elektrik dağıtımı, otoyol, havalimanı), serbest nakit akışı yatırım faaliyetlerinin tamamı düşülerek hesaplanır. Finansal yatırım alımları bu hesaptan önce ayıklanır.
10. **Aynı kaynak ilkesi:** Güncel bir çarpan yalnızca aynı tanımla hesaplanmış geçmiş ve sektör değerleriyle kıyaslanır. İki kaynağın değeri %30'dan fazla saparsa (ör. kira yükümlülükleri yüzünden) sektör kıyası yapılmaz.
11. **Enflasyon muhasebesi kazancı:** Net parasal pozisyon kazancı konsolide net kârın yarısını aşarsa rapor uyarı verir ve kazanç hariç F/K'yı gösterir (kazanç kârı aşıyorsa "kazanç hariç zarar"). Kâr faaliyet kaynaklıysa (faaliyet kârı ÷ vergi öncesi kâr ≥ 0,8) kazanç finansman giderleriyle dengelendiği için uyarı yerine bilgi notu verilir.
12. **Hukuki risk:** Her şirkette kayyum, SPK yaptırımı ve borsa tedbiri taraması yapılır. Bulunursa finansal tablolar şirketin gerçek durumunu göstermeyebileceği için puan geçersiz sayılır. Hâkim ortak veya yönetim hakkında daha hafif adli tedbirler (yurt dışı çıkış yasağı, mal varlığı tedbiri) uyarı verir ve bandı sınırlar.
13. **Bayat veri:** Bilanço döneminden sonra fiyat yarıdan fazla düştüyse ya da yeni tablo gecikmişse eski rakamlar şirketi olduğundan ucuz gösterir; rapor uyarı verir ve bandı sınırlar.
14. **Kâr kalitesi:** Faaliyet kârı vergi öncesi kârın yarısından azsa rapor uyarı verir; faaliyet zararı varsa F/K ve ROE 0 puan alır ve bant sınırlanır. Kârın bir kısmı vergi gelirinden geliyorsa da uyarı verilir.
15. **Fon yoğunlaşması:** Aynı portföy şirketinin fonları halka açık payların %20'sinden fazlasını tutuyorsa rapor uyarı verir; fonlar tasfiyedeyse zorunlu satış riski nedeniyle bant sınırlanır.
16. **Kira ödemeleri:** Serbest nakit akışından kira anapara ödemeleri düşülür; havayolu, perakende ve telekom şirketleri olduğundan güçlü görünmez.
17. **Azınlık payları:** Azınlık payları özkaynağın %20'sini aşarsa FD ve SNA verimi azınlık payları eklenerek hesaplanır.
18. **Konsolidasyon değişikliği:** Önemli bir bağlı ortaklık konsolidasyona girip çıktıysa uyarı verilir.
19. **Dönem içi seyrelme:** Son tam yıldan sonra bedelli artırım veya dönüştürmeyle pay sayısı arttıysa Piotroski'nin 7. testi başarısız sayılır.
20. **Halka açıklık:** Halka açıklık %15'in altındaysa likidite notu verilir.

Ayrıca banka, sigorta, faktoring ve leasing şirketlerinde ve banka konsolide eden holdinglerde (ör. Koç, Sabancı) FD/FAVÖK, Piotroski, SNA ve Net borç/FAVÖK hesaplanmaz; kalan puan 100'e ölçeklenir. Holdinglerde solo net nakit ve net aktif değer iskontosu bilgi olarak raporlanır. Eksik veriler tahmin edilmez: eksik kalemler 25 puanı aşmıyorsa kalan puan ölçeklenir, aşıyorsa sonuç "Yetersiz veri" olur.

## Kurulum

### Claude uygulaması (claude.ai / masaüstü)

1. [Releases](../../releases/latest) sayfasından `bist-hisse-puanlama.zip` dosyasını indirin (içinde yalnızca `bist-hisse-puanlama/SKILL.md` var).
2. Claude ayarlarındaki skill bölümünden ZIP dosyasını yükleyin.

Skill web araması ve bir sektör sayfası için tarayıcı kullandığından Claude'da web erişiminin açık olması gerekir.

### Claude Code

Repoyu kişisel skill klasörünüze klonlayın:

```bash
git clone https://github.com/zikreddindurmuss/bist-hisse-puanlama.git ~/.claude/skills/bist-hisse-puanlama
```

## Kullanım

```
THYAO'ya bak
ASELS, TUPRS ve BIMAS'ı puanla
```

Birden fazla şirket verirseniz her biri için ayrı rapor ve sonunda puana göre sıralanmış bir özet tablo gelir.

### Puanlama betiğini tek başına kullanmak

Puanlama mantığı Claude'dan bağımsız da çalışır. Verileri kendiniz toplayıp betiği çalıştırabilirsiniz:

```bash
python3 scripts/puanla.py examples/girdi-ornek.json
```

`scripts/puanla.py`, `SKILL.md` dosyasının sonundaki betiğin birebir kopyasıdır. Girdi alanları `SKILL.md` içinde açıklanmıştır.

## Bilinen sınırlamalar

- **Bu bir değer taramasıdır.** Skill "şirket ucuz ve sağlam mı" sorusunu cevaplar, "büyüme bugünkü fiyatı hak ediyor mu" sorusunu cevaplamaz. Sipariş birikimi veya büyüme beklentisi kriterlere girmez; piyasa tarafından yeniden fiyatlanmış büyüme şirketleri (ör. ASELS) değerleme kalemlerinden puan alamaz.
- Yoğun yatırım dönemindeki şirketlerde serbest nakit akışı negatif çıkabilir. Rapor bu durumda bakım yatırımı varsayımıyla hesaplanan SNA verimini bilgi olarak gösterir, ama puana katmaz.
- Tarihsel çarpan verileri birçok sitede ücretli üyelik arkasındadır; skill açık kaynaklardaki yıl sonu değerleriyle çalışır.
- Holdinglerde net aktif değer iskontosu puana girmez; tutarlı bir tarihsel ortalama bulunamadığı için yalnızca bilgi olarak gösterilir.
- Sektör medyanları veri sağlayıcının sektör sınıflandırmasına bağlıdır. BIST'te doğrudan rakibi olmayan şirketlerde (ör. Tüpraş, Aselsan) sektör kıyası kabadır.
- Piotroski testleri, özgün yönteme uygun olarak son iki tam mali yıl üzerinden yapılır; bu yüzden yıl içindeki en son gelişmeleri yansıtmaz.
- Mali tablo servisi İş Yatırım'ın sitesine bağlıdır; site yapısı değişirse `SKILL.md` içindeki JavaScript parçasının güncellenmesi gerekebilir.
- Kira yoğun sektörlerde sitelerin FAVÖK ve FD tanımları birbirinden çok farklı olabilir; skill bu durumda sektör kıyasını atlar, bu da puanı daha az kaleme dayandırır.
- `examples/` altındaki şirket raporları 2.x sürümleriyle üretildi; güncel puanlar için `examples/test-14-hisse-v3.2.json` dosyasını betikle çalıştırın.

## Katkı

Eşikler gerçek şirket analizleriyle ayarlanmıştır ve geliştirilmeye açıktır. Önerilerinizi issue veya pull request olarak gönderebilirsiniz. Eşik değiştiren bir öneride lütfen birkaç şirketin eski ve yeni puanını karşılaştırın.

## Lisans

[MIT](LICENSE)

## Uyarı

Bu proje eğitim ve kişisel analiz amaçlıdır. Üretilen puanlar yatırım tavsiyesi değildir; yatırım danışmanlığı hizmeti yalnızca yetkili kuruluşlarca verilebilir. Veriler üçüncü taraf kaynaklardan alınır ve hatalı, eksik ya da gecikmeli olabilir.
