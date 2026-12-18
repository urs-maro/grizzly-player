# Grizzly Player

Player video minimal pentru Windows, fără niciun chenar sau margine.
Fereastra ia exact forma clipului (lat, vertical, pixeli nepătrați, video rotit de pe telefon),
iar controalele apar discret doar când miști mouse-ul peste clip.

- **Toate formatele video și audio**: MKV, MP4, AVI, MOV, WebM, HEVC, FLAC, Opus și altele (motor libVLC)
- **Toate subtitrările**: SRT, ASS/SSA (cu stiluri), VTT, SUB/IDX, SMI, TTML, PGS și cele incluse în fișier.
  O subtitrare cu același nume ca filmul se încarcă automat.
- **Controale la hover**: înapoi 10 s, play / pauză, stop, repetare și o bară subțire de progres

## Instalare

1. Instalează [VLC](https://www.videolan.org/vlc/) (64-bit), dacă nu îl ai deja.
2. Descarcă `Player.exe` de la [Releases](../../releases/latest).
3. Dublu-clic pe `Player.exe` sau trage un film peste el.

Windows poate afișa o avertizare SmartScreen la prima pornire, pentru că exe-ul nu e semnat:
„Mai multe informații” → „Rulează oricum”.

## Comenzi

| Acțiune | Comandă |
|---|---|
| Play / pauză | Spațiu |
| −10 s / +10 s | ← / → |
| Volum | Rotița mouse-ului, ↑ / ↓ |
| Mărimea ferestrei | Ctrl + rotița |
| Mută fereastra | Trage cu mouse-ul |
| Ecran complet | Dublu-clic sau F |
| Meniu (fișier, subtitrare, piste) | Clic-dreapta |
| Deschide fișier | O |
| Încarcă subtitrare | S |
| Pista de subtitrare / audio următoare | V / A |
| Repetare | R |
| Fără sonor | M |
| Ieșire din ecran complet / închide | Esc |

## Rulare din cod

```powershell
pip install python-vlc pillow
pythonw player.pyw "film.mkv"
```

## Construire exe

```powershell
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name Player --icon player.ico player.pyw
```
