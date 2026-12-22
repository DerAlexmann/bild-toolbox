"""Prueft GIF zerlegen, GIF erstellen und den Konverter mit animierten Dateien.

Geprueft wird, was an Animationen tatsaechlich schiefgeht: verlorene Bilder,
falsche Zeiten, eine Schleife, die nur einmal laeuft, durchscheinende
Vorgaengerbilder, eine halb gelesene Datei, die als ganze durchgeht, und ein
Original, das ueberschrieben wird.
"""

import os
import types

import pytest
from PIL import Image

ROT, GRUEN, BLAU = (220, 30, 30, 255), (30, 200, 30, 255), (30, 30, 220, 255)
LEER = (0, 0, 0, 0)


def flaeche(farbe, groesse=(40, 30)):
    return Image.new("RGBA", groesse, farbe)


def fleck(farbe, links, groesse=(40, 30)):
    """Durchsichtiges Bild mit einem deckenden Quadrat."""
    bild = flaeche(LEER, groesse)
    bild.paste(farbe, (links, 5, links + 10, 15))
    return bild


def nah(a, b, spanne=12):
    return all(abs(x - y) <= spanne for x, y in zip(a, b, strict=True))


def lesen(toolbox, pfad):
    """(Bilder, Dauern, Durchlaeufe) einer Datei."""
    with toolbox.open_image(str(pfad)) as bild:
        durchlaeufe = toolbox.animation_plays(bild)
        bilder, dauern = zip(*toolbox.animation_frames(bild), strict=True)
    return list(bilder), list(dauern), durchlaeufe


@pytest.fixture
def gif(toolbox, tmp_path):
    pfad = tmp_path / "quelle.gif"
    toolbox.write_animation(str(pfad), [flaeche(f) for f in (ROT, GRUEN, BLAU)],
                            [100, 250, 400], "GIF")
    return pfad


# -------------------------------------------------------- Lesen und Schreiben

@pytest.mark.parametrize("fmt", ["GIF", "WEBP", "PNG", "AVIF"])
def test_bilder_und_zeiten_ueberstehen_den_rundweg(toolbox, tmp_path, fmt):
    pfad = tmp_path / "a.dat"
    toolbox.write_animation(str(pfad), [flaeche(f) for f in (ROT, GRUEN, BLAU)],
                            [100, 250, 400], fmt)
    bilder, dauern, durchlaeufe = lesen(toolbox, pfad)
    assert dauern == [100, 250, 400]
    assert durchlaeufe == 0
    for bild, farbe in zip(bilder, (ROT, GRUEN, BLAU), strict=True):
        assert nah(bild.getpixel((20, 15)), farbe)


@pytest.mark.parametrize("fmt", ["GIF", "WEBP", "PNG"])
@pytest.mark.parametrize("plays", [0, 1, 3])
def test_zahl_der_durchlaeufe_bleibt(toolbox, tmp_path, fmt, plays):
    pfad = tmp_path / "a.dat"
    toolbox.write_animation(str(pfad), [flaeche(ROT), flaeche(BLAU)], [100, 100], fmt, plays)
    assert lesen(toolbox, pfad)[2] == plays


def test_unter_transparenten_stellen_scheint_nichts_durch(toolbox, tmp_path):
    pfad = tmp_path / "a.gif"
    toolbox.write_animation(str(pfad), [fleck(ROT, 0), fleck(BLAU, 25)], [100, 100], "GIF")
    zweites = lesen(toolbox, pfad)[0][1]
    assert zweites.getpixel((5, 10))[3] == 0, "das erste Bild scheint durch"
    assert nah(zweites.getpixel((30, 10)), BLAU)


def test_gif_kennt_keine_halbtransparenz(toolbox):
    bild = Image.new("RGBA", (2, 1))
    bild.putpixel((0, 0), (200, 10, 10, 100))
    bild.putpixel((1, 0), (200, 10, 10, 200))
    fertig = toolbox.gif_ready(bild)
    assert [fertig.getpixel((x, 0)) for x in (0, 1)] == [LEER, (200, 10, 10, 255)]
    assert toolbox.gif_ready(flaeche(ROT)).mode == "RGB"


def test_gif_zeiten_werden_gerundet_statt_abgeschnitten(toolbox, tmp_path):
    pfad = tmp_path / "a.gif"
    toolbox.write_animation(str(pfad), [flaeche(ROT), flaeche(BLAU)], [39, 12], "GIF")
    assert lesen(toolbox, pfad)[1] == [40, 20]


@pytest.mark.parametrize(("eintrag", "erwartet"), [
    (None, 100), (0, 100), (10, 100), (20, 20), (33.4, 33), ("kaputt", 100)])
def test_unbrauchbare_zeiten_gelten_wie_im_browser(toolbox, eintrag, erwartet):
    bild = types.SimpleNamespace(info={} if eintrag is None else {"duration": eintrag})
    assert toolbox.frame_duration(bild) == erwartet


def test_ersatzbild_einer_png_animation_zaehlt_nicht_mit(toolbox, tmp_path):
    pfad = tmp_path / "a.png"
    flaeche(ROT).save(pfad, save_all=True, default_image=True, duration=100,
                      append_images=[flaeche(GRUEN), flaeche(BLAU)])
    bilder = lesen(toolbox, pfad)[0]
    assert len(bilder) == 2
    assert nah(bilder[0].getpixel((5, 5)), GRUEN)


def test_misslungenes_speichern_laesst_die_alte_datei_heil(toolbox, tmp_path, monkeypatch):
    pfad = tmp_path / "a.gif"
    pfad.write_bytes(b"alt")

    def scheitert(*_args, **_kwargs):
        raise OSError("voll")

    monkeypatch.setattr(Image.Image, "save", scheitert)
    with pytest.raises(OSError, match="voll"):
        toolbox.write_animation(str(pfad), [flaeche(ROT), flaeche(BLAU)], [100, 100], "GIF")
    assert pfad.read_bytes() == b"alt"


# -------------------------------------------------------------- Zusammensetzen

@pytest.fixture
def bilder(tmp_path):
    pfade = []
    for name, farbe in (("eins", ROT), ("zwei", GRUEN), ("drei", BLAU)):
        pfad = tmp_path / f"{name}.png"
        flaeche(farbe).save(pfad)
        pfade.append(str(pfad))
    return pfade


def farben(bilder):
    return [bild.getpixel((20, 15)) for bild in bilder]


@pytest.mark.parametrize(("ablauf", "erwartet"), [
    ("forward", [ROT, GRUEN, BLAU]),
    ("reverse", [BLAU, GRUEN, ROT]),
    ("pingpong", [ROT, GRUEN, BLAU, GRUEN])])
def test_ablauf(toolbox, bilder, ablauf, erwartet):
    fertig, dauern = toolbox.build_animation(bilder, (40, 30), 150, order=ablauf)
    assert farben(fertig) == erwartet
    assert dauern == [150] * len(erwartet)


def test_zeiten_wandern_mit_dem_ablauf(toolbox, bilder, gif):
    vor = toolbox.build_animation([str(gif), bilder[0]], (40, 30), 70)[1]
    assert vor == [100, 250, 400, 70], "animierte Quellen behalten ihre Zeiten"
    zurueck = toolbox.build_animation([str(gif), bilder[0]], (40, 30), 70, order="reverse")[1]
    assert zurueck == [70, 400, 250, 100]
    beides = toolbox.build_animation([str(gif), bilder[0]], (40, 30), 70, order="pingpong")[1]
    assert beides == [100, 250, 400, 70, 400, 250]


def test_einpassen_und_strecken(toolbox):
    quer = flaeche(ROT, (40, 20))
    eingepasst = toolbox.fit_frame(quer, (100, 100), background=(255, 255, 255))
    assert eingepasst.size == (100, 100)
    assert eingepasst.getpixel((50, 5)) == (255, 255, 255, 255)
    assert eingepasst.getpixel((50, 50)) == ROT
    assert eingepasst.getpixel((2, 50)) == ROT, "Breite wird ausgenutzt"
    gestreckt = toolbox.fit_frame(quer, (100, 100), stretch=True)
    assert gestreckt.getpixel((50, 2)) == ROT
    assert toolbox.fit_frame(quer, (100, 100)).getpixel((50, 5)) == LEER


def test_hintergrund_fuellt_auch_transparente_bilder_passender_groesse(toolbox):
    fertig = toolbox.fit_frame(fleck(ROT, 0), (40, 30), background=(0, 0, 0))
    assert fertig.getpixel((30, 25)) == (0, 0, 0, 255)


def test_hochformat_aus_dem_telefon_steht_aufrecht(toolbox, tmp_path):
    pfad = tmp_path / "foto.jpg"
    exif = Image.Exif()
    exif[0x0112] = 6
    Image.new("RGB", (60, 40), (200, 0, 0)).save(pfad, exif=exif)
    assert toolbox.display_size(str(pfad)) == (40, 60)
    bild, dauer = next(iter(toolbox.source_frames(str(pfad))))
    assert (bild.size, dauer) == ((40, 60), None)


def test_defekte_quelle_wird_beim_namen_genannt(toolbox, bilder, tmp_path):
    kaputt = tmp_path / "kaputt.png"
    kaputt.write_bytes(b"kein Bild")
    with pytest.raises(ValueError, match=r"kaputt\.png"):
        toolbox.build_animation([bilder[0], str(kaputt)], (40, 30), 100)


def test_zu_grosse_animation_wird_vorher_abgelehnt(toolbox, bilder, monkeypatch):
    monkeypatch.setattr(toolbox, "MAX_ANIMATION_PIXELS", 2 * 40 * 30)
    with pytest.raises(toolbox.AnimationTooLarge):
        toolbox.build_animation(bilder, (40, 30), 100)
    assert len(toolbox.build_animation(bilder[:2], (40, 30), 100)[0]) == 2


def test_abbruch_beim_zusammensetzen(toolbox, bilder):
    with pytest.raises(toolbox.Cancelled):
        toolbox.build_animation(bilder, (40, 30), 100, cancelled=lambda: True)


def test_bild2_steht_vor_bild10(toolbox):
    namen = ["bild10.png", "Bild2.png", "bild1.png", "a.png", "7.png"]
    assert sorted(namen, key=toolbox.natural_key) == [
        "7.png", "a.png", "bild1.png", "Bild2.png", "bild10.png"]


# ------------------------------------------------------------------- Konverter

@pytest.fixture
def konverter(toolbox):
    return toolbox.ConverterModule.__new__(toolbox.ConverterModule)


@pytest.mark.parametrize("ziel", ["GIF", "WebP", "PNG", "AVIF"])
def test_konverter_erhaelt_animationen(toolbox, konverter, gif, tmp_path, ziel):
    pfad = tmp_path / "ziel.dat"
    assert konverter.convert_image(str(gif), str(pfad), ziel, 90) == 0
    bilder, dauern, durchlaeufe = lesen(toolbox, pfad)
    assert (len(bilder), dauern, durchlaeufe) == (3, [100, 250, 400], 0)


@pytest.mark.parametrize("ziel", ["JPEG", "BMP", "TIFF", "ICO", "PPM"])
def test_konverter_meldet_verlorene_bilder(konverter, gif, tmp_path, ziel):
    pfad = tmp_path / "ziel.dat"
    assert konverter.convert_image(str(gif), str(pfad), ziel, 90) == 2
    with Image.open(pfad) as bild:
        assert getattr(bild, "n_frames", 1) == 1


def test_konverter_meldet_verlorene_seiten(konverter, tmp_path):
    seiten = tmp_path / "seiten.tif"
    flaeche(ROT).save(seiten, save_all=True, append_images=[flaeche(BLAU)])
    assert konverter.convert_image(str(seiten), str(tmp_path / "z.png"), "PNG", 90) == 1


def test_konverter_schweigt_bei_einzelbildern(konverter, bilder, tmp_path):
    assert konverter.convert_image(bilder[0], str(tmp_path / "z.webp"), "WebP", 90) == 0


def test_stapel_nennt_gekuerzte_animationen(toolbox, fenster, dialoge, gif, bilder, tmp_path):
    _wurzel, app = fenster()
    modul = synchron(app.module("convert"))
    ziel = tmp_path / "aus"
    ziel.mkdir()
    modul._batch_worker([str(gif), bilder[0]], str(ziel), "JPEG", 90)
    assert dialoge[-1][0] == "showwarning"
    assert "Bei 1 Datei(en)" in dialoge[-1][2]
    modul._batch_worker([str(gif), bilder[0]], str(ziel), "WebP", 90)
    assert dialoge[-1][0] == "showinfo"


def test_einzelne_umwandlung_warnt_bei_verlust(toolbox, fenster, dialoge, gif, tmp_path,
                                               monkeypatch):
    _wurzel, app = fenster()
    modul = app.module("convert")
    monkeypatch.setattr(toolbox.filedialog, "askopenfilename", lambda **_k: str(gif))
    monkeypatch.setattr(toolbox.filedialog, "asksaveasfilename",
                        lambda **_k: str(tmp_path / "z.jpg"))
    modul.output_format.set("JPEG")
    modul.convert_single()
    assert dialoge[-1][0] == "showwarning"
    assert "enthält 3 Bilder" in dialoge[-1][2]


# ------------------------------------------------------------------ Oberflaeche

@pytest.fixture
def dialoge(toolbox, monkeypatch):
    """Statt echter Meldungsfenster: Liste aus (Art, Titel, Text)."""
    gezeigt = []
    for art in ("showinfo", "showwarning", "showerror"):
        monkeypatch.setattr(toolbox.messagebox, art,
                            lambda titel, text, art=art: gezeigt.append((art, titel, text)))
    return gezeigt


def synchron(modul):
    """Hintergrundarbeit sofort und im selben Thread ausfuehren."""
    modul.ui = lambda func, *args: func(*args)

    def sofort(worker, *args):
        modul.cancel_event.clear()
        worker(*args)

    modul.run_async = sofort
    return modul


@pytest.fixture
def zerleger(fenster, dialoge):
    _wurzel, app = fenster()
    return synchron(app.module("gifsplit"))


def laden(modul, pfad, ziel):
    modul.source.set(str(pfad))
    modul.output.set(str(ziel))
    modul.load()


def test_zerlegen_speichert_alle_bilder(toolbox, zerleger, dialoge, gif, tmp_path):
    ziel = tmp_path / "neu" / "aus"
    laden(zerleger, gif, ziel)
    assert zerleger.tree.item("2", "values") == ("250 ms",)
    assert len(zerleger.preview.frames) == 3
    zerleger.save_all()
    assert sorted(os.listdir(ziel)) == ["quelle_001.png", "quelle_002.png", "quelle_003.png"]
    with Image.open(ziel / "quelle_003.png") as bild:
        assert nah(bild.convert("RGBA").getpixel((20, 15)), BLAU)
    assert dialoge[-1][0] == "showinfo"
    assert not zerleger.busy


def test_zerlegen_speichert_nur_die_auswahl(zerleger, dialoge, gif, tmp_path):
    laden(zerleger, gif, tmp_path / "aus")
    zerleger.save_selected()
    assert dialoge[-1][0] == "showwarning", "ohne Auswahl gibt es einen Hinweis"
    zerleger.tree.selection_set("2")
    zerleger.save_format.set("JPEG")
    zerleger.save_selected()
    assert os.listdir(tmp_path / "aus") == ["quelle_002.jpg"]


def test_zerlegen_ueberschreibt_nichts(zerleger, gif, tmp_path):
    ziel = tmp_path / "aus"
    ziel.mkdir()
    (ziel / "quelle_001.png").write_bytes(b"alt")
    laden(zerleger, gif, ziel)
    zerleger.save_all()
    assert (ziel / "quelle_001.png").read_bytes() == b"alt"
    assert (ziel / "quelle_001_1.png").exists()


def test_transparente_bilder_werden_als_jpeg_weiss_hinterlegt(toolbox, zerleger, tmp_path):
    pfad = tmp_path / "t.gif"
    toolbox.write_animation(str(pfad), [fleck(ROT, 0), fleck(BLAU, 25)], [100, 100], "GIF")
    laden(zerleger, pfad, tmp_path / "aus")
    zerleger.save_format.set("JPEG")
    zerleger.save_all()
    with Image.open(tmp_path / "aus" / "t_001.jpg") as bild:
        assert nah(bild.getpixel((35, 25)), (255, 255, 255))


def test_einzelbild_wird_nicht_zerlegt(zerleger, dialoge, bilder, tmp_path):
    laden(zerleger, bilder[0], tmp_path / "aus")
    assert "nur ein Bild" in zerleger.summary.cget("text")
    assert zerleger.loaded is None
    assert str(zerleger.all_btn["state"]) == "disabled"


def test_beschaedigte_animation_wird_als_solche_gemeldet(toolbox, zerleger, dialoge, tmp_path):
    pfad = tmp_path / "halb.png"
    verlauf = [Image.effect_noise((200, 150), 60 + i).convert("RGBA") for i in range(6)]
    daten = toolbox.encode_animation(verlauf, [100] * 6, "PNG")
    # Mitten im vierten Bild abschneiden - an einer Bildgrenze entschiede das
    # Zufallsrauschen, ob das vierte noch lesbar ist
    drei, vier = (len(toolbox.encode_animation(verlauf[:n], [100] * n, "PNG")) for n in (3, 4))
    pfad.write_bytes(daten[:(drei + vier) // 2])
    laden(zerleger, pfad, tmp_path / "aus")
    assert dialoge[-1][0] == "showwarning"
    assert "ersten 3 Bilder" in dialoge[-1][2]
    zerleger.save_all()
    assert dialoge[-1][0] == "showinfo", "die lesbaren Bilder lassen sich sichern"
    assert len(os.listdir(tmp_path / "aus")) == 3


def test_vorgeschlagener_ordner_weicht_der_eingabe(zerleger, gif):
    zerleger._suggest_output(str(gif))
    assert zerleger.output.get().endswith("quelle_Bilder")
    zerleger._suggest_output("C:/anders.gif")
    assert zerleger.output.get() == "C:/anders_Bilder"
    zerleger.output.set("C:/mein Ordner")
    zerleger._suggest_output(str(gif))
    assert zerleger.output.get() == "C:/mein Ordner"


@pytest.fixture
def ersteller(fenster, dialoge):
    _wurzel, app = fenster()
    return synchron(app.module("gifmerge"))


def speichern(toolbox, monkeypatch, modul, ziel):
    monkeypatch.setattr(toolbox.filedialog, "asksaveasfilename", lambda **_k: str(ziel))
    modul.start_save()


@pytest.mark.parametrize(("name", "endlos", "durchlaeufe"), [
    ("GIF", True, 0), ("GIF", False, 1), ("WebP", True, 0), ("WebP", False, 1)])
def test_erstellen_schreibt_die_animation(toolbox, monkeypatch, ersteller, dialoge, bilder,
                                          tmp_path, name, endlos, durchlaeufe):
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    ersteller.duration.set("120")
    ersteller.endless.set(endlos)
    ersteller.save_format.set(name)
    ziel = tmp_path / "fertig.dat"
    speichern(toolbox, monkeypatch, ersteller, ziel)
    fertig, dauern, gelesen = lesen(toolbox, ziel)
    assert (len(fertig), dauern, gelesen) == (3, [120] * 3, durchlaeufe)
    assert "zusammengefasst" not in dialoge[-1][2]
    assert fertig[0].size == (40, 30)
    assert dialoge[-1][0] == "showinfo"
    with Image.open(ziel) as bild:
        assert bild.format == name.upper()


def test_original_wird_nicht_ueberschrieben(toolbox, monkeypatch, ersteller, dialoge, gif):
    vorher = gif.read_bytes()
    ersteller.files = [str(gif)]
    ersteller.refresh_list()
    speichern(toolbox, monkeypatch, ersteller, gif)
    assert gif.read_bytes() == vorher
    assert dialoge[-1][0] == "showwarning"


def test_ein_einzelnes_bild_ergibt_keine_animation(toolbox, monkeypatch, ersteller, dialoge,
                                                   bilder, tmp_path):
    ersteller.files = bilder[:1]
    ersteller.refresh_list()
    speichern(toolbox, monkeypatch, ersteller, tmp_path / "a.gif")
    assert dialoge[-1][0] == "showerror"
    assert "mindestens zwei" in dialoge[-1][2]
    assert not (tmp_path / "a.gif").exists()
    assert not ersteller.busy


@pytest.mark.parametrize(("feld", "wert"), [
    ("duration", "19"), ("duration", "abc"), ("width", "0"), ("height", "10001"),
    ("height", "")])
def test_fehleingaben_werden_abgelehnt(ersteller, dialoge, bilder, feld, wert):
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    assert ersteller._settings() is not None
    getattr(ersteller, feld).set(wert)
    assert ersteller._settings() is None
    assert dialoge[-1][0] == "showerror"


def test_hintergrundfarben(ersteller, bilder):
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    ersteller.custom_color = "#0a141e"
    gesehen = {}
    for wahl in ("none", "white", "black", "custom"):
        ersteller.background.set(wahl)
        gesehen[wahl] = ersteller._settings()["background"]
    assert gesehen == {"none": None, "white": (255, 255, 255), "black": (0, 0, 0),
                       "custom": (10, 20, 30)}


def test_groesse_folgt_dem_ersten_bild_bis_zur_eingabe(ersteller, tmp_path):
    gross, klein = tmp_path / "gross.png", tmp_path / "klein.png"
    Image.new("RGB", (1600, 400)).save(gross)
    Image.new("RGB", (60, 50)).save(klein)

    def groesse():
        return ersteller.width.get(), ersteller.height.get()

    ersteller.files = [str(gross)]
    ersteller.refresh_list()
    assert groesse() == ("800", "200"), "grosse Bilder werden auf 800 px begrenzt"
    ersteller.files = [str(klein), str(gross)]
    ersteller.refresh_list()
    assert groesse() == ("60", "50")
    ersteller.width.set("123")
    ersteller.files.reverse()
    ersteller.refresh_list()
    assert groesse() == ("123", "31"), "die andere Kante folgt dem neuen ersten Bild"


@pytest.fixture
def breitbild(ersteller, tmp_path):
    """Modul mit einem Bild von 1600x400, vorgeschlagen werden also 800x200."""
    pfad = tmp_path / "breit.png"
    Image.new("RGB", (1600, 400)).save(pfad)
    ersteller.files = [str(pfad)]
    ersteller.refresh_list()
    return ersteller


def masse(modul):
    return modul.width.get(), modul.height.get()


@pytest.mark.parametrize(("feld", "wert", "erwartet"), [
    ("width", "400", ("400", "100")), ("height", "100", ("400", "100")),
    ("width", "1", ("1", "1")), ("height", "33", ("132", "33"))])
def test_andere_kante_folgt_dem_seitenverhaeltnis(breitbild, feld, wert, erwartet):
    getattr(breitbild, feld).set(wert)
    assert masse(breitbild) == erwartet


@pytest.mark.parametrize("wert", ["", "abc", "0", "10001", "-5"])
def test_unbrauchbare_eingabe_laesst_die_andere_kante_stehen(breitbild, wert):
    breitbild.width.set(wert)
    assert masse(breitbild) == (wert, "200")


def test_ohne_haken_sind_die_kanten_frei(breitbild, tmp_path):
    breitbild.keep_ratio.set(False)
    breitbild.width.set("300")
    breitbild.height.set("300")
    breitbild.refresh_list()
    assert masse(breitbild) == ("300", "300")


@pytest.mark.parametrize(("zuletzt", "erwartet"), [
    ("height", ("1200", "300")), ("width", ("500", "125"))])
def test_haken_setzen_richtet_sich_nach_der_letzten_eingabe(breitbild, zuletzt, erwartet):
    breitbild.keep_ratio.set(False)
    breitbild.width.set("300")
    breitbild.height.set("300")
    if zuletzt == "width":
        breitbild.width.set("500")
    haken(breitbild).invoke()
    assert masse(breitbild) == erwartet


def test_bei_gemischten_verhaeltnissen_gilt_das_erste_bild(breitbild, tmp_path):
    hoch = tmp_path / "hoch.png"
    Image.new("RGB", (300, 600)).save(hoch)
    breitbild.files.append(str(hoch))
    breitbild.refresh_list()
    breitbild.width.set("400")
    assert masse(breitbild) == ("400", "100"), "das zweite Bild zaehlt nicht"

    breitbild.listbox.selection_set(1)
    breitbild.move(-1)
    assert masse(breitbild) == ("400", "800"), "nach dem Umsortieren gilt das neue erste"
    breitbild.height.set("100")
    assert masse(breitbild) == ("50", "100")


def haken(modul):
    return next(w for w in alle_kinder(modul.body)
                if w.winfo_class() == "Checkbutton"
                and str(w.cget("text")) == "Seitenverhältnis beibehalten")


def test_haken_aus_und_an_laesst_den_vorschlag_stehen(ersteller, tmp_path):
    """266x800 ist gerundet; aus 266 zurueckgerechnet kaeme 799 heraus."""
    hoch, klein = tmp_path / "hoch.png", tmp_path / "klein.png"
    Image.new("RGB", (333, 1000)).save(hoch)
    Image.new("RGB", (60, 50)).save(klein)
    ersteller.files = [str(hoch)]
    ersteller.refresh_list()
    haken(ersteller).invoke()
    haken(ersteller).invoke()
    assert masse(ersteller) == ("266", "800")

    ersteller.width.set("100")
    ersteller.width.set("266")
    assert masse(ersteller) == ("266", "800")
    ersteller.files = [str(klein)]
    ersteller.refresh_list()
    assert masse(ersteller) == ("60", "50"), "gilt weiter als Vorschlag"


def test_zu_grosse_errechnete_kante_wird_gemeldet(breitbild, dialoge):
    breitbild.height.set("5000")
    assert masse(breitbild) == ("20000", "5000")
    assert breitbild._settings() is None
    assert dialoge[-1][0] == "showerror"


def test_ohne_bilder_gibt_es_kein_verhaeltnis(ersteller):
    ersteller.width.set("300")
    assert masse(ersteller) == ("300", "")


def alle_kinder(widget):
    return [w for kind in widget.winfo_children() for w in (kind, *alle_kinder(kind))]


def test_zuruecksetzen_stellt_alle_einstellungen_her(breitbild, bilder):
    breitbild.files += bilder
    breitbild.refresh_list()
    dateien = list(breitbild.files)
    vorher = breitbild._settings()

    breitbild.keep_ratio.set(False)
    for name, wert in (("duration", "50"), ("width", "77"), ("height", "99"),
                       ("fit", "stretch"), ("background", "custom"), ("order", "pingpong"),
                       ("endless", False), ("save_format", "WebP")):
        getattr(breitbild, name).set(wert)
    breitbild.custom_color = "#0a141e"
    breitbild.swatch.configure(bg="#0a141e")

    breitbild.reset_btn.invoke()
    assert breitbild._settings() == vorher
    assert {n: getattr(breitbild, n).get() for n in breitbild.DEFAULTS} == breitbild.DEFAULTS
    assert masse(breitbild) == ("800", "200")
    assert breitbild.custom_color == breitbild.swatch.cget("bg") == breitbild.CUSTOM_COLOR
    assert breitbild.files == dateien, "die Bilder bleiben"

    breitbild.width.set("400")
    assert masse(breitbild) == ("400", "100"), "danach folgt die andere Kante wieder"


def test_zuruecksetzen_verwirft_die_alte_vorschau(ersteller, bilder):
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    ersteller.start_preview()
    assert ersteller.preview.frames
    ersteller.reset_settings()
    assert not ersteller.preview.frames


def test_zuruecksetzen_ohne_bilder(ersteller):
    ersteller.width.set("300")
    ersteller.reset_settings()
    assert masse(ersteller) == ("", "")


def test_zuruecksetzen_wartet_auf_laufende_arbeit(ersteller):
    ersteller._set_busy(True)
    assert str(ersteller.reset_btn.cget("state")) == "disabled"
    ersteller._set_busy(False)
    assert str(ersteller.reset_btn.cget("state")) == "normal"


def test_reihenfolge_laesst_sich_verschieben(ersteller, bilder):
    eins, zwei, drei = bilder
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    ersteller.listbox.selection_set(1, 2)
    ersteller.move(-1)
    assert ersteller.files == [zwei, drei, eins]
    assert ersteller.listbox.curselection() == (0, 1)
    ersteller.move(-1)
    assert ersteller.files == [zwei, drei, eins], "am Rand bleibt alles stehen"
    ersteller.move(1)
    assert ersteller.files == [eins, zwei, drei]


def test_vorschau_spielt_und_haelt_an(ersteller, bilder):
    ersteller.app.show("gifmerge")
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    ersteller.start_preview()
    vorschau = ersteller.preview
    assert len(vorschau.frames) == 3
    assert vorschau.playing
    ersteller.root.update_idletasks()               # sonst gilt sie als unsichtbar
    vorher = vorschau._index
    vorschau._next()
    assert vorschau._index == (vorher + 1) % 3
    vorschau.toggle()
    assert not vorschau.playing
    ersteller.clear_list()
    assert vorschau.frames == []
    assert str(vorschau.button["state"]) == "disabled"


def test_vorschau_ruht_wenn_ein_anderes_modul_offen_ist(ersteller, bilder):
    ersteller.app.show("gifmerge")
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    ersteller.start_preview()
    ersteller.app.show("home")
    ersteller.root.update()
    ersteller.preview._next()
    assert not ersteller.preview.playing
    assert ersteller.preview.button.cget("text") == "Abspielen"


@pytest.mark.parametrize(("status", "modul"), [
    (0x0004, "gifsplit"), (0x0005, "gifmerge"), (0x0006, "gifsplit")])
def test_umschalttaste_entscheidet_nicht_die_feststelltaste(fenster, status, modul):
    _wurzel, app = fenster()
    app._on_letter("g", status)
    assert app.current == modul


# --------------------------------------------------- Funde der Durchsicht

def raise_(fehler):
    def wirft(*_args, **_kwargs):
        raise fehler
    return wirft


def reste(ordner):
    return [name for name in os.listdir(ordner) if name.endswith(".tmp")]


@pytest.mark.parametrize("endung", ["png", "tif"])
def test_16bit_graustufen_behalten_ihre_helligkeit(toolbox, tmp_path, endung):
    pfad = tmp_path / f"grau.{endung}"
    Image.new("I;16", (8, 8), 20000).save(pfad)
    bild, _dauer = next(iter(toolbox.source_frames(str(pfad))))
    assert nah(bild.getpixel((4, 4)), (78, 78, 78, 255), 2)


def test_alle_seiten_eines_tiff_kommen_in_die_animation(toolbox, tmp_path):
    pfad = tmp_path / "seiten.tif"
    flaeche(ROT).save(pfad, save_all=True, append_images=[flaeche(BLAU)])
    fertig, dauern = toolbox.build_animation([str(pfad)], (40, 30), 70)
    assert farben(fertig) == [ROT, BLAU]
    assert dauern == [70, 70]


def test_volle_platte_laesst_die_alte_datei_heil(toolbox, tmp_path, monkeypatch):
    pfad = tmp_path / "a.gif"
    pfad.write_bytes(b"alt")
    monkeypatch.setattr(toolbox.os, "replace", raise_(OSError("voll")))
    with pytest.raises(OSError, match="voll"):
        toolbox.write_file(str(pfad), b"neu")
    assert pfad.read_bytes() == b"alt"
    assert not reste(tmp_path)


def test_gemeldet_wird_was_in_der_datei_steht(toolbox, monkeypatch, ersteller, dialoge, bilder,
                                              tmp_path):
    ersteller.files = [bilder[0], bilder[0], bilder[1]]
    ersteller.refresh_list()
    ziel = tmp_path / "a.gif"
    speichern(toolbox, monkeypatch, ersteller, ziel)
    assert lesen(toolbox, ziel)[1] == [400, 200], "die Laufzeit bleibt"
    assert "mit 2 Bildern" in dialoge[-1][2]
    assert "zusammengefasst" in dialoge[-1][2]


def test_lauter_gleiche_bilder_ergeben_keine_datei(toolbox, monkeypatch, ersteller, dialoge,
                                                   bilder, tmp_path):
    ersteller.files = [bilder[0]] * 3
    ersteller.refresh_list()
    speichern(toolbox, monkeypatch, ersteller, tmp_path / "a.gif")
    assert dialoge[-1][0] == "showerror"
    assert "gleich" in dialoge[-1][2]
    assert not (tmp_path / "a.gif").exists()


def test_speichermangel_beim_erstellen_ist_kein_erfolg(toolbox, monkeypatch, ersteller, dialoge,
                                                       bilder, tmp_path):
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    monkeypatch.setattr(toolbox, "encode_animation", raise_(MemoryError()))
    speichern(toolbox, monkeypatch, ersteller, tmp_path / "a.gif")
    assert dialoge[-1][0] == "showerror"
    assert "MemoryError" in dialoge[-1][2]


def test_speichermangel_beim_laden_ist_kein_erfolg(toolbox, monkeypatch, zerleger, dialoge, gif,
                                                   tmp_path):
    echt = toolbox.animation_frames

    def bricht_ab(bild):
        folge = echt(bild)
        yield next(folge)
        yield next(folge)
        raise MemoryError

    monkeypatch.setattr(toolbox, "animation_frames", bricht_ab)
    laden(zerleger, gif, tmp_path / "aus")
    assert dialoge[-1][0] == "showwarning"
    assert "ersten 2 Bilder" in dialoge[-1][2]


def test_abbruch_waehrend_des_kodierens_schreibt_nichts(toolbox, monkeypatch, ersteller, dialoge,
                                                        bilder, tmp_path):
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    echt = toolbox.encode_animation

    def mit_abbruch(*args):
        ersteller.cancel()
        return echt(*args)

    monkeypatch.setattr(toolbox, "encode_animation", mit_abbruch)
    speichern(toolbox, monkeypatch, ersteller, tmp_path / "a.gif")
    assert not (tmp_path / "a.gif").exists()
    assert not dialoge
    assert ersteller.summary.cget("text") == "Abgebrochen."
    assert not ersteller.busy


def mit_abbruch_nach(toolbox, monkeypatch, modul, anzahl):
    echt = toolbox.animation_frames

    def folge(bild):
        for nummer, eintrag in enumerate(echt(bild)):
            if nummer == anzahl:
                modul.cancel()
            yield eintrag

    monkeypatch.setattr(toolbox, "animation_frames", folge)


def test_abgebrochenes_laden_gilt_nicht_als_geladen(toolbox, monkeypatch, zerleger, gif,
                                                    tmp_path):
    mit_abbruch_nach(toolbox, monkeypatch, zerleger, 2)
    laden(zerleger, gif, tmp_path / "aus")
    assert zerleger.loaded is None
    assert not zerleger.tree.get_children()
    assert str(zerleger.all_btn["state"]) == "disabled"
    assert str(zerleger.load_btn["state"]) == "normal"


def test_abgebrochenes_speichern_nennt_die_zahl(toolbox, monkeypatch, zerleger, dialoge, gif,
                                                tmp_path):
    laden(zerleger, gif, tmp_path / "aus")
    mit_abbruch_nach(toolbox, monkeypatch, zerleger, 1)
    zerleger.save_all()
    assert os.listdir(tmp_path / "aus") == ["quelle_001.png"]
    assert dialoge[-1][0] == "showwarning"
    assert "1 von 3" in dialoge[-1][2]


def test_schreibfehler_beim_zerlegen_ist_kein_erfolg(toolbox, monkeypatch, zerleger, dialoge, gif,
                                                     tmp_path):
    laden(zerleger, gif, tmp_path / "aus")
    monkeypatch.setattr(toolbox.os, "replace", raise_(OSError("voll")))
    zerleger.save_all()
    assert dialoge[-1][0] == "showwarning"
    assert "0 von 3" in dialoge[-1][2]
    assert "voll" in dialoge[-1][2]
    assert not os.listdir(tmp_path / "aus")


def test_zielordner_der_eine_datei_ist(zerleger, dialoge, gif):
    laden(zerleger, gif, gif)
    zerleger.save_all()
    assert dialoge[-1][0] == "showerror"
    assert not zerleger.busy


def test_neue_quelle_verwirft_die_alte_liste(toolbox, monkeypatch, zerleger, gif, bilder):
    laden(zerleger, gif, "")
    monkeypatch.setattr(toolbox.filedialog, "askopenfilename", lambda **_k: bilder[0])
    zerleger.pick_source()
    assert zerleger.loaded is None
    assert not zerleger.tree.get_children()
    assert str(zerleger.all_btn["state"]) == "disabled"


def test_erneutes_laden_ersetzt_die_liste(zerleger, dialoge, gif, bilder, tmp_path):
    laden(zerleger, gif, tmp_path / "aus")
    laden(zerleger, gif, tmp_path / "aus")
    assert zerleger.tree.get_children() == ("1", "2", "3")
    laden(zerleger, bilder[0], tmp_path / "aus")
    assert zerleger.loaded is None
    assert not zerleger.tree.get_children()


def test_mehr_bilder_als_vorschaubilder(toolbox, monkeypatch, zerleger, gif, tmp_path):
    monkeypatch.setattr(toolbox, "MAX_THUMBS", 2)
    laden(zerleger, gif, tmp_path / "aus")
    assert len(zerleger.tree.get_children()) == 3
    assert "ersten 2" in zerleger.summary.cget("text")
    zerleger.tree.selection_set("3")
    zerleger._on_select()
    assert zerleger.preview.picture.cget("text") == "Keine Vorschau"
    assert not zerleger.preview.picture.cget("image")
    zerleger.save_all()
    assert len(os.listdir(tmp_path / "aus")) == 3


def test_fehler_beim_anzeigen_sperrt_das_modul_nicht(toolbox, monkeypatch, zerleger, gif,
                                                     tmp_path):
    monkeypatch.setattr(zerleger.preview, "set_frames", lambda frames: 1 / 0 if frames else None)
    with pytest.raises(ZeroDivisionError):
        laden(zerleger, gif, tmp_path / "aus")
    assert not zerleger.busy
    assert zerleger.loaded is None
    assert str(zerleger.all_btn["state"]) == "disabled"


def test_unlesbares_erstes_bild_wird_genannt(ersteller, tmp_path):
    kaputt = tmp_path / "kaputt.png"
    kaputt.write_bytes(b"kein Bild")
    ersteller.files = [str(kaputt)]
    ersteller.refresh_list()
    assert "kaputt.png" in ersteller.summary.cget("text")


def test_auswahl_entfernen_und_sortiert_hinzufuegen(toolbox, monkeypatch, ersteller, bilder,
                                                    tmp_path):
    namen = [str(tmp_path / f"b{n}.png") for n in (10, 2, 1)]
    monkeypatch.setattr(toolbox.filedialog, "askopenfilenames", lambda **_k: namen)
    ersteller.add_files()
    assert [os.path.basename(p) for p in ersteller.files] == ["b1.png", "b2.png", "b10.png"]
    ersteller.listbox.selection_set(0, 1)
    ersteller.remove_selected()
    assert [os.path.basename(p) for p in ersteller.files] == ["b10.png"]


def test_oberflaeche_gibt_ablauf_und_strecken_weiter(ersteller, bilder):
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    ersteller.fit.set("stretch")
    ersteller.order.set("pingpong")
    werte = ersteller._settings()
    assert (werte["stretch"], werte["order"]) == (True, "pingpong")
    ersteller.fit.set("contain")
    assert ersteller._settings()["stretch"] is False


def test_konverter_beachtet_die_speichergrenze(toolbox, konverter, gif, tmp_path, monkeypatch):
    monkeypatch.setattr(toolbox, "MAX_ANIMATION_PIXELS", 2 * 40 * 30)
    with pytest.raises(toolbox.AnimationTooLarge):
        konverter.convert_image(str(gif), str(tmp_path / "z.webp"), "WebP", 90)
    assert not (tmp_path / "z.webp").exists()


def test_buchstabenkuerzel_sind_angemeldet(fenster):
    wurzel, _app = fenster()
    for folge in ("<Control-Key-g>", "<Control-Key-G>", "<Control-Key-1>", "<Control-Key-0>"):
        assert wurzel.bind(folge), folge


@pytest.mark.parametrize("ziel", ["JPEG", "BMP", "PPM", "ICO", "WebP", "AVIF", "GIF"])
def test_konverter_macht_16bit_graustufen_nicht_weiss(konverter, tmp_path, ziel):
    quelle, pfad = tmp_path / "grau.png", tmp_path / "ziel.dat"
    Image.new("I;16", (32, 32), 20000).save(quelle)
    konverter.convert_image(str(quelle), str(pfad), ziel, 90)
    with Image.open(pfad) as bild:
        assert nah(bild.convert("RGB").getpixel((16, 16)), (78, 78, 78), 3)


@pytest.mark.parametrize("ziel", ["PNG", "TIFF"])
def test_konverter_behaelt_16_bit_wo_es_geht(konverter, tmp_path, ziel):
    quelle, pfad = tmp_path / "grau.png", tmp_path / "ziel.dat"
    Image.new("I;16", (32, 32), 20000).save(quelle)
    konverter.convert_image(str(quelle), str(pfad), ziel, 90)
    with Image.open(pfad) as bild:
        assert bild.getpixel((16, 16)) == 20000


@pytest.mark.parametrize(("wert", "erwartet"), [(200, 200), (20000, 78)])
def test_32bit_graustufen_behalten_ihre_helligkeit(toolbox, wert, erwartet):
    bild = toolbox.to_rgba(Image.new("I", (8, 8), wert))
    assert bild.getpixel((4, 4)) == (erwartet, erwartet, erwartet, 255)


def test_heic_mit_mehreren_bildern(toolbox, konverter, tmp_path):
    if not toolbox.HAS_HEIF:
        assert not os.environ.get("HEIC_PFLICHT"), "pillow-heif fehlt"
        pytest.skip("pillow-heif ist nicht installiert")
    pfad = tmp_path / "serie.heic"
    flaeche(ROT, (64, 64)).convert("RGB").save(
        pfad, "HEIF", save_all=True, append_images=[flaeche(BLAU, (64, 64)).convert("RGB")])
    fertig, _dauern = toolbox.build_animation([str(pfad)], (64, 64), 70)
    assert len(fertig) == 2
    assert nah(fertig[1].getpixel((32, 32)), BLAU)
    assert konverter.convert_image(str(pfad), str(tmp_path / "z.png"), "PNG", 90) == 1


def test_neue_quelle_wartet_auf_laufende_arbeit(toolbox, monkeypatch, zerleger, gif, tmp_path):
    laden(zerleger, gif, tmp_path / "aus")
    gefragt = []
    monkeypatch.setattr(toolbox.filedialog, "askopenfilename", lambda **_k: gefragt.append(1))
    zerleger._set_busy(True)
    zerleger.pick_source()
    assert not gefragt
    assert zerleger.busy
    assert zerleger.loaded == str(gif)


def test_lesbare_bilder_werden_nicht_beanstandet(ersteller, bilder):
    def text():
        return ersteller.summary.cget("text")

    ersteller.refresh_list()
    assert "lesen" not in text()
    ersteller.files = list(bilder)
    ersteller.refresh_list()
    assert "lesen" not in text()
    ersteller.width.set("123")
    ersteller.refresh_list()
    assert "lesen" not in text()


def test_konverter_darf_die_quelle_selbst_ersetzen(toolbox, konverter, gif):
    assert konverter.convert_image(str(gif), str(gif), "GIF", 90) == 0
    assert lesen(toolbox, gif)[1] == [100, 250, 400]


def test_aufraeumen_verdraengt_die_ursache_nicht(toolbox, tmp_path, monkeypatch):
    monkeypatch.setattr(toolbox.os, "replace", raise_(OSError("voll")))
    monkeypatch.setattr(toolbox.os, "remove", raise_(OSError("gesperrt")))
    with pytest.raises(OSError, match="voll"):
        toolbox.write_file(str(tmp_path / "a.gif"), b"neu")
