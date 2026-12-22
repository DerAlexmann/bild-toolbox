"""Prueft, welche Dateien die Toolbox oeffnet - und welche ausdruecklich nicht."""

import ast
import subprocess
import sys
import threading
import warnings
from types import SimpleNamespace

import pytest
from conftest import SCRIPT
from PIL import Image


def _speichern(pfad, fmt, **optionen):
    Image.new("RGB", (40, 30), (200, 30, 40)).save(pfad, fmt, **optionen)
    return str(pfad)


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "BMP", "GIF", "WEBP", "AVIF", "TIFF", "PPM"])
def test_angebotene_formate_werden_geoeffnet(toolbox, tmp_path, fmt):
    pfad = _speichern(tmp_path / "bild.dat", fmt)
    with toolbox.open_image(pfad) as bild:
        bild.load()
        assert (bild.format, bild.size) == (fmt, (40, 30))


def test_ico_wird_geoeffnet(toolbox, tmp_path):
    pfad = tmp_path / "symbol.ico"
    Image.new("RGBA", (32, 32), (200, 30, 40, 255)).save(pfad, "ICO", sizes=[(32, 32)])
    assert toolbox.image_size(str(pfad)) == (32, 32)


def test_mpo_der_kameras_wird_geoeffnet(toolbox, tmp_path):
    zweites = Image.new("RGB", (40, 30))
    pfad = _speichern(tmp_path / "kamera.jpg", "MPO", save_all=True, append_images=[zweites])
    with toolbox.open_image(pfad) as bild:
        assert (bild.format, bild.n_frames) == ("MPO", 2)


@pytest.mark.parametrize("fmt", ["JPEG2000", "TGA", "PCX", "DDS"])
def test_fremde_formate_werden_trotz_passender_endung_abgelehnt(toolbox, tmp_path, fmt):
    pfad = _speichern(tmp_path / "foto.jpg", fmt)
    with Image.open(pfad) as bild:              # Pillow selbst wuerde sie oeffnen
        assert bild.format == fmt
    with pytest.raises(toolbox.UnidentifiedImageError):
        toolbox.open_image(pfad)
    assert toolbox.image_info(pfad) is None


def test_ohne_pillow_heif_geht_alles_andere_weiter(toolbox, tmp_path, monkeypatch):
    # Image.open() bricht bei einem nicht angemeldeten Namen mit KeyError ab -
    # ohne pillow-heif liesse sich dann gar kein Bild mehr oeffnen.
    Image.init()
    monkeypatch.delitem(Image.OPEN, "HEIF", raising=False)
    # PPM steht in der Liste hinter HEIF: Bei einem frueheren Format waere die
    # Suche schon vor dem fehlenden Namen fertig.
    pfad = _speichern(tmp_path / "bild.ppm", "PPM")
    assert toolbox.image_size(pfad) == (40, 30)


def test_nur_open_image_ruft_pillow_direkt_auf():
    # Ein direkter Aufruf an anderer Stelle umginge die Formatliste.
    baum = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    aufrufe = [ast.unparse(knoten) for knoten in ast.walk(baum)
               if isinstance(knoten, ast.Call) and ast.unparse(knoten.func) == "Image.open"]
    assert aufrufe == ["Image.open(source, formats=formats)"]


def test_erstes_bild_nach_dem_start_laesst_sich_oeffnen(tmp_path):
    # Pillow meldet seine Formate erst nach und nach an. In diesem Prozess sind
    # sie laengst da, weil andere Tests Bilder gespeichert haben - was beim
    # Programmstart gilt, zeigt nur ein frischer Prozess.
    pfad = _speichern(tmp_path / "bild.png", "PNG")
    code = ("import sys; from importlib.machinery import SourceFileLoader as L; "
            "import importlib.util as u; l = L('bt', sys.argv[1]); "
            "m = u.module_from_spec(u.spec_from_loader('bt', l)); l.exec_module(m); "
            "print(m.image_size(sys.argv[2]))")
    lauf = subprocess.run([sys.executable, "-c", code, str(SCRIPT), pfad],
                          capture_output=True, text=True, timeout=60)
    assert lauf.stdout.strip() == "(40, 30)", lauf.stderr


def test_jede_angebotene_endung_hat_ein_erlaubtes_format(toolbox):
    # Eine neue Endung ohne ihr Format stuende im Dateidialog, liesse sich aber
    # nicht oeffnen. HEIF kennt Pillow nur mit pillow-heif.
    Image.init()
    formate = {".heic": "HEIF", ".heif": "HEIF", **Image.registered_extensions()}
    ohne = [endung for endung in toolbox.IMAGE_EXTENSIONS
            if formate.get(endung) not in toolbox.IMAGE_FORMATS]
    assert not ohne, f"Endungen ohne erlaubtes Format: {ohne}"


def test_dimensions_filter_uebergeht_fremde_formate_ohne_fehler(toolbox, tmp_path):
    klein = _speichern(tmp_path / "klein.png", "PNG")
    _speichern(tmp_path / "fremd.jpg", "JPEG2000")
    (tmp_path / "notiz.txt").write_text("kein Bild", encoding="utf-8")

    ergebnis = []
    seite = SimpleNamespace(cancel_event=threading.Event(), status=None, _scan_done="fertig",
                            ui=lambda ziel, *werte: ergebnis.append((ziel, werte)))
    klasse = next(wert for wert in vars(toolbox).values()
                  if isinstance(wert, type) and "_scan_worker" in vars(wert)
                  and "target" in wert._scan_worker.__code__.co_varnames)
    klasse._scan_worker(seite, str(tmp_path), False, 100, None)

    kandidaten, geprueft, fehler, _schwelle = dict(ergebnis)["fertig"]
    assert kandidaten == [(klein, 40, 30)]
    assert (geprueft, fehler) == (1, 0)


def test_average_hash_kommt_ohne_auslaufende_funktionen_aus(toolbox, tmp_path):
    # Die obere Haelfte weiss, die untere schwarz: 32 gesetzte, 32 leere Bits.
    # Der Aufruf faengt jeden Fehler ab und liefert None - faellt eine Funktion
    # von Pillow weg, faende die Suche nach aehnlichen Bildern still nichts mehr.
    bild = Image.new("L", (8, 8), 0)
    bild.paste(255, (0, 0, 8, 4))
    pfad = tmp_path / "haelften.png"
    bild.save(pfad)
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        assert toolbox.average_hash(str(pfad)) == 0xFFFFFFFF00000000


@pytest.mark.parametrize(("sprache", "text"), [
    ("de", "Format wird nicht unterstützt oder die Datei ist beschädigt."),
    ("en", "The format is not supported or the file is damaged."),
])
def test_ablehnung_wird_verstaendlich_begruendet(toolbox, tmp_path, monkeypatch, sprache, text):
    monkeypatch.setattr(toolbox._, "language", sprache)
    pfad = _speichern(tmp_path / "foto.jpg", "JPEG2000")
    with pytest.raises(toolbox.UnidentifiedImageError) as fehler:
        toolbox.open_image(pfad)
    assert str(fehler.value) == text


def _umbenennen_vorschau(fenster, ordner, muster):
    _wurzel, app = fenster()
    seite = app.module("rename")
    seite.folder.set(str(ordner))
    seite.pattern.set(muster)
    seite.preview()
    namen = [ziel.replace("\\", "/").rsplit("/", 1)[1] for _quelle, ziel in seite.plan]
    return namen, seite.summary.cget("text"), str(seite.run_btn.cget("state"))


def test_umbenennen_laesst_unlesbare_dateien_bei_groessenmuster_aus(fenster, tmp_path):
    _speichern(tmp_path / "a.jpg", "JPEG2000")
    _speichern(tmp_path / "b.png", "PNG")
    namen, text, _zustand = _umbenennen_vorschau(fenster, tmp_path, "{counter}_{w}x{h}")
    assert namen == ["1_40x30.png"]             # die Nummer bleibt lueckenlos
    assert text == "1 Dateien werden umbenannt. 1 nicht lesbare Datei(en) ausgelassen."


def test_umbenennen_ohne_groesse_nimmt_jede_datei_mit(fenster, tmp_path):
    _speichern(tmp_path / "a.jpg", "JPEG2000")
    namen, text, _zustand = _umbenennen_vorschau(fenster, tmp_path, "bild_{counter}")
    assert namen == ["bild_1.jpg"]
    assert text == "1 Dateien werden umbenannt."


def test_umbenennen_nur_unlesbare_dateien(fenster, tmp_path):
    _speichern(tmp_path / "a.jpg", "JPEG2000")
    namen, text, zustand = _umbenennen_vorschau(fenster, tmp_path, "{name}_{w}")
    assert (namen, zustand) == ([], "disabled")
    assert text == "Keine Datei zum Umbenennen. 1 nicht lesbare Datei(en) ausgelassen."


def test_umbenennen_erkennt_groesse_mit_formatangabe(fenster, tmp_path):
    _speichern(tmp_path / "a.jpg", "JPEG2000")
    _speichern(tmp_path / "b.png", "PNG")
    namen, text, _zustand = _umbenennen_vorschau(fenster, tmp_path, "{w:04d}_{counter}")
    assert namen == ["0040_1.png"]
    assert text.endswith("1 nicht lesbare Datei(en) ausgelassen.")


def test_umbenennen_meldet_ausgelassene_auch_bei_doppelten_namen(fenster, tmp_path):
    _speichern(tmp_path / "a.jpg", "JPEG2000")
    _speichern(tmp_path / "b.png", "PNG")
    _speichern(tmp_path / "c.png", "PNG")
    _namen, text, zustand = _umbenennen_vorschau(fenster, tmp_path, "{w}x{h}")
    assert "1 doppelte Zielnamen" in text
    assert text.endswith("1 nicht lesbare Datei(en) ausgelassen.")
    assert zustand == "disabled"
