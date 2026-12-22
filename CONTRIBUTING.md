# Mitwirken an der Bild-Toolbox

Danke für das Interesse! Fehlerberichte, Übersetzungen, neue Module und
Verbesserungen sind alle willkommen. Beiträge auf Deutsch und Englisch sind
gleichermaßen in Ordnung.

*Contributions in English are equally welcome – just open the issue or pull
request in whichever language you are comfortable with.*

---

## Entwicklungsumgebung einrichten

```bash
git clone https://github.com/DerAlexmann/bild-toolbox.git
cd bild-toolbox
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt -r requirements-optional.txt -r requirements-dev.txt
```

Programm starten:

```bash
python Bild-Toolbox.pyw
```

---

## Vor jedem Pull Request

```bash
ruff check .            # Linting
python -m pytest        # Tests
```

Beides läuft auch automatisch in der CI (siehe `.github/workflows/ci.yml`) –
lokal geht es nur schneller.

Bitte zusätzlich das Programm starten und das geänderte Modul einmal von Hand
durchspielen. Die Tests sind bewusst GUI-frei und prüfen die Datenstrukturen,
nicht die Bedienung.

> [!IMPORTANT]
> **Eine neue Abhängigkeit** gehört nicht nur in die passende `requirements`-Datei,
> sondern auch in [DRITTANBIETER-LIZENZEN.md](DRITTANBIETER-LIZENZEN.md) – mit Lizenz
> und Quelle, und bei Binärpaketen auch mit den Bibliotheken, die sie selbst
> mitbringen. `tests/test_verpackung.py` schlägt sonst fehl.

---

## Aufbau des Projekts

Die Anwendung ist **eine einzige Datei**, `Bild-Toolbox.pyw`. Das ist Absicht:
Herunterladen, Doppelklick, fertig – ohne Installation. Bitte diesen Aufbau
beibehalten.

Grober Aufbau der Datei von oben nach unten:

| Abschnitt | Inhalt |
|---|---|
| Abhängigkeiten | Pillow (Pflicht) sowie optionale Zusatzmodule, jedes über ein `HAS_...`-Flag |
| Ablageort | `app_folder()` – wohin Einstellungen und Fehlerprotokoll geschrieben werden, Skript- bzw. EXE-Ordner mit Rückfall auf das Benutzerverzeichnis |
| Logging | `ErrorOnlyHandler` – schreibt erst bei einem echten Fehler eine Datei |
| Konstanten | `APP_NAME`, `APP_VERSION`, Dateiendungen, Grenzwerte |
| `THEMES` | Farbpaletten hell/dunkel |
| Sprachumschaltung | `Translator`, Konfiguration lesen und schreiben |
| Beschriftungen | `set_text()`, `refresh_texts()` – Texte, die einen Sprachwechsel mitmachen, ohne dass die Oberfläche neu gebaut wird |
| Fensterlage | `window_placement()` – Startgröße aus dem gemessenen Platzbedarf, gemerkte Größe und Lage, Rückfall bei abgestecktem Monitor |
| Programmsymbol | `set_window_icon()` – legt `bild_toolbox.ico` bzw. das Symbol der EXE in die Titelleiste |
| Komprimieren | `compress_file()`, `quality_for_target()` – sucht die höchste Qualität, die unter eine Zielgröße passt, dazu `shrink_to_edge()` für die Kantenlänge |
| Animationen | `animation_frames()`, `build_animation()`, `write_animation()` – Bilder und Zeiten lesen, zusammenstellen und speichern |
| Hilfsfunktionen | `human_size`, `md5_of`, `average_hash`, `iter_images` … |
| Bausteine der Oberfläche | `Themed` mit `Frame`, `Label` … (Tk-Widgets, die sich ihre Farbrolle merken), `FlatButton`, `make_card`, `NavButton` … |
| `Module` | Basisklasse, danach je ein Modul pro Werkzeug |
| `ToolboxApp` | Hauptfenster, Navigation, Tastenkürzel |
| `TRANSLATIONS` | Sprachtabelle, ganz am Ende |

### Stil

- Schreibweise wie im Rest der Datei: vier Leerzeichen Einrückung, Zeilen bis
  100 Zeichen, sprechende deutsche Bezeichner in Kommentaren.
- Tk-Widgets mit den Klassen der Bild-Toolbox bauen (`Frame`, `Label`,
  `Checkbutton` … statt `tk.Frame` …) und Farben aus der Palette nehmen
  (`bg=CARD`). Nur so merken sie sich ihre Farbrolle und machen einen Wechsel
  des Farbschemas mit. Vergessene Stellen meldet `tests/test_farbwechsel.py`.
- Neue Abhängigkeiten nur, wenn es gar nicht anders geht – und dann **optional**
  über ein `HAS_...`-Flag, damit das Programm ohne sie weiterläuft.
- Lange Arbeiten gehören in einen Thread und melden ihr Ergebnis über
  `self.app.event_queue`, damit die Oberfläche nicht einfriert.

---

## Ein neues Modul hinzufügen

1. Eine Klasse von `Module` ableiten und `key`, `icon`, `title`, `subtitle`,
   `description` und `group` setzen.
2. `build()` implementieren – dort entsteht der Inhalt der Seite.
3. Die Klasse in `ToolboxApp.module_classes` eintragen. Die Startseite, der
   Reiter „Info & Hilfe" und die Tastenkürzel `Strg+1` … `Strg+9` und `Strg+0`
   lesen alle aus dieser Liste und aktualisieren sich von selbst. Mehr als zehn
   Zifferntasten gibt es nicht – weitere Module nennen in `shortcut` einen
   Buchstaben (`"g"` für `Strg+G`, `"G"` für `Strg+Umschalt+G`). Fehlt er,
   meldet das `tests/test_module.py`.
4. Alle sichtbaren Texte durch `_( ... )` führen und die deutschen Zeilen in
   `TRANSLATIONS` ergänzen. Beschriftungen von Widgets über
   `set_text(widget, _("..."))` setzen – auch spätere Änderungen, etwa die
   Zusammenfassung nach einem Scan. Nur so macht der Text einen Sprachwechsel
   mit. Vergessene Stellen meldet `tests/test_sprachwechsel.py`.

> Die Tastenkürzel decken die ersten neun Einträge ab. Wächst die Liste
> darüber hinaus, muss `_bind_keys()` angepasst werden – ein Test weist darauf
> hin.

---

## Eine Sprache hinzufügen oder verbessern

Quellsprache ist Deutsch: der deutsche Text im Code **ist** der Schlüssel.

1. Kürzel und Anzeigename in `LANGUAGE_NAMES` eintragen, z. B. `"fr": "Français"`.
2. In `TRANSLATIONS` einen Eintrag `"fr": { ... }` anlegen und übersetzen.

Regeln:

- Nicht übersetzte Zeilen erscheinen automatisch auf Deutsch. Eine
  unvollständige Tabelle ist also unproblematisch – lieber wenige gute
  Übersetzungen als viele maschinelle.
- Platzhalter in geschweiften Klammern – `{count}`, `{path}`, `{error}` … –
  müssen in der Übersetzung unverändert vorkommen. Ihre Reihenfolge im Satz ist
  frei. `python -m pytest` prüft das.

---

## Ein Farbschema hinzufügen

In `THEMES` eine weitere Palette anlegen, die **exakt dieselben** Schlüssel
enthält wie die vorhandenen. `apply_theme()` schreibt die Werte per
`globals().update()` in die Modulvariablen; der übrige Code benutzt einfach
`BG`, `CARD`, `TEXT` … und muss vom Umschalten nichts wissen.

Genau wegen dieses Musters ist die Ruff-Regel `F821` (undefined name) in
`pyproject.toml` abgeschaltet – die Farbnamen entstehen erst zur Laufzeit.

---

## Commits

Kurze, aussagekräftige Betreffzeile im Imperativ, gern mit Präfix:

```
konverter: AVIF-Qualität war nicht einstellbar
i18n: französische Übersetzung ergänzt
docs: Installationshinweis für Linux
```

---

## Eigenständige EXE bauen

`.github/workflows/release.yml` baut bei einem Versions-Tag automatisch eine
Windows-EXE mit PyInstaller. Lokal geht das so:

```bash
pip install -r requirements-build.txt
python versionsinfo_erzeugen.py && \
pyinstaller --noconfirm --onefile --windowed --name "Bild-Toolbox" \
  --icon bild_toolbox.ico --version-file versionsinfo.txt \
  --collect-all pillow_heif Bild-Toolbox.pyw
```

> [!NOTE]
> **`requirements-build.txt` nagelt die Versionen fest**, mit denen die
> veröffentlichte EXE entsteht – `requirements.txt` behält die Untergrenzen für
> alle, die das Skript laufen lassen. **`versionsinfo_erzeugen.py`** schreibt
> `versionsinfo.txt` aus `APP_VERSION`; ohne `--version-file` bleiben
> Produktname und Version in den Dateieigenschaften leer. Die erzeugte Datei
> steht in `.gitignore` und entsteht bei jedem Bau neu.

> [!TIP]
> **Den Release-Lauf proben**, ohne etwas zu veröffentlichen: in den Actions den
> Workflow *Release* von Hand starten (`workflow_dispatch`). Dann bauen EXE und
> Quellpaket samt aller Prüfungen; der Schritt, der den Release anlegt, bleibt
> aus, weil kein Tag vorliegt. So fällt eine kaputte Build-Kette auf, bevor ein
> Tag gesetzt ist.

> [!IMPORTANT]
> **Optionale Module müssen mit einer gewöhnlichen `import`-Zeile geladen
> werden.** PyInstaller wertet beim Packen nur die sichtbaren `import`-Zeilen
> aus. Ein über `__import__("name")` geladenes Modul landet nicht mit im Paket –
> die fertige EXE meldete dann, HEIC/HEIF werde nicht unterstützt, obwohl
> dasselbe Skript direkt ausgeführt einwandfrei damit umging. Genau deshalb
> steht `import pillow_heif` oben in der Datei als normale Zeile.
> `tests/test_verpackung.py` wacht darüber. `--collect-all pillow_heif` ist
> zusätzliche Absicherung und kostet nichts.

> [!NOTE]
> **Das Programmsymbol** `bild_toolbox.ico` liegt fertig im Projekt und entsteht bei
> Bedarf neu mit `python icon_erzeugen.py` (braucht Pillow). `--icon` trägt es in die
> EXE ein, aus der Windows es liest; wird das Skript direkt gestartet, holt
> `set_window_icon()` die Datei daneben. Fehlt sie, bleibt es bei der Feder von Tk –
> das Programm läuft unverändert weiter.

> [!NOTE]
> Im `--onefile`-Modus entpackt PyInstaller das Programm bei jedem Start in
> einen temporären Ordner. Damit die Einstellungen das überleben, fragt
> `app_folder()` `sys.frozen` ab und legt `bild-toolbox.json` und
> `bild-toolbox_fehler.log` im gepackten Zustand **neben der EXE** ab statt
> neben `__file__`. Ist dieser Ordner nicht beschreibbar – etwa unter
> `C:\Program Files` –, weicht die Ablage auf das Benutzerverzeichnis aus.
> Wer an dieser Stelle etwas ändert, sollte `tests/test_ablageort.py` im Blick
> behalten.

---

## Verhaltenskodex

Für dieses Projekt gilt der [Verhaltenskodex](CODE_OF_CONDUCT.md).

## Lizenz und Entstehung

Mit einem Beitrag stimmen Sie zu, dass er unter der [MIT-Lizenz](LICENSE)
veröffentlicht wird.

Copyright © 2026 Alexander Unverhau · **Erstellt mit Unterstützung von
Claude AI (Anthropic)**, siehe [NOTICE](NOTICE). Der Hinweis auf die
KI-Unterstützung steht der Transparenz halber überall dort, wo auch der
Copyright-Vermerk steht. Wer den Kopf von `Bild-Toolbox.pyw`, den Reiter
*Info & Hilfe* oder die `NOTICE` bearbeitet, sollte ihn deshalb bitte stehen
lassen. Die `LICENSE` bleibt bewusst wortgleich beim MIT-Text, damit GitHub die
Lizenz weiterhin automatisch erkennt.
