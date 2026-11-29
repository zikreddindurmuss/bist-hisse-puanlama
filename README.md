# bist-hisse-puanlama

🇹🇷 **Türkçe** | 🇬🇧 [English](README.en.md)

Borsa İstanbul (BIST) şirketlerini 9 temel kritere göre 100 üzerinden puanlayan bir [Claude](https://claude.ai) skill'i.

> ⚠️ Bu skill bir analiz aracıdır, yatırım tavsiyesi vermez. Üretilen puanlar alım-satım kararı için tek başına yeterli değildir.

## Ne yapar?

Claude'a bir hisse kodu ya da şirket adı verdiğinizde (ör. `THYAO` veya "Tüpraş"), skill şunları yapar:

1. Şirketin tam mali tablolarını İş Yatırım'ın mali tablo servisinden çeker; çarpanları ve sektör verilerini İş Yatırım, Fintables ve Stockanalysis'ten toplar, tutarsızlıkta KAP'ı esas alır.
2. Verilere 20'yi aşkın güvenilirlik kuralı uygular ve şirketi hukuki risk açısından tarar (aşağıda).
3. Ham verileri bir JSON dosyasına yazıp deterministik bir Python betiğiyle (`scripts/puanla.py`) puanlar. Aynı veriler her zaman aynı puanı verir.
4. Toplam puana ve veto kurallarına göre bir bant verir: **Güçlü aday**, **İzle**, **Fırsat yok** ya da hukuki risk varsa **Değerlendirilemez**.
5. Sonucu kaynakları, riskleri ve veri notlarıyla birlikte tablo halinde raporlar ve teknik bilgisi olmayan okuyucular için 2–3 cümlelik sade bir özetle bitirir.
6. İsterseniz raporu paylaşılabilir tek sayfalık bir **rapor kartı** olarak da hazırlar: puan ölçeği, uyarılar, 9 kriterlik döküm ve sade özet tek sayfada (Claude'da Yapıtlar açıksa).

Güncel (v3.2) puanlar için 14 hisselik test girdisi: [`examples/test-14-hisse-v3.2.json`](examples/test-14-hisse-v3.2.json). 2.x sürümleriyle üretilmiş eski şirket raporları [`examples/eski-2x/`](examples/eski-2x/) klasöründedir; güncel puanlarla tutmazlar.

### Neden var?

Genel amaçlı hisse tarayıcıları Türkiye verisinde yanılır. Banka dışı şirketler 2023 yıl sonundan beri tablolarını enflasyona göre düzeltiyor ve kârların önemli bir kısmı nakde dönüşmeyen parasal pozisyon kazançlarından geliyor. Ekim 2026 itibarıyla 41 borsa şirketi kayıtlarını USD ya da EUR ile tutuyor, veri siteleri de FAVÖK gibi kalemleri farklı tanımlıyor. Bu skill'deki her kural, önceki bir sürümün gerçek bir şirkette yaptığı gerçek bir hatadan doğdu.

## Örnek çıktı

İsteğe bağlı rapor kartı (SISE, 30.09.2026 bilançosu, analiz tarihi 28.11.2026):

<a href="assets/ornek-rapor-karti.png"><img src="assets/ornek-rapor-karti.png" alt="SISE rapor kartı: 42/100, Fırsat yok; uyarılar, 9 kriterlik döküm ve sade özet" width="560"></a>

*Bu bir analizdir, yatırım tavsiyesi değildir. Görsel, belirtilen tarihteki verilerle üretilmiş bir örnektir.*

Sohbetteki rapor tablosu da şöyle görünür. v3.2 ile MGROS (Eylül 2026 bilançosu). Şirketin son 12 aydaki kârının tamamı enflasyon muhasebesi kazancından geliyor, faaliyetleri ise zararda. Skill bunu yakalıyor: F/K ve ROE kalemleri 0 puan alıyor ve bant sınırlanıyor.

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

Kısaca: "Şirket asıl işinden şu an zarar ediyor; tablolardaki kârın tamamı enflasyon muhasebesinden gelen kâğıt üstü bir kazanç. Buna karşılık borcu az ve nakit üretiyor, bu yüzden puanı orta seviyede. Asıl işinin yeniden kâra geçip geçmediğini bir sonraki bilançoda görmek gerekir."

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

Bütün eşikler [`SKILL.md`](SKILL.md) dosyasında ve betikte yazılıdır. Güncel sürüm: **v3.3.1** ([değişiklik günlüğü](CHANGELOG.md)).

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
10. **Aynı kaynak ilkesi:** Güncel bir çarpan yalnızca aynı tanımla hesaplanmış geçmiş ve sektör değerleriyle kıyaslanır. İki kaynağın değeri %30'dan fazla saparsa (ör. sitelerin FAVÖK'e diğer faaliyet gelir ve giderlerini katmaması yüzünden) sektör kıyası yapılmaz.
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

Ayrıca banka, sigorta, faktoring ve leasing şirketlerinde ve banka konsolide eden holdinglerde (ör. Koç, Sabancı) FD/FAVÖK, Piotroski, SNA ve Net borç/FAVÖK hesaplanmaz; kalan puan 100'e ölçeklenir. Holdinglerde solo net nakit ve net aktif değer iskontosu bilgi olarak raporlanır. Bu hesaplanmayan kalemler eksik veri sayılmaz. Eksik veriler tahmin edilmez: bulunamayan kalemler şirkete uygulanan puan evreninin %25'ini (sanayi şirketlerinde 100 üzerinden 25 puan, finansal şirketlerde kalan 48 puan üzerinden 12 puan) aşmıyorsa kalan puan ölçeklenir, aşıyorsa sonuç "Yetersiz veri" olur.

## Kurulum

### Claude uygulaması (claude.ai / masaüstü)

1. **İndirin:** [Son sürüm](../../releases/latest) sayfasından `bist-hisse-puanlama.zip` dosyasını indirin (ZIP'i açmayın).
2. **Yükleyin:** Claude'da sol menüden **Eklentiler** sayfasını açın (ya da **Ayarlar → Eklentiler → Eklentilere göz at**). Sağ üstteki **Ekle → Eklenti yükle** seçeneğine tıklayın ve ZIP dosyasını açılan alana bırakın. Yüklenen skill **Ayarlar → Eklentiler** sayfasında "Skill · Sizin tarafınızdan" olarak görünür.
3. **Kontrol edin:**
   - **Ayarlar → Yetenekler → Dosya oluşturma ve düzenleme** açık olmalı. Skill'ler bu ayar olmadan çalışmaz; puanı hesaplayan Python betiği de bununla çalışır.
   - Sohbette **web araması** açık olmalı; skill verileri İş Yatırım, Fintables ve KAP'tan toplar.
   - Sektör verisi için tarayıcı gerekir (Fintables rakip analizi sayfası). Masaüstü uygulamasında **Ayarlar → Yetenekler → Tercih edilen tarayıcı** ayarından yerleşik tarayıcı ya da Claude in Chrome seçilebilir. Tarayıcı yoksa sektör kalemleri hariç tutulur (bkz. Bilinen sınırlamalar).

Hazır. Yeni bir sohbette `THYAO'yu puanla` yazın.

### Claude Code (masaüstü uygulamasındaki Code sekmesi dahil)

Tek komutla kişisel skill klasörünüze kurun:

```bash
git clone https://github.com/zikreddindurmuss/bist-hisse-puanlama.git ~/.claude/skills/bist-hisse-puanlama
```

Windows PowerShell'de:

```powershell
git clone https://github.com/zikreddindurmuss/bist-hisse-puanlama.git "$HOME\.claude\skills\bist-hisse-puanlama"
```

Güncellemek için aynı klasörde `git pull` çalıştırın.

**Otomatik güncelleme (isteğe bağlı).** Skill'in her gün GitHub'daki son sürüme kendiliğinden çekilmesi için bir zamanlanmış görev ekleyin. Görev yalnızca ileri sarılabilen güncellemeleri alır (`--ff-only`); klasördeki kendi değişikliklerinizi ezmez, güncelleme onlarla çakışırsa o günü atlar.

Windows PowerShell'de (her gün 09:00'da; bilgisayar o saatte kapalıysa açıldığında çalışır):

```powershell
$a = New-ScheduledTaskAction -Execute "git" -Argument "-C `"$HOME\.claude\skills\bist-hisse-puanlama`" pull --ff-only"
$t = New-ScheduledTaskTrigger -Daily -At 9am
$s = New-ScheduledTaskSettingsSet -StartWhenAvailable
Register-ScheduledTask -TaskName "bist-hisse-puanlama guncelleme" -Action $a -Trigger $t -Settings $s
```

Kaldırmak için: `Unregister-ScheduledTask -TaskName "bist-hisse-puanlama guncelleme"`.

macOS ve Linux'ta (cron, her gün 09:00):

```bash
(crontab -l 2>/dev/null; echo '0 9 * * * git -C "$HOME/.claude/skills/bist-hisse-puanlama" pull --ff-only') | crontab -
```

**Repoyu zaten başka bir klasöre klonladıysanız** (ör. katkı vermek için), ikinci bir kopya yerine skill klasörünü o klona bağlayın. Böylece klonda yaptığınız her değişiklik ve her `git pull`, bir sonraki oturumda Claude Code'a kendiliğinden yansır:

```powershell
New-Item -ItemType Junction -Path "$HOME\.claude\skills\bist-hisse-puanlama" -Target "C:\klonun\yolu\bist-hisse-puanlama"
```

```bash
ln -s /klonun/yolu/bist-hisse-puanlama ~/.claude/skills/bist-hisse-puanlama
```

Bağlantıyı silmek klonu silmez: `Remove-Item "$HOME\.claude\skills\bist-hisse-puanlama"` (Windows) ya da `rm ~/.claude/skills/bist-hisse-puanlama` (macOS, Linux).

Skill'i Claude uygulamasına ZIP olarak da yüklediyseniz Claude Code'da aynı adlı iki skill görünür ve eski sürüm seçilebilir. Claude Code'da yalnızca bu kurulumu kullanmak için yüklenen kopyayı **Ayarlar → Eklentiler** sayfasından kaldırın. Yüklenen kopya GitHub'dan güncellenmez; her yeni sürümde ZIP'in yeniden yüklenmesi gerekir.

## Kullanım

Claude'a şirketi hisse koduyla ya da adıyla yazmanız yeterli. Örnek istekler:

| İstek | Ne alırsınız |
|---|---|
| `THYAO'yu puanla` | 9 kriterli puan tablosu, bant, riskler, kaynaklar ve 2–3 cümlelik sade özet |
| `Türk Hava Yolları şu an alım fırsatı mı?` | Aynı rapor; skill "alım fırsatı" sorusuna al/sat demeden puan ve bantla cevap verir |
| `ASELS, TUPRS ve BIMAS'ı puanla, puana göre sırala` | Her şirket için ayrı rapor ve sonunda sıralı özet tablo |
| `KCHOL'u puanla, holding iskontosunu da göster` | Holdinglerde solo net nakit ve net aktif değer iskontosu bilgi olarak eklenir |
| `Bu raporu kart olarak da hazırla` | Rapordan sonra: aynı bilgilerle tek sayfalık, paylaşılabilir rapor kartı |
| `EREGL'in puanında hangi kalemler sınırda?` | Rapordan sonra: eşiğe yakın kalemler ve bandın değişip değişmeyeceği |

Bir analiz yaklaşık 5 dakika, isteğe bağlı rapor kartı yaklaşık 2 dakika sürer (bkz. Bilinen sınırlamalar).

### Puanlama betiğini tek başına kullanmak

Puanlama mantığı Claude'dan bağımsız da çalışır. Verileri kendiniz toplayıp betiği çalıştırabilirsiniz:

```bash
python3 scripts/puanla.py examples/test-14-hisse-v3.2.json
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
- Bazı sektörlerde (ör. vadeli alımla çalışan perakende) sitelerin FAVÖK tanımları birbirinden çok farklı olabilir; skill bu durumda sektör kıyasını atlar, bu da puanı daha az kaleme dayandırır.
- Fintables rakip analizi sayfası tarayıcı gerektirir; tarayıcı aracı olmayan kullanıcılarda sektör verisi eksik kalabilir. Bu durumda sektör kalemleri hariç tutulur ve puan daha az kaleme dayanır.
- Bir hisse analizi kısa bir soru-cevaptan çok daha uzun sürer ve daha çok kullanım harcar, çünkü skill her şirkette onlarca sayfa ve tablo okur. Testte (SISE, Kasım 2026) analiz yaklaşık 5 dakika, rapor kartı yaklaşık 2 dakika sürdü ve kullanım limitinin yaklaşık %5'ini harcadı; oran planınıza göre değişir. Aynı anda çok sayıda şirket istemek limiti zorlayabilir.
- `examples/eski-2x/` altındaki şirket raporları 2.x sürümleriyle üretildi ve v3.2 puanlarıyla tutmaz (ör. THYAO 2.x'te 55, v3.2'de 41). Fark betikten değil, v3.x'te değişen veri toplama kurallarından gelir. Güncel puanlar için `examples/test-14-hisse-v3.2.json` dosyasını betikle çalıştırın.

## Katkı

Eşikler gerçek şirket analizleriyle ayarlanmıştır ve geliştirilmeye açıktır. Önerilerinizi issue veya pull request olarak gönderebilirsiniz. Eşik değiştiren bir öneride lütfen birkaç şirketin eski ve yeni puanını karşılaştırın.

## Lisans

[MIT](LICENSE)

## Uyarı

Bu proje eğitim ve kişisel analiz amaçlıdır. Üretilen puanlar yatırım tavsiyesi değildir; yatırım danışmanlığı hizmeti yalnızca yetkili kuruluşlarca verilebilir. Veriler üçüncü taraf kaynaklardan alınır ve hatalı, eksik ya da gecikmeli olabilir.
