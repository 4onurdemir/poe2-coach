# Privacy

poe2-coach has no server, no account and no telemetry.

**What it reads**
- The game's `Client.txt`: only zone changes, level-ups and deaths. Whispers and chat lines are skipped and never stored.
- The clipboard, once, when you press Ctrl+C in the game window, and only if the text is an item.
- The screen, once, when you press the screenshot key in the game window.
- Your saved Path of Building 2 build.

To notice those keys it listens to the keyboard while the game is open. It ignores every other key and stores none.

**What it stores, on your computer only:** `data/` (copied items, screenshots, drawings) and `profile/` (goal, guide, decisions). Both are excluded from git.
Delete them whenever you like.

**What leaves your computer:** what your AI client sends to its AI service to answer you. That can include your character name, items and
**screenshots, which may show other players' names, chat or desktop pop-ups**. Your AI provider's privacy terms apply. With a local model nothing is sent.
Setup downloads programs from PyPI and GitHub. The coach opens guide websites when it looks something up.

## Türkçe

poe2-coach'un sunucusu, hesabı ve kullanım takibi yoktur.

**Okudukları**
- Oyunun `Client.txt` dosyası: yalnızca bölge değişimi, seviye atlama ve ölüm. Fısıltı ve sohbet satırları atlanır, hiç saklanmaz.
- Pano: oyun penceresinde Ctrl+C'ye bastığında bir kez, yalnızca metin bir eşyaysa.
- Ekran: oyun penceresinde ekran görüntüsü tuşuna bastığında bir kez.
- Path of Building 2'de kaydettiğin build.

Bu tuşları fark etmek için oyun açıkken klavyeyi dinler. Diğer tuşları yok sayar ve hiçbirini saklamaz.

**Sakladıkları, yalnızca senin bilgisayarında:** `data/` (eşyalar, görüntüler, çizimler) ve `profile/` (hedef, rehber, kararlar). İkisi de git'e girmez.
İstediğin zaman silebilirsin.

**Bilgisayarından çıkanlar:** yapay zekâ programının sana cevap vermek için kendi servisine gönderdikleri. Karakter adın, eşyaların ve
**başka oyuncuların adını, sohbeti ya da masaüstü bildirimlerini gösterebilen ekran görüntüleri** buna dahil olabilir. Kullandığın yapay zekânın gizlilik şartları
geçerlidir. Yerel modelde hiçbir şey gönderilmez. Kurulum PyPI ve GitHub'dan program indirir. Koç bir şey araştırırken rehber sitelerini açar.
