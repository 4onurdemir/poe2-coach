# poe2-coach

**Path of Exile 2'yi hiç oynamadın mı? Karakterini gören bir yapay zekâ arkadaşınla oyna.**

[English](README.md)

poe2-coach, zaten kullandığın yapay zekâya eklenen bir skill. Neyi sevdiğini sorar, güncel yamada çalışan bir build bulur,
seviye seviye seninle birlikte takip eder ve pasif ağaçta nereye basacağını çizerek gösterir.

![Numaralı adımlarla pasif ağaç haritası](docs/tree-map.png)

## Ne yapıyor

- **Karakterini tanıyor.** Seviye, bölge ve ölümler oyunun kayıt dosyasından; taşlar, eşyalar ve pasifler Path of Building 2'den.
- **Build'i seninle seçiyor.** Aklında biri varsa hâlâ çalışıyor mu diye bakar. Yoksa birkaç basit soru sorar, kaynaklarıyla birlikte
  en fazla üç build kartı getirir.
- **Nereye basacağını çiziyor.** Kendi F9 görüntünün üstüne ya da yapay zekân görsel okuyamıyorsa temiz bir haritaya.
- **Ganimetini değerlendiriyor.** Eşyanın üstünde Ctrl+C: tak, sakla, büyüsünü boz ya da sat. Üstündekiyle kıyaslayarak.
- **Sormayı bilmediğin şeyleri söylüyor.** Kaçırmak üzere olduğun kalıcı ödüller, atladığın bölgeler, sürekli öldüğün yerler.
- **Geri dönüşü olmayan işlerden önce uyarıyor.** Küre, rün, büyü bozma, yükseliş sınıfı.
- **Nereden bildiğini söylüyor.** Önce on güvenilir kaynağa bakar. Başka yerden bulduysa bunu her seferinde açıkça belirtir.
- **Hatırlıyor.** Hedefin, rehberin ve kararların düz dosyalarda durur. Yeni sohbet ya da başka bir yapay zekâ kaldığın yerden devam eder.

## Neyle çalışıyor

| Yapay zekâ programı | Ne alıyorsun |
|---|---|
| **Claude Code**, **Codex** (GPT), **Qwen Code** | Hepsi. Durumun her mesaja kendiliğinden eklenir |
| **OpenCode** üzerinden DeepSeek, Kimi, GLM, Gemini, GPT ve diğerleri | Hepsi; durumuna koç kendisi bakar |
| **Gemini CLI** | Ayarı hazır, henüz denenmedi |

Model başına test sonuçları: [docs/model-exam.md](docs/model-exam.md). Modelin araç kullanabilmesi şart, görsel okuyabilmesi iyi olur.
Büyük ve güncel bir model kullan: küçük yerel modeller kuralları yok sayıp cevap uyduruyor.

## Kurulum (Windows)

Claude Code'u (ya da Codex, Qwen Code, OpenCode) aç ve şunu yaz:

> Bana bu repoyu kur, kullanmak istiyorum: https://github.com/4onurdemir/poe2-coach

Bu kadar. Yapay zekân kurar ve hemen build'ini sormaya başlar. Sonrasında hangi klasörde olursan ol, oyun hakkında yazman yeterli.

Koç taşlarını, eşyalarını ve pasiflerini görebilsin diye, gerektiğinde ücretsiz [Path of Building 2](https://pathofbuilding.community)'yi kurmana yardım eder.

## Oynarken

| Oyunda tuş | Sonuç |
|---|---|
| Eşyanın üstünde **Ctrl+C** | Koç eşyanın tam metnini alır (tek bip) |
| **F9** | Tek ekran görüntüsü (çift bip): pasif ağaç, ödüller, harita |

Sonra sadece yaz: *"Baya loot yaptım, ne yapayım?"* · *"2 pasif puanım var, nereye?"* · *"Bu boss'ta sürekli ölüyorum"* ·
*"Bu üç ödülden hangisi?"*

## Buna izin var mı?

Koç oyuna asla tuş ya da tıklama göndermez, belleğini okumaz, dosyalarını değiştirmez. Kayıt dosyasını okur; panoyu ve ekranı ise
**her tuş basışında bir kez** okur. Grinding Gear Games'in bu tür araçlar için yayınladığı kurallar da bunu istiyor. Ticaret sitesine dokunmaz,
giriş bilgini istemez. Grinding Gear Games hiçbir aracı önceden onaylamıyor, o yüzden bundan fazlasına kimse söz veremez.

İsteğe bağlı otomatik yenileme (kapalı gelir) fareni oyunda değil, **Path of Building 2** penceresinde oynatır.

Verilerin bilgisayarında kalır; yapay zekâ programının kendi servisine gönderdikleri hariç. Ayrıntı: [PRIVACY.md](PRIVACY.md#türkçe).

## Bilmen iyi olur

- Şimdilik yalnızca Windows. Seviye ve ölümler İngilizce ve Türkçe oyundan okunuyor; diğer diller için senden
  [bir örnek satır](CONTRIBUTING.md) lazım.
- Path of Building 2 yalnızca en son içe aktarılan hâli bilir. Koç, verisi eskiyse söyler.
- Koçun kendi klasörünü yapay zekâ programında açarsan bir kez kancaya güvenip güvenmediğini sorar. Kanca yalnızca `poe2-coach hook` komutunu
  çalıştırır, o da mesajına o anki durumunu ekler. O klasörde `uv run poe2-coach doctor` neyin eksik olduğunu gösterir.
- Yine de yanılabilir. Kontrol edebilesin diye kaynağını gösterir.

## Kaldırma

`uv run poe2-coach uninstall`, sonra klasörü sil. `--delete-profile` eklemezsen profilin saklanır.

## Teşekkür

[Path of Building 2](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2) ve lifan-builds'in
[poe2brain](https://github.com/lifan-builds/poe2brain) (GPL-3.0) projeleri sayesinde var. İkisi de senin kurduğun ayrı programlar; kodları bu
projede yer almıyor. Kendi kodumuz: [MIT + NO CLAUDE (MITNC-1.0)](LICENSE).

This product isn't affiliated with or endorsed by Grinding Gear Games in any way.
(Bu ürün Grinding Gear Games ile bağlantılı değildir ve onun tarafından onaylanmamıştır.)
