"""TASK-118: Dateiausgabe Markdown (ARCH-051, SIC-13/-14): Namensbildung, nur neu, Ordner, Befehl, lokale Aktion.

Kein echter Ausgabeordner: alles in ``tmp_path``; Fake-Modell mit Drehbuch.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import replace

import pytest

from jarvis.config import lade
from jarvis.core.ausgabe import Ausgabe, AusgabeFehler, dateiname_aus_titel
from jarvis.core.ports import Anfrage
from jarvis.model.port import Abbruchsignal
from jarvis.sec.schwaerzung import Schwaerzer
from tests.fakes import Antwort
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START
from tests.test_orchestrator import bauen, meta

KONF = lade().ausgabe


def _aus(tmp_path, **ueber):
    wurzel = tmp_path / "Out"
    wurzel.mkdir(parents=True, exist_ok=True)
    konf = replace(KONF, ordner=str(wurzel), **ueber)
    return Ausgabe(konf, tmp_path / "home", SimulierteUhr(START), Schwaerzer()), wurzel


def _dateien(wurzel):
    return sorted(p for p in wurzel.rglob("*") if p.is_file())


# ── Konfiguration ─────────────────────────────────────────────────────────────


def test_vorgabe_ordner_formate_und_keine_grenzen():
    assert KONF.ordner == "~/NetworkDrives/Data/JarvisOut"
    assert KONF.formate == ("md", "pdf", "csv")  # pdf seit TASK-127, csv seit DEC-009
    assert KONF.max_bytes == 0
    assert KONF.max_dateien_tag == 0
    assert KONF.max_ordner_bytes == 0
    assert not KONF.immer_erlaubt
    assert KONF.befehl_woerter


# ── Namensbildung ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("titel,erwartet", [
    ("Cronjob einrichten", "cronjob-einrichten"),
    ("Größe über Äpfel", "größe-über-äpfel"),
    ("../../etc/passwd", "etc-passwd"),
    ("a/b\\c", "a-b-c"),
    ("..", "notiz"),
    ("", "notiz"),
    ("   ", "notiz"),
    ("!!!", "notiz"),
    ("Rezept: Käse & Brot", "rezept-käse-brot"),
    ("x" * 100, "x" * 60),
    ("-führender Strich", "führender-strich"),
    ("datei.sh", "datei-sh"),
])
def test_titel_wird_reduziert(titel, erwartet):
    assert dateiname_aus_titel(titel) == erwartet


def test_pfad_traversal_bleibt_im_monatsordner(tmp_path):
    a, wurzel = _aus(tmp_path)
    r = a.schreibe("../../../evil", "md", "# x", "test")
    assert r.pfad.parent == wurzel / "2026-12"
    assert r.pfad.resolve().is_relative_to(wurzel.resolve())
    assert not (tmp_path / "evil.md").exists()


def test_dateiname_hat_datum_zeit_und_endung(tmp_path):
    a, wurzel = _aus(tmp_path)
    r = a.schreibe("Cronjob", "md", "# Cron", "test")
    assert r.pfad.name == f"{START:%Y-%m-%d}_{START:%H%M}_cronjob.md"
    assert r.pfad.parent.name == f"{START:%Y-%m}"


# ── Ordner ────────────────────────────────────────────────────────────────────


def test_fehlende_wurzel_wird_nie_angelegt(tmp_path):
    konf = replace(KONF, ordner=str(tmp_path / "NetworkDrives" / "Data" / "JarvisOut"))
    a = Ausgabe(konf, tmp_path / "home", SimulierteUhr(START), Schwaerzer())
    with pytest.raises(AusgabeFehler):
        a.schreibe("x", "md", "# x", "test")
    assert not (tmp_path / "NetworkDrives").exists()


def test_monatsordner_wird_vom_kern_angelegt(tmp_path):
    a, wurzel = _aus(tmp_path)
    assert not (wurzel / f"{START:%Y-%m}").exists()
    a.schreibe("x", "md", "# x", "test")
    assert (wurzel / f"{START:%Y-%m}").is_dir()


def test_wurzel_als_verknuepfung_wird_abgelehnt(tmp_path):
    echt = tmp_path / "echt"
    echt.mkdir()
    link = tmp_path / "Out"
    link.symlink_to(echt)
    a = Ausgabe(replace(KONF, ordner=str(link)), tmp_path / "home", SimulierteUhr(START), Schwaerzer())
    with pytest.raises(AusgabeFehler):
        a.schreibe("x", "md", "# x", "test")
    assert not list(echt.iterdir())


def test_monatsordner_als_verknuepfung_wird_abgelehnt(tmp_path):
    a, wurzel = _aus(tmp_path)
    fremd = tmp_path / "fremd"
    fremd.mkdir()
    (wurzel / f"{START:%Y-%m}").symlink_to(fremd)
    with pytest.raises(AusgabeFehler):
        a.schreibe("x", "md", "# x", "test")
    assert not list(fremd.iterdir())


def test_ziel_als_verknuepfung_wird_nicht_beschrieben(tmp_path):
    a, wurzel = _aus(tmp_path)
    ziel = tmp_path / "geheim.txt"
    ziel.write_text("alt")
    monat = wurzel / f"{START:%Y-%m}"
    monat.mkdir()
    (monat / f"{START:%Y-%m-%d}_{START:%H%M}_x.md").symlink_to(ziel)
    r = a.schreibe("x", "md", "# neu", "test")
    assert ziel.read_text() == "alt"
    assert r.pfad.name.endswith("_x-2.md") and not r.pfad.is_symlink()


# ── nur neu ───────────────────────────────────────────────────────────────────


def test_bestehende_datei_wird_nie_ersetzt(tmp_path):
    a, _ = _aus(tmp_path)
    r1 = a.schreibe("x", "md", "# eins", "test")
    r2 = a.schreibe("x", "md", "# zwei", "test")
    r3 = a.schreibe("x", "md", "# drei", "test")
    assert r1.pfad.name.endswith("_x.md") and r2.pfad.name.endswith("_x-2.md") and r3.pfad.name.endswith("_x-3.md")
    assert "eins" in r1.pfad.read_text(encoding="utf-8")
    assert "zwei" in r2.pfad.read_text(encoding="utf-8")


def test_kein_temporaerer_rest(tmp_path):
    a, wurzel = _aus(tmp_path)
    a.schreibe("x", "md", "# x", "test")
    assert not [p for p in _dateien(wurzel) if p.name.startswith(".teil")]


# ── Formate ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("fmt", ["sh", "py", "desktop", "html", "htm", "js", "exe", "bat", "jar", "svg", "txt", "",
                                 "md/../x"])
def test_nur_positivliste_und_nie_aktive_endungen(tmp_path, fmt):
    a, wurzel = _aus(tmp_path)
    with pytest.raises(AusgabeFehler):
        a.schreibe("x", fmt, "# x", "test")
    assert not _dateien(wurzel)


def test_aktive_endung_ist_auch_per_konfiguration_gesperrt(tmp_path):
    a, wurzel = _aus(tmp_path, formate=("md", "sh"))
    with pytest.raises(AusgabeFehler):
        a.schreibe("x", "sh", "echo hi", "test")
    assert not _dateien(wurzel)


# ── Inhalt ────────────────────────────────────────────────────────────────────


def test_kopf_mit_herkunft_und_schwaerzung(tmp_path):
    s = Schwaerzer()
    schluessel = "sk-" + "ant-" + "test-0123456789abcdefghij"
    s.registriere(schluessel)
    wurzel = tmp_path / "Out"
    wurzel.mkdir()
    a = Ausgabe(replace(KONF, ordner=str(wurzel)), tmp_path / "home", SimulierteUhr(START), s)
    r = a.schreibe("Notiz", "md", f"# Titel\nSchlüssel {schluessel}", "test")
    text = r.pfad.read_text(encoding="utf-8")
    assert text.startswith("---\n") and "quelle: Jarvis" in text and "Notiz" in text
    assert schluessel not in text and "# Titel" in text


def test_titel_im_kopf_kann_keine_zeilen_einschleusen(tmp_path):
    a, _ = _aus(tmp_path)
    r = a.schreibe("a\nquelle: boese\n---", "md", "# x", "test")
    zeilen = r.pfad.read_text(encoding="utf-8").splitlines()
    assert sum(z.startswith("quelle:") for z in zeilen) == 1
    assert zeilen.count("---") == 2


def test_keine_grenzen_in_der_voreinstellung_aber_konfigurierbar(tmp_path):
    a, _ = _aus(tmp_path)
    assert a.schreibe("gross", "md", "x" * 5_000_000, "test").bytes > 5_000_000
    b, wurzel = _aus(tmp_path / "zwei", max_bytes=100)
    with pytest.raises(AusgabeFehler):
        b.schreibe("gross", "md", "x" * 1000, "test")
    assert not _dateien(wurzel)


def test_grenze_dateien_pro_tag(tmp_path):
    a, wurzel = _aus(tmp_path, max_dateien_tag=2)
    a.schreibe("eins", "md", "a", "test")
    a.schreibe("zwei", "md", "b", "test")
    with pytest.raises(AusgabeFehler):
        a.schreibe("drei", "md", "c", "test")
    assert len(_dateien(wurzel)) == 2


def test_grenze_dateien_pro_tag_zaehlt_nur_den_heutigen_tag(tmp_path):
    a, wurzel = _aus(tmp_path, max_dateien_tag=1)
    monat = wurzel / f"{START:%Y-%m}"
    monat.mkdir()
    (monat / "1999-01-01_0000_alt.md").write_text("x", encoding="utf-8")
    a.schreibe("heute", "md", "a", "test")
    assert len(_dateien(wurzel)) == 2


def test_grenze_ordnergroesse(tmp_path):
    a, wurzel = _aus(tmp_path, max_ordner_bytes=400)
    a.schreibe("eins", "md", "x" * 100, "test")
    with pytest.raises(AusgabeFehler):
        a.schreibe("zwei", "md", "x" * 1000, "test")
    assert len(_dateien(wurzel)) == 1


# ── Journal ───────────────────────────────────────────────────────────────────


def test_journal_ohne_inhalt_mit_pruefsumme(tmp_path):
    a, _ = _aus(tmp_path)
    r = a.schreibe("Geheimtitel", "md", "# Streng vertraulicher Inhalt", "befehl")
    zeilen = (tmp_path / "home" / "ausgabe" / "journal.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(zeilen) == 1
    e = json.loads(zeilen[0])
    assert e["format"] == "md" and e["quelle"] == "befehl" and e["bytes"] == r.bytes
    assert e["sha256"] == hashlib.sha256(r.pfad.read_bytes()).hexdigest()
    assert e["datei"].endswith(r.pfad.name) and "vertraulich" not in zeilen[0]
    assert {"zeit", "datei", "format", "bytes", "sha256", "quelle"} <= set(e)


# ── Erlaubnis „immer“ ─────────────────────────────────────────────────────────


def test_erlaubnis_wird_gespeichert_und_ueberlebt_neustart(tmp_path):
    a, wurzel = _aus(tmp_path)
    assert not a.erlaubt
    a.erlaube_immer()
    assert a.erlaubt
    b = Ausgabe(replace(KONF, ordner=str(wurzel)), tmp_path / "home", SimulierteUhr(START), Schwaerzer())
    assert b.erlaubt


# ── Orchestrator: lokale Aktion und Befehl ────────────────────────────────────


def _antwort(titel="Cronjob", fmt="md", anzeige="## Cron\n1. crontab -e"):
    m = json.loads(meta())
    m["lokale_aktion"] = {"name": "datei_schreiben", "argumente": {"titel": titel, "format": fmt}}
    return Antwort(f"<sprechtext>Mache ich. Moment.</sprechtext><anzeige>{anzeige}</anzeige>"
                   f"<meta>{json.dumps(m)}</meta>")


def _frage(o, text):
    return list(o.bearbeite(Anfrage(text), Abbruchsignal()))


def _bau(tmp_path, *drehbuch, immer=True, **kw):
    a, wurzel = _aus(tmp_path, immer_erlaubt=immer)
    o, fake, sprecher, befehle = bauen(*drehbuch, ausgabe=a, **kw)
    gesendet = []
    befehle._anzeige = gesendet.append
    return o, fake, befehle, wurzel, gesendet, a


def test_aktion_schreibt_die_langfassung_und_meldet_den_dateinamen(tmp_path):
    o, _, _, wurzel, gesendet, _ = _bau(tmp_path, _antwort())
    gesprochen = " ".join(_frage(o, "Leg das bitte als Datei ab, Cronjob"))
    dateien = _dateien(wurzel)
    assert len(dateien) == 1
    assert "crontab -e" in dateien[0].read_text(encoding="utf-8")
    assert "Gespeichert als" in gesprochen and "Ausgabeordner" in gesprochen
    assert any(dateien[0].name in str(n.get("text", "")) for n in gesendet)


def test_aktion_mit_fremdem_format_schreibt_nichts(tmp_path):
    o, _, _, wurzel, _, _ = _bau(tmp_path, _antwort(fmt="txt"))
    gesprochen = " ".join(_frage(o, "Mach daraus eine Datei"))
    assert not _dateien(wurzel)
    assert "nicht" in gesprochen.lower()


def test_aktion_ohne_ausgabeordner_meldet_es_und_legt_nichts_an(tmp_path):
    a = Ausgabe(replace(KONF, ordner=str(tmp_path / "fehlt" / "Out"), immer_erlaubt=True), tmp_path / "h",
                SimulierteUhr(START), Schwaerzer())
    o, *_ = bauen(_antwort(), ausgabe=a)
    gesprochen = " ".join(_frage(o, "Als Datei bitte"))
    assert "nicht" in gesprochen.lower()
    assert not (tmp_path / "fehlt").exists()


def test_erstes_mal_fragt_jarvis_und_immer_wird_gespeichert(tmp_path):
    o, fake, _, wurzel, _, a = _bau(tmp_path, _antwort(), _antwort("Zwei"), immer=False)
    gesprochen = " ".join(_frage(o, "Mach daraus bitte eine Datei"))
    assert "immer" in gesprochen.lower() and not _dateien(wurzel)
    antwort = " ".join(_frage(o, "immer"))
    assert "Gespeichert als" in antwort and len(_dateien(wurzel)) == 1 and a.erlaubt
    aufrufe = fake.aufrufe
    assert "Gespeichert als" in " ".join(_frage(o, "Und das hier auch als Datei"))
    assert len(_dateien(wurzel)) == 2 and fake.aufrufe == aufrufe + 1  # keine Frage mehr


def _journal_quellen(a):
    zeilen = (a._daten / "journal.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(z)["quelle"] for z in zeilen]


def test_journal_quelle_modell_auch_nach_rueckfrage(tmp_path):
    o, _, _, _, _, a = _bau(tmp_path, _antwort(), immer=False)
    _frage(o, "Mach daraus bitte eine Datei")
    _frage(o, "ja")
    assert _journal_quellen(a) == ["modell"]


def test_journal_quelle_befehl_nach_rueckfrage(tmp_path):
    o, _, befehle, _, _, a = _bau(tmp_path, Antwort(f"<sprechtext>Ok.</sprechtext><meta>{meta()}</meta>"), immer=False)
    _frage(o, "Wie richte ich ein Backup ein?")
    befehle.melde_langfassung("a1", "## Backup\nrsync -a")
    _frage(o, "Jarvis, schreib mir das als Datei")
    _frage(o, "ja")
    assert _journal_quellen(a) == ["befehl"]


def test_nein_schreibt_nichts_und_speichert_keine_erlaubnis(tmp_path):
    o, _, _, wurzel, _, a = _bau(tmp_path, _antwort(), immer=False)
    _frage(o, "Mach daraus bitte eine Datei")
    assert "nicht" in " ".join(_frage(o, "nein")).lower()
    assert not _dateien(wurzel) and not a.erlaubt


def test_ja_schreibt_einmal_ohne_dauerhafte_erlaubnis(tmp_path):
    o, _, _, wurzel, _, a = _bau(tmp_path, _antwort(), immer=False)
    _frage(o, "Mach daraus bitte eine Datei")
    assert "Gespeichert als" in " ".join(_frage(o, "ja"))
    assert len(_dateien(wurzel)) == 1 and not a.erlaubt


def test_befehl_schreibt_letzte_langfassung_ohne_modellaufruf(tmp_path):
    o, fake, befehle, wurzel, gesendet, _ = _bau(tmp_path, Antwort(
        "<sprechtext>Das geht so. Details stehen auf dem Bildschirm.</sprechtext>"
        f"<anzeige>## Backup einrichten\nrsync -a</anzeige><meta>{meta()}</meta>"))
    _frage(o, "Wie richte ich ein Backup ein?")
    befehle.melde_langfassung("a1", "## Backup einrichten\nrsync -a")
    aufrufe = fake.aufrufe
    gesprochen = " ".join(_frage(o, "Jarvis, schreib mir das als Datei"))
    assert fake.aufrufe == aufrufe
    dateien = _dateien(wurzel)
    assert len(dateien) == 1 and "rsync -a" in dateien[0].read_text(encoding="utf-8")
    assert "backup-einrichten" in dateien[0].name and "Gespeichert als" in gesprochen


def test_befehl_ohne_langfassung_sagt_es(tmp_path):
    o, fake, _, wurzel, _, _ = _bau(tmp_path)
    gesprochen = " ".join(_frage(o, "schreib mir das als datei"))
    assert not _dateien(wurzel) and fake.aufrufe == 0 and "nichts" in gesprochen.lower()


def test_ohne_ausgabe_baustein_ist_die_aktion_wirkungslos(tmp_path):
    o, *_ = bauen(_antwort())
    assert _frage(o, "Als Datei")  # kein Absturz, kein Schreiben


def test_anfrageprotokoll_nennt_aktion_ohne_inhalt(tmp_path):
    from jarvis.core.protokoll import Anfrageprotokoll
    uhr = SimulierteUhr(START)
    p = Anfrageprotokoll(tmp_path / "home", uhr, Schwaerzer())
    o, *_ = _bau(tmp_path, _antwort(anzeige="## Streng geheimer Text"), protokoll=p)
    _frage(o, "Mach daraus bitte eine Datei")
    text = "".join(f.read_text(encoding="utf-8") for f in (tmp_path / "home" / "protokoll").glob("*.jsonl"))
    assert '"aktion": "datei_schreiben"' in text and "geheimer" not in text


def test_os_flags_nofollow_verfuegbar():
    assert hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_EXCL")
