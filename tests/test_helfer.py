"""Prueft die kleinen Hilfsfunktionen, die ueberall benutzt werden."""

import pytest
from PIL import Image


@pytest.mark.parametrize(
    ("bytes_", "erwartet"),
    [
        (0, "0 B"),
        (512, "512 B"),
        (1024, "1.0 KB"),
        (1536, "1.5 KB"),
        (1024 * 1024, "1.0 MB"),
        (1024 * 1024 * 1024, "1.0 GB"),
        (5 * 1024 * 1024 * 1024, "5.0 GB"),
    ],
)
def test_human_size(toolbox, bytes_, erwartet):
    assert toolbox.human_size(bytes_) == erwartet


def test_unique_path_laesst_freie_namen_unveraendert(toolbox, tmp_path):
    ziel = tmp_path / "bild.jpg"
    assert toolbox.unique_path(str(ziel)) == str(ziel)


def test_unique_path_zaehlt_hoch(toolbox, tmp_path):
    (tmp_path / "bild.jpg").write_bytes(b"")
    erster = toolbox.unique_path(str(tmp_path / "bild.jpg"))
    assert erster.endswith("bild_1.jpg")

    (tmp_path / "bild_1.jpg").write_bytes(b"")
    zweiter = toolbox.unique_path(str(tmp_path / "bild.jpg"))
    assert zweiter.endswith("bild_2.jpg")


def test_unique_path_erhaelt_die_endung(toolbox, tmp_path):
    (tmp_path / "archiv.tar.gz").write_bytes(b"")
    neu = toolbox.unique_path(str(tmp_path / "archiv.tar.gz"))
    assert neu.endswith("archiv.tar_1.gz")


@pytest.mark.parametrize(
    ("a", "b", "abstand"),
    [
        (0b0000, 0b0000, 0),
        (0b0001, 0b0000, 1),
        (0b1111, 0b0000, 4),
        (0b1010, 0b0101, 4),
        (0b1010, 0b1011, 1),
    ],
)
def test_hamming(toolbox, a, b, abstand):
    assert toolbox.hamming(a, b) == abstand


def test_md5_of_liest_die_datei(toolbox, tmp_path):
    datei = tmp_path / "inhalt.bin"
    datei.write_bytes(b"Bild-Toolbox")
    # Bekannter MD5 von b"Bild-Toolbox"
    import hashlib

    assert toolbox.md5_of(str(datei)) == hashlib.md5(b"Bild-Toolbox").hexdigest()


def test_md5_of_meldet_fehlende_dateien(toolbox, tmp_path):
    # md5_of reicht Datei-Fehler bewusst durch - die Aufrufer fangen sie ab.
    with pytest.raises(OSError):
        toolbox.md5_of(str(tmp_path / "gibt-es-nicht.bin"))


def test_md5_of_liest_grosse_dateien_blockweise(toolbox, tmp_path):
    import hashlib

    daten = b"x" * (3 * 1024 * 1024 + 17)
    datei = tmp_path / "gross.bin"
    datei.write_bytes(daten)
    assert toolbox.md5_of(str(datei)) == hashlib.md5(daten).hexdigest()


def test_config_wird_gelesen_und_geschrieben(toolbox, tmp_path, monkeypatch):
    ziel = tmp_path / "bild-toolbox.json"
    monkeypatch.setattr(toolbox, "config_path", lambda: str(ziel))

    assert toolbox.load_config() == {}
    toolbox.save_config({"language": "en", "theme": "dark"})
    assert toolbox.load_config() == {"language": "en", "theme": "dark"}


def test_kaputte_config_stuerzt_nicht_ab(toolbox, tmp_path, monkeypatch):
    ziel = tmp_path / "bild-toolbox.json"
    ziel.write_text("{kein gueltiges JSON", encoding="utf-8")
    monkeypatch.setattr(toolbox, "config_path", lambda: str(ziel))

    assert toolbox.load_config() == {}


# ------------------------------------------------- Graustufen mit 16 Bit

@pytest.fixture
def verlaeufe(tmp_path):
    """Zwei deutlich verschiedene Verlaeufe, je in 8 und in 16 Bit."""
    pfade = {}
    for name, bild in (("quer", Image.linear_gradient("L").rotate(90)),
                       ("hoch", Image.linear_gradient("L"))):
        for bits, fertig in ((8, bild), (16, bild.convert("I").point(
                lambda wert: wert * 256).convert("I;16"))):
            pfade[name, bits] = str(tmp_path / f"{name}{bits}.png")
            fertig.save(pfade[name, bits])
    return pfade


def test_verschiedene_16bit_bilder_gelten_nicht_als_aehnlich(toolbox, verlaeufe):
    werte = {name: toolbox.average_hash(pfad) for name, pfad in verlaeufe.items()}
    assert toolbox.hamming(werte["quer", 16], werte["hoch", 16]) > 20
    for name in ("quer", "hoch"):
        assert toolbox.hamming(werte[name, 16], werte[name, 8]) <= 2, (
            "Dasselbe Motiv in 8 und 16 Bit muss als aehnlich gelten")


def test_ansichten_zeigen_16bit_bilder_richtig(toolbox, fenster, verlaeufe, monkeypatch):
    _wurzel, app = fenster()
    gezeigt = []
    monkeypatch.setattr(toolbox.ImageTk, "PhotoImage", gezeigt.append)
    app.module("similar")._thumbnail(verlaeufe["hoch", 16])
    monkeypatch.undo()
    vergleich = app.module("compare")
    vergleich.load("left", verlaeufe["hoch", 16])
    for bild in (gezeigt[0], vergleich.images["left"]):
        dunkel, hell = bild.convert("L").getextrema()
        assert dunkel < 20 and hell > 235
        mitte = bild.convert("L").getpixel((bild.width // 2, bild.height // 2))
        assert 110 < mitte < 145, "die Mitte des Verlaufs ist mittelgrau"
