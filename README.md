# Grizzly Player

Player video minimal pentru Windows, fără niciun chenar sau margine.
Fereastra ia exact forma clipului (lat, vertical, pixeli nepătrați, video rotit de pe telefon),
iar controalele apar discret doar când miști mouse-ul peste clip.

- **Toate formatele video și audio**: MKV, MP4, AVI, MOV, WebM, HEVC, FLAC, Opus și altele (motor libVLC)
- **Toate subtitrările**: SRT, ASS/SSA (cu stiluri), VTT, SUB/IDX, SMI, TTML, PGS și cele incluse în fișier.
  O subtitrare cu același nume ca filmul se încarcă automat.
- **Controale la hover**: înapoi 10 s, play / pauză, stop, repetare și o bară subțire de progres
- **Redimensionare din orice margine sau colț**: fereastra păstrează proporțiile clipului, fără dungi negre
- **Coadă de redare**: trage fișiere sau foldere pe player ori deschide mai multe deodată.
  Lista apare doar când sunt cel puțin două clipuri; are butoane anterior / următor și repetare pentru toată coada.
  Fișierele deschise din Explorer cât timp player-ul rulează intră în coada lui.
- **Audio și ferestre mici**: la MP3/FLAC/M4A se afișează coperta din fișier (sau `cover.jpg` din folder),
  altfel ursul Grizzly. Când fereastra e mică, controalele rămân mereu vizibile.
- **Bara de activități**: butoane anterior / play-pauză / următor în miniatura ferestrei minimizate

## Instalare

1. Descarcă `GrizzlyPlayer-Setup-x.y.exe` de la [Releases](../../releases/latest).
2. Rulează-l. Nu are nevoie de drepturi de administrator și nici de VLC instalat:
   motorul de redare e inclus.
3. Pornește **Grizzly Player** din meniul Start sau de pe Desktop. Apare și în
   „Deschide cu” pentru fișierele video și audio.

Windows poate afișa o avertizare SmartScreen, pentru că installer-ul nu e semnat:
„Mai multe informații” → „Rulează oricum”.

## Comenzi

| Acțiune | Comandă |
|---|---|
| Play / pauză | Spațiu |
| −10 s / +10 s | ← / → |
| Volum | Rotița mouse-ului, ↑ / ↓ |
| Mărimea ferestrei | Ctrl + rotița |
| Mută fereastra | Trage cu mouse-ul |
| Redimensionare proporțională | Trage de margini sau colțuri |
| Adaugă la coadă | Trage fișiere pe player |
| Clipul următor / anterior | N / P |
| Arată / ascunde coada | L |
| Ecran complet | Dublu-clic sau F |
| Meniu (fișier, subtitrare, piste) | Clic-dreapta |
| Deschide fișier | O |
| Încarcă subtitrare | S |
| Pista de subtitrare / audio următoare | V / A |
| Repetare (oprită / toată coada / clipul curent) | R |
| Fără sonor | M |
| Ieșire din ecran complet / închide | Esc |

## Rulare din cod

```powershell
pip install python-vlc pillow
pythonw player.pyw "film.mkv"
```

Din cod, player-ul folosește un VLC 64-bit instalat.

## Construire setup

### Automat, pe GitHub

Setup-ul se construiește singur pe serverele GitHub (`.github/workflows/release.yml`)
și se atașează la release:

- la fiecare tag nou: `git tag v1.3; git push origin v1.3`;
- sau manual, pentru un tag existent: tab-ul **Actions → Setup → Run workflow**.

### Local

Necesită [VLC](https://www.videolan.org/vlc/) 64-bit și [Inno Setup 6](https://jrsoftware.org/isinfo.php).

```powershell
pip install pyinstaller python-vlc pillow
python -m PyInstaller --onedir --windowed --name GrizzlyPlayer --icon player.ico --add-data "assets\bear.png;assets" player.pyw
# copiaza libvlc.dll, libvlccore.dll si folderul plugins din VLC in dist\GrizzlyPlayer\vlc
# (vlc-cache-gen trebuie rulat DUPA copiere, altfel prima pornire scaneaza toate pluginurile)
& "C:\Program Files\VideoLAN\VLC\vlc-cache-gen.exe" dist\GrizzlyPlayer\vlc\plugins
ISCC.exe /DAppDir=dist\GrizzlyPlayer installer.iss
```

## Licențe

Installer-ul include libVLC și pluginurile [VLC](https://www.videolan.org/), distribuite sub
licențele LGPL 2.1 / GPL 2 (textul complet e în `vlc\COPYING.txt` din folderul instalat).
Codul sursă VLC: <https://code.videolan.org/videolan/vlc>.
