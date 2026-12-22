# Änderungsprotokoll

Alle nennenswerten Änderungen an diesem Projekt werden hier festgehalten.

Das Format orientiert sich an [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
die Versionsnummern folgen der [Semantischen Versionierung](https://semver.org/lang/de/).

## [Unveröffentlicht]

<!-- Neue Einträge hier sammeln, bis die nächste Version getaggt wird. -->

## [1.4.0] – 2026-12-22

### Hinzugefügt

- **„GIF erstellen“ behält das Seitenverhältnis bei.** Wer Breite oder Höhe
  ändert, bekommt den anderen Wert passend zum ersten Bild ausgerechnet. Mit
  dem Haken „Seitenverhältnis beibehalten“ lässt sich das abschalten.
- **„GIF erstellen“ kann alle Einstellungen zurücksetzen,** ohne dass die App
  neu gestartet werden muss. Die Bilder bleiben dabei in der Liste.

### Geändert

- `SECURITY.md` nennt als gepflegte Reihe 1.4.x.

## [1.3.0] – 2026-12-22

### Hinzugefügt

- **Das Modul „GIF zerlegen“.** Teilt animierte GIF-, WebP- und PNG-Dateien in
  Einzelbilder auf und speichert alle oder nur die markierten als PNG oder
  JPEG. Die Liste zeigt jedes Bild mit seiner Anzeigedauer, daneben läuft die
  Animation als Vorschau. Erreichbar über `Strg+G`.
- **Das Modul „GIF erstellen“.** Setzt Bilder zu einer Animation zusammen, als
  GIF oder WebP. Einstellbar sind Reihenfolge, Zeit je Bild, Größe,
  Hintergrund, Ablauf (vorwärts, rückwärts, hin und zurück) und ob sie endlos
  läuft. Auch animierte Dateien lassen sich aneinanderhängen und behalten
  dabei ihre Zeiten. Erreichbar über `Strg+Umschalt+G`.

### Behoben

- **Der Format-Konverter verlor Animationen.** Aus einem animierten GIF blieb
  ohne Hinweis nur das erste Bild, sogar mit GIF als Ziel. Jetzt bleiben alle
  Bilder samt Zeiten erhalten, wenn das Ziel GIF, WebP, PNG oder AVIF ist. Bei
  anderen Zielformaten und bei mehrseitigen TIFF-Dateien sagt das Programm,
  dass nur das erste Bild gespeichert wurde.
- **Der Format-Konverter machte Graustufenbilder mit 16 Bit weiß.** Betroffen
  waren alle Zielformate außer PNG und TIFF. Jetzt bleibt die Helligkeit
  erhalten; PNG und TIFF behalten weiterhin die vollen 16 Bit.
- **„Ähnliche Bilder“ hielt verschiedene Graustufenbilder mit 16 Bit für
  gleich.** Verglichen wurden fast weiße Flächen, die Treffer waren also
  falsch. Auch die Vorschaubilder und der Bild-Vergleich zeigen solche
  Bilder jetzt richtig.

### Geändert

- `SECURITY.md` nennt als gepflegte Reihe 1.3.x.

## [1.2.0] – 2026-12-22

### Hinzugefügt

- **Lizenzen der Fremdkomponenten.** Die Windows-EXE enthält Bibliotheken
  anderer Projekte: Für HEIC und HEIF bringt `pillow-heif` unter anderem
  `libheif` und `libde265` (LGPLv3) sowie den Encoder `x265` (GPLv2) mit, dazu
  kommen Python, Tcl/Tk und die in Pillow eingebauten Bilddecoder. Die neue
  Datei `DRITTANBIETER-LIZENZEN.md` führt alle Bestandteile mit Lizenz und
  Quelle auf; sie liegt dem Quellpaket bei und hängt am Release neben der EXE.
  Der Quellcode bleibt MIT – die EXE wird als Gesamtwerk unter den Bedingungen
  der GPLv2 weitergegeben, weil `x265` sich nicht weglassen lässt, ohne das
  Lesen von HEIC mitzunehmen.
- **Versionsangaben in der EXE.** Die Dateieigenschaften im Explorer waren
  bisher leer – PyInstaller legt von sich aus keine Versionsressource an.
  Jetzt stehen Produktname, Version, Urheber und ein Verweis auf die
  Lizenzhinweise darin. `versionsinfo_erzeugen.py` liest die Angaben aus
  `APP_VERSION`, gepflegt wird die Version also weiterhin an einer Stelle.

### Sicherheit

- **HEIC-Dateien werden mit `libheif` 1.23.7 gelesen.** Die EXE 1.1.0 enthält
  `libheif` 1.23.6; die neue Fassung behebt mehrere als hoch eingestufte
  Lücken, darunter einen Speicherfehler beim Lesen von Kachelbildern. Wer das
  Skript benutzt, braucht dafür `pillow-heif` ab 1.9.
- **Es werden nur noch die Formate geöffnet, die das Programm anbietet.**
  Bisher entschied allein der Inhalt: Eine JPEG-2000-Datei namens `foto.jpg`
  wurde geöffnet. Lücken in den Decodern seltener Formate betreffen die
  Toolbox damit nicht mehr. Der Dimensions-Filter, der alle Dateien eines
  Ordners ansieht, übergeht deshalb jetzt zum Beispiel PSD, TGA und JPEG 2000.
  Lässt sich eine Datei nicht öffnen, steht der Grund jetzt verständlich in der
  gewählten Sprache da.
- **`send2trash` 2.2.0** behebt einen Fehler beim Verschieben in den Papierkorb
  unter Linux: Beim Wiederherstellen konnte eine Datei an der falschen Stelle
  landen. Windows ist nicht betroffen.

### Geändert

- **Das Skript braucht jetzt Python 3.11 und Pillow 13.** Pillow bis 12.3.0
  enthält zwei Lücken beim Lesen von JPEG 2000 und TIFF, und Pillow 13 läuft
  erst ab Python 3.11. Die EXE ist davon nicht betroffen: Sie bringt beides mit,
  schon seit 1.1.0.
- **Die Suche nach ähnlichen Bildern ist auf Pillow 14 vorbereitet.** Sie
  benutzte `getdata()`, das dort wegfällt – sie hätte dann ohne Meldung nichts
  mehr gefunden.
- **Die Batch-Umbenennung lässt nicht lesbare Dateien aus,** wenn das Muster
  Breite oder Höhe enthält, und nennt ihre Zahl. Bisher bekamen sie „0x0“ in den
  Namen. Auch Angaben wie `{w:04d}` funktionieren jetzt; sie ergaben bei
  jedem Bild `0000`.
- **Die EXE entsteht aus festgenagelten Versionen.** `requirements-build.txt`
  nennt genaue Fassungen von PyInstaller, Pillow und den Zusatzmodulen. Damit
  hängt die ausgelieferte EXE nicht mehr davon ab, was am Tag des Baus gerade
  die neueste Fassung war, und eine fehlerhafte Neuerscheinung kippt keinen
  Release. Mitgezogene Abhängigkeiten und die Fassung des Laufzeitsystems sind
  weiterhin nicht festgelegt – Bit für Bit reproduzierbar ist der Bau also
  nicht. Die Untergrenzen in `requirements.txt` gelten weiter für alle, die
  das Skript laufen lassen.
- **Ein neuer CI-Job prüft genau diese festgenagelten Versionen**, damit eine
  unverträgliche Anhebung im Pull Request auffällt und nicht erst beim Tag.
- **Die CI schreibt und liest jetzt eine echte HEIC-Datei**, statt
  `pillow_heif` nur zu importieren. `pillow-heif` ist ein Plugin von Pillow;
  hebt eine der beiden Seiten ihre Hauptversion an, scheiterte die Anmeldung
  bisher stillschweigend und die EXE meldete nur noch „keine
  HEIC-Unterstützung".
- `SECURITY.md` nennt als gepflegte Reihe 1.2.x.

## [1.1.0] – 2026-10-24

### Hinzugefügt

- **Das Modul „Komprimieren“.** Bilder kleiner machen, ohne das Format zu
  wechseln – über eine Qualitätsstufe oder über eine **Zielgröße in KB**, zu
  der die passende Qualität selbst gesucht wird (JPEG und WebP). Dazu kommen
  eine Grenze für die längste Kante, die nur verkleinert, und ein Schalter für
  die Metadaten; vorher und nachher stehen mit der Ersparnis in Prozent
  daneben. PNG und TIFF bleiben Bildpunkt für Bildpunkt gleich, die Originale
  werden nie überschrieben. Erreichbar über `Strg+9`.

- **Ein eigenes Programmsymbol.** Bisher trug die EXE das Standardsymbol von
  PyInstaller und das Fenster die Feder von Tk. Jetzt zeigen Explorer,
  Taskleiste und Titelleiste einen Stapel Bilder im Akzentblau des
  Farbschemas. Das Symbol liegt als `bild_toolbox.ico` bei und entsteht mit
  `python icon_erzeugen.py` neu; das Skript nimmt die Datei neben sich, die
  EXE trägt sie in sich.

### Geändert

- **Der Icon-Extraktor liegt jetzt auf `Strg+0`.** Mit dem zehnten Modul sind die
  Zifferntasten voll; `Strg+1` bis `Strg+9` und `Strg+0` führen weiterhin der
  Reihe nach durch die Seitenleiste.

### Behoben

- **Die angegebene Mindestversion von Pillow war zu klein.** `requirements.txt`
  nannte `Pillow>=9.0`, das Programm benutzt aber `Image.Resampling` – und diese
  Schreibweise gibt es erst ab Pillow 9.1. Wer genau 9.0 installierte, bekam beim
  ersten Vorschaubild einen Abbruch. Die Untergrenze steht jetzt auf 9.1, und ein
  Test in `tests/test_verpackung.py` vergleicht sie künftig mit dem Quelltext.

## [1.0.5] – 2026-09-13

### Geändert

- **Die Fußzeile der Seitenleiste nennt jetzt auch die Unterstützung durch
  Claude AI** – wie schon der Text unter „Info & Hilfe“, die README und die
  Datei NOTICE.

### Behoben

- **Sprach- oder Farbwechsel verwarf die Inhalte aller Module.** Beide
  Wechsel bauten die ganze Oberfläche neu auf. Wer etwa nach einer langen
  Dublettensuche auf „Dunkel“ klickte oder die Sprache umstellte, war das
  Ergebnis los, ebenso die Bilder im Vergleich, die Liste des
  Format-Konverters und alle eingegebenen Ordner. Jetzt werden nur Texte und
  Farben an Ort und Stelle ausgetauscht. Alles andere bleibt, wo es ist,
  samt der geöffneten Seite und der letzten Statusmeldung, die nur die
  Sprache wechselt.
- **Beim Sprach- oder Farbwechsel sah man die Oberfläche neu entstehen.**
  Rund eine Viertelsekunde lang zeigte das Fenster jeden Zwischenstand: ein
  weißes oder leeres dunkles Fenster, eine leere Seitenleiste, halb
  gezeichnete Karten – nachgemessen bis zu zehn verschiedene Bilder. Jetzt
  bleibt das alte Bild stehen, bis alles fertig ist. Danach folgt nur noch
  ein kurzer Übergang von ein bis zwei Bildern, je rund 25 Millisekunden.
- **Die Seitenleiste änderte ihre Breite mit der Sprache.** Seit 1.0.2 behielt
  sie nach dem Vermessen der Startgröße die Breite ihres Inhalts, je nach
  Sprache 236 oder 249 statt 250 Pixel. Nach einem Sprachwechsel fiel die
  Mindestbreite des Fensters dadurch bis zu 13 Pixel zu groß aus.

- **Englische Oberfläche: Einige Beschriftungen blieben deutsch.** Die Knöpfe
  neben den Ordner- und Dateifeldern hießen weiter „Durchsuchen ...“, über
  den Bildern im Bild-Vergleich stand „LINKES BILD“ und „RECHTES BILD“, und in
  den Trefferlisten war die erste Datei jeder Gruppe als „[behalten]“
  markiert. Ebenso unübersetzt waren „Unbekannt“ als Bildformat und die
  Fehlerangabe „Gruppe …“ im Icon-Extraktor. Neue Tests prüfen jetzt, dass
  jeder Text im Code eine Übersetzung hat und die englische Oberfläche keinen
  deutschen Quelltext mehr zeigt.

## [1.0.4] – 2026-09-11

### Behoben

- **Seitenleiste und Statusleiste verstellten sich je nach Reiter.** Verlangte
  ein Reiter mehr Höhe, als das Fenster hatte, bekam er sie zuerst, weil der
  Inhaltsbereich vor der Statusleiste gepackt wurde. Im Icon-Extraktor
  schrumpfte die Statusleiste dann auf wenige Pixel. In Duplikat-Finder,
  Ähnliche Bilder und Batch-Umbenennung verschwand sie ganz, sobald das
  Fenster niedriger als etwa 870 Pixel war. Die Seitenleiste wurde jeweils
  länger. Seit das Fenster in der kleinsten Größe startet, fiel das sofort
  auf. Die Statusleiste wird jetzt vor dem Inhalt gepackt und behält ihren
  Platz in jedem Reiter und bei jeder Fenstergröße.

## [1.0.3] – 2026-09-11

### Behoben

- **Info & Hilfe: In der kleinsten Fenstergröße war der Text unter „Über
  dieses Programm“ abgeschnitten.** Die Seite ist höher als der Platz, den sie
  dort bekommt, und die letzte Karte ging leer aus. Die Seite rollt jetzt als
  Ganzes: Der Rollbalken erscheint nur, wenn der Platz nicht reicht, und das
  Mausrad funktioniert über der ganzen Seite. Bei größerem Fenster sieht sie
  aus wie bisher.

## [1.0.2] – 2026-09-11

### Hinzugefügt

- **Größe und Lage des Fensters werden gemerkt.** Wer das Fenster verschiebt,
  größer zieht oder maximiert, findet es beim nächsten Start genauso wieder.
  Die Angaben stehen in `bild-toolbox.json`. Liegt die gemerkte Stelle auf
  keinem angeschlossenen Bildschirm mehr – etwa nach dem Abstecken eines
  zweiten Monitors –, startet das Fenster wieder mittig.

### Geändert

- **Das Fenster startet nicht mehr überdimensioniert.** Statt fest
  1400 × 900 Pixel öffnet es sich mittig auf dem Hauptbildschirm in der
  kleinsten Größe, in der Navigation, Sprachauswahl und Startseite vollständig
  Platz haben. Die große Lücke zwischen dem letzten Navigationseintrag und der
  Sprachauswahl entfällt damit. Die Größe wird beim Start gemessen, nicht fest
  vorgegeben: Bringt eine künftige Version weitere Module mit, wächst das
  Fenster von selbst mit, und andere Schriften oder Skalierungen sind gleich
  berücksichtigt. Auf kleinen Bildschirmen wird es auf die nutzbare Fläche
  begrenzt. Diese Größe ist zugleich die Mindestgröße.

## [1.0.1] – 2026-09-07

### Behoben

- **Bild-Vergleich: Fenster und Rahmen verschoben sich, die Statusleiste
  verschwand.** Ein `tk.Label` fordert immer so viel Platz an, wie sein Bild
  groß ist. Diese Anforderung wanderte nach oben durch die Rahmen bis zum
  Fenster; da der Inhaltsbereich vor der Statusleiste gepackt wird und
  `expand=True` hat, quetschte ein großes Bild die Statusleiste heraus. Beim
  wiederholten Tauschen wechselte das Seitenverhältnis und der Effekt
  schaukelte sich auf. Die Bildfläche sitzt jetzt in einem Halterahmen mit
  abgeschalteter Größenweitergabe, wodurch die Anforderung des Inhaltsbereichs
  unabhängig von Bild und Tauschvorgängen konstant bleibt.
- **Bild-Vergleich: Beim Ändern der Fenstergröße wurde nur eine Seite
  nachskaliert.** Beide Seiten teilten sich einen Auftrag zum verzögerten
  Nachskalieren; meldete die rechte Seite eine Größenänderung, verfiel der noch
  offene Auftrag der linken. Jede Seite hat nun ihren eigenen.

### Geändert

- **Bild-Vergleich: Seiten tauschen geht sofort.** Der Tausch las bisher beide
  Dateien neu von der Platte ein und berechnete die MD5-Prüfsumme erneut, was
  bei großen Bildern spürbar hakte. Es liegt bereits alles im Speicher.
  Die Statusleiste meldet den Tausch jetzt ausdrücklich.

## [1.0.0] – 2026-09-02

Erste öffentliche Veröffentlichung. Die Bild-Toolbox vereint die früheren
Einzelprogramme *Bildbetrachter Pro 2.0*, *Icon Extraktor*,
*Universal Image Converter* und *Bild-Dimensions-Filter* in einer Oberfläche.

### Hinzugefügt

- **Bild-Vergleich** – zwei Bilder im Split-Screen, mit Metadaten und
  MD5-Prüfsumme; öffnen, tauschen und löschen
- **Duplikat-Finder** – byte-identische Bilder über Dateigröße und MD5,
  gruppenweise löschen oder verschieben
- **Ähnliche Bilder** – visuell ähnliche Bilder über einen Perceptual Hash
- **Dimensions-Filter** – Bilder aufspüren, die in Breite und Höhe unter einem
  Schwellwert liegen
- **Batch-Umbenennung** – Muster mit Zähler, Originalname, Datum und Bildgröße
- **Statistiken** – Formate, Auflösungen und Dateigrößen eines Ordners
- **Format-Konverter** – JPEG, PNG, WebP, AVIF, BMP, GIF, TIFF, ICO und PPM,
  einzeln oder als Stapelverarbeitung
- **Icon-Extraktor** – alle Icon-Größen aus EXE-, DLL- und Bilddateien,
  speicherbar als ICO oder PNG
- **Info & Hilfe** – Kurzbeschreibung aller Module und Status der optionalen
  Bibliotheken
- Helles und dunkles Farbschema, zur Laufzeit umschaltbar
- Zweisprachige Oberfläche (Deutsch/Englisch); die Sprache wird beim ersten
  Start aus dem System übernommen
- Tastenkürzel `Strg+1` … `Strg+9` für die Module, `Esc` zurück zum Start
- Optionales Löschen in den Papierkorb über `send2trash`
- Unterstützung für HEIC und HEIF über `pillow-heif`; AVIF bringt Pillow ab
  Version 11.3 selbst mit, ältere Pillow-Versionen bekommen es von `pillow-heif`
- Fehlerprotokoll, das erst bei einem echten Fehler angelegt wird
- Einstellungen und Fehlerprotokoll landen neben dem Programm – in einer
  mit PyInstaller gebauten EXE neben der EXE, bei einem schreibgeschützten
  Ordner im Benutzerverzeichnis
- HEIC- und HEIF-Unterstützung steht auch in der gepackten EXE zur Verfügung:
  `pillow-heif` wird mit einer gewöhnlichen `import`-Zeile geladen, damit
  PyInstaller es beim Packen findet

[Unveröffentlicht]: https://github.com/DerAlexmann/bild-toolbox/compare/v1.4.0...HEAD
[1.4.0]: https://github.com/DerAlexmann/bild-toolbox/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/DerAlexmann/bild-toolbox/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/DerAlexmann/bild-toolbox/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/DerAlexmann/bild-toolbox/compare/v1.0.5...v1.1.0
[1.0.5]: https://github.com/DerAlexmann/bild-toolbox/compare/v1.0.4...v1.0.5
[1.0.4]: https://github.com/DerAlexmann/bild-toolbox/compare/v1.0.3...v1.0.4
[1.0.3]: https://github.com/DerAlexmann/bild-toolbox/compare/v1.0.2...v1.0.3
[1.0.2]: https://github.com/DerAlexmann/bild-toolbox/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/DerAlexmann/bild-toolbox/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/DerAlexmann/bild-toolbox/releases/tag/v1.0.0
