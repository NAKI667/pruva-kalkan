# PruvaKalkan

**Türkçe** · [English](README.en.md)

Bir gemide dört dakika on saniye içinde üç uyarı geliyor. Seyir bilgisayarına izinsiz bir USB aygıtı bağlanıyor, konum verisi aniden sapıyor ve uydu terminalinden bilinmeyen bir sunucuya trafik başlıyor. Hangi sistemler ayrılmalı? Sefer programı nasıl etkilenir? Müşteriye ne söylenir?

PruvaKalkan, beş ajanın aynı olayı farklı sorumluluklarla ele aldığı bir **denizcilik siber güvenliği eğitim simülasyonu**. Kritik vakayı, ofis ağında engellenen sahte fatura girişimiyle karşılaştırabilirsiniz.

![Gemi uyarıları ve ajan pusulası](screenshot.png)

## Demoyu açın

**Tek dosyalık önizleme** için ayrıca paylaşılan `PruvaKalkan-Web-v2.html` dosyasını güncel bir tarayıcıda açın. Örnek kararlar ve görseller dosyanın içindedir. Python, internet bağlantısı veya API anahtarı gerekmez. Bu sürümde canlı modeller kapalıdır.

**Kaynak koddan çalıştırmak** için Python 3.10 veya üzeriyle proje klasöründe şu komutu kullanın.

```sh
python webapp.py
```

[127.0.0.1:8765](http://127.0.0.1:8765/) adresini açın. Yerel sunucu Python standart kütüphanesini kullanır. Portu değiştirmek için `--port 8766` ekleyin. Sunucuyu durdurmak için terminalde Ctrl+C tuşlarına basın.

## Dört vakayı karşılaştırın

Risk düğmesinden gemiyi seçin. Her vaka kurgusaldır ve saatler UTC olarak gösterilir.

| Senaryo | Gemi | Risk | İlk belirti |
| --- | --- | --- | --- |
| `kritik` | MV Piri Reis I | Kritik | Seyir bilgisayarında izinsiz USB bağlantısı |
| `makine` | MV Ufuk | Yüksek | Makine ekranında veri kesintisi |
| `erisim` | MV Mercan | Orta | Ofis ağında başarısız oturum girişimleri |
| `dusuk` | MV Marmara Yıldızı | Düşük | Ağ geçidinde engellenen sahte fatura |

**Oynat** önce uyarıları, ardından pusulada beş ajanın kararlarını sırayla gösterir. Normal hızda her adım üç saniye sürer. Kayıt saatleri değişmez. Hızı 0,5× ile 4× arasında seçebilir, duraklatıp kaldığınız yerden devam edebilirsiniz. **Başa sar** oynatmayı durdurur ve ilk olaya döner. Pusuladan bir ajan seçmek de oynatmayı durdurur.

**Harita** ekranında bir saat seçtiğinizde oynatma o uyarıda durur. Kararlar yeniden sırayla açılır. PDF ve metin raporları son karara kadar kilitli kalır. Konumlar şematiktir. Uygulama canlı gemi takibi yapmaz.

**Karar akışı.** Gemi üzerindeki işaretler etkilenen sistemi gösterir. Harita üzerindeki radar ve bağlantılar temsili olup gerçek bir rota veya izleme verisi sunmaz. Beş gemi, beş ajanın karar sırasını temsil eder. Henüz sırası gelmeyen kararlar kilitlidir. Başa sardığınızda tüm kararlar yeniden kilitlenir. Sesler varsayılan olarak kapalıdır. Hoparlör düğmesiyle etkinleştirebilirsiniz.

Pusulanın beş dilimine de ilk andan itibaren dokunabilir, ibreyi sürükleyebilir veya ok tuşlarıyla gezinebilirsiniz. Açılmamış dilimlerde yalnızca ajanın görevi görünür. Dokunduğunuzda süre durur. Devam düğmesi simülasyonu kaldığı yerden sürdürür.

**PDF raporu** son karar açıldığında kullanılabilir. Seçili dilde gemi, konum, risk, uyarılar ve beş kararı içeren tek sayfalık PDF tarayıcıda üretilir. Ayarlar menüsünden metin sürümünü de indirebilirsiniz. Raporun yazı tipi IBM Plex Sans alt kümesidir. SIL Open Font License bildirimi `web/type.js` içinde bulunur.

İlk açılışta dil Türkçe, tema siyahtır. İngilizceye ve açık temaya geçebilirsiniz. Tarayıcı yerel depolamaya izin verirse uygulama tercihlerinizi hatırlar.

## Python akışı

`PruvaKalkanCompany` beş ajanı sırayla çalıştırır. Her biri ortak `Case` kaydına bir karar ekler. İlk üç ajan analiz, son ikisi operasyon istemcisini kullanır. Çevrimdışı demoda istemciler her adımda ilk geçerli seçeneği seçer.

| Ajan | Sorumluluk |
| --- | --- |
| `CISOAgent` | En yüksek uyarı seviyesine göre riski belirler ve izolasyon önlemi seçer. |
| `DataAnalystAgent` | Telemetri kayıtlarının nasıl inceleneceğini belirler. |
| `ComplianceAgent` | `ComplianceGate` tarafından belirlenen iç inceleme adımlarını ekiplere dağıtır. |
| `FleetLogisticsAgent` | Sefer programının nasıl değerlendirileceğini belirler. |
| `CustomerSuccessAgent` | Müşteri mesajını seçilen filo planıyla birleştirir. |

`IncidentVault.public_snapshot` örnek PIN ve mürettebat alanlarını dışarıda bırakır. Bu yapı Python'da kapsüllemeyi gösterir. Yalnızca kurgusal veriler kullanın. Seyir kararları kaptana aittir. Uyum kuralları yasal bildirim yükümlülüğü veya süresi belirlemez.

## Terminal ve çevrimdışı testler

```sh
python main.py --demo --senaryo kritik
python main.py --demo --senaryo makine
python main.py --demo --senaryo erisim
python main.py --demo --senaryo dusuk
python -m unittest discover -s tests -v
```

Dört çalıştırmanın **Sonuç Özeti** bölümünde risk seviyesini, uyum adımlarını ve filo planını karşılaştırın. Terminal uygulaması çıktıyı `logs/` klasörüne de yazar. Testler senaryoları, ajanların karar akışını, model istemcilerini ve yerel HTTP arayüzünü gerçek model çağrısı yapmadan sınar.

İsteğe bağlı tarayıcı testi için Node.js, Playwright 1.45+ ve Windows'ta Edge, diğer sistemlerde Playwright Chromium gerekir. `node tests/playback.cjs` komutu 360 ve 1366 pikselde zaman akışını, pusulayı, haritayı, dil değişimini ve rapor kilidini sınar. Tek dosyalık sürümü kontrol etmek için HTML yolunu komutun sonuna ekleyin.

Tek dosyalık demoyu kaynaklardan üretmek için aşağıdaki komutu çalıştırın. Betik mevcut bir dosyanın üzerine yazmaz.

```sh
python bundle_pruva.py PruvaKalkan-Web-v2.html
```

## İsteğe bağlı canlı modeller

1. [Yapılandırma örneğini](.env.example) yerel `.env` dosyanıza uyarlayın. `ANALYSIS_PROVIDER` ve `ANALYSIS_MODEL` ile analiz, `OPS_PROVIDER` ve `OPS_MODEL` ile operasyon için iki farklı model veya sağlayıcı seçin. Sistem ortam değişkenleri dosyadaki değerlerin önüne geçer.
2. Seçtiğiniz sağlayıcıyı yapılandırın. `agy` için oturum açılmış Antigravity CLI, `gemini` için `GEMINI_API_KEY`, `github` için `GITHUB_TOKEN`, `openai_compat` için `OPENAI_COMPAT_URL` ve gerekiyorsa `OPENAI_COMPAT_API_KEY` gerekir.
3. Yerel web sunucusunu başlatın. **Ayarlar** bölümünde senaryo verilerinin sağlayıcılara gönderilmesini onaylayıp **Bir kez çalıştır** seçeneğini kullanın. Bir çalıştırma birden fazla model çağrısı yapabilir ve ücret doğurabilir. Yapılandırma kontrolü sağlayıcıya erişimi doğrulamaz.

Terminalde `--demo` bayrağını kaldırmak canlı modu başlatır. Terminal ayrıca onay sormaz. Web arayüzü seçilen kararları önceden yazılmış açıklamalarla gösterir. Terminal günlüklerinde modelin ürettiği metinler bulunabilir. `.env` dosyasını ve günlükleri paylaşmayın.

[MIT Lisansı](LICENSE)
