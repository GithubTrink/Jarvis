"""TASK-131: Mensch ↔ KI (Handänderung = neue Grundlage, gesperrt, eigene Abschnitte, entfernte Fakten und Themen,
Umbenennen) und Punkt-Pfad-Sperre mit unberührtem ``.obsidian``. Vertrag: DEC-008 Punkt 4, Konzept §10.4."""

from __future__ import annotations

import hashlib
import json
import os

import pytest

from jarvis.core.gedaechtnis_schreiber import MenschGewinnt, Schreiber, SchreiberFehler
from jarvis.core.themen import Themenverzeichnis, schreibe_hub
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

THEMEN = "brain/memory/themen"


def _s(tmp_path):
    uhr = SimulierteUhr(START)
    return Schreiber(tmp_path, uhr, Schwaerzer(), modell="fake"), uhr


def _thema(titel="Cronjob einrichten", **felder):
    op = {"op": "thema_anlegen", "titel": titel, "tags": [], "kurz": "Nächtliche Sicherung."}
    op.update(felder)
    return op


def _fakt(thema, text, quelle="a"):
    return {"op": "fakt_hinzufuegen", "thema": thema, "text": text, "quelle": quelle}


def _lauf(s, ops):
    with s.lauf() as lauf:
        return lauf.fuehre_aus(ops, {"a"})


def _journal(wurzel):
    zeilen = []
    for datei in sorted((wurzel / "brain" / ".gk" / "journal").glob("*.jsonl")):
        zeilen += [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines()]
    return zeilen


def _stand(wurzel):
    return json.loads((wurzel / "brain" / ".gk" / "stand.json").read_text(encoding="utf-8"))


def _datei(wurzel, stamm):
    return wurzel / THEMEN / f"{stamm}.md"


A = "memory_cronjob-einrichten"


@pytest.fixture
def s(tmp_path):
    s, _ = _s(tmp_path)
    _lauf(s, [_thema(), _fakt(A, "Läuft um drei.")])
    return s


# ── Kriterium 1: Handänderung = neue Grundlage ──────────────────────────────────────────────────


def test_handaenderung_wird_neue_grundlage_naechster_lauf_wirkt_handtext_bleibt(tmp_path, s):
    datei = _datei(tmp_path, A)
    datei.write_text(datei.read_text(encoding="utf-8").replace("## Notizen\n", "## Notizen\nMein Handtext.\n"),
                     encoding="utf-8")
    hand = datei.read_bytes()
    erg = _lauf(s, [_fakt(A, "Neu.")])
    assert erg[0].status == "mensch_geaendert"
    assert datei.read_bytes() == hand  # in diesem Lauf nichts geschrieben
    assert not (tmp_path / "brain" / "memory" / "_eingang" / "vorschlaege.md").exists()  # kein Vorschlag mehr
    assert any(z["status"] == "mensch_geaendert" and z["datei"] == f"{THEMEN}/{A}.md" for z in _journal(tmp_path))
    assert _stand(tmp_path)["dateien"][f"{THEMEN}/{A}.md"] == hashlib.sha256(hand).hexdigest()  # neue Grundlage
    erg = _lauf(s, [_fakt(A, "Neu.")])  # im nächsten Lauf neu geplant
    assert erg[0].status == "ok"
    text = datei.read_text(encoding="utf-8")
    assert "Neu." in text and "Mein Handtext." in text


# ── Kriterium 2: gesperrt, verwaltet: mensch, ohne Kopf ─────────────────────────────────────────

_OPS = {
    "fakt_hinzufuegen": lambda t: _fakt(t, "Neu."),
    "kurz_setzen": lambda t: {"op": "kurz_setzen", "thema": t, "kurz": "Neue Kurzfassung."},
    "widerspruch_melden": lambda t: {"op": "widerspruch_melden", "thema": t, "text": "Passt nicht.", "quelle": "a"},
    "verweis_setzen": lambda t: {"op": "verweis_setzen", "thema": t, "auf": A},
}


def _sperre_setzen(tmp_path, fall):
    datei = _datei(tmp_path, "memory_fremd")
    kopf = _datei(tmp_path, A).read_text(encoding="utf-8").replace("Cronjob einrichten", "Fremd")
    if fall == "gesperrt":
        text = kopf.replace("gesperrt: false", "gesperrt: true")
    elif fall == "gesperrt_in_anfuehrung":
        text = kopf.replace("gesperrt: false", 'gesperrt: "true"')
    elif fall == "mensch":
        text = kopf.replace("verwaltet: jarvis", "verwaltet: mensch")
    else:  # ohne Kopf
        text = "# Meine Notiz\n\n## Fakten\n- von Hand\n"
    datei.write_text(text, encoding="utf-8")
    return datei


@pytest.mark.parametrize("fall", ["gesperrt", "gesperrt_in_anfuehrung", "mensch", "ohne_kopf"])
@pytest.mark.parametrize("name", sorted(_OPS))
def test_geschuetzte_datei_wird_nie_geaendert(tmp_path, s, fall, name):
    datei = _sperre_setzen(tmp_path, fall)
    _lauf(s, [_fakt(A, "Anstoß.")])  # nur damit der Stand bekannt ist; die geschützte Datei ist nicht darin
    vorher = datei.read_bytes()
    erg = _lauf(s, [_OPS[name]("memory_fremd")])
    assert erg[0].status in ("vorschlag", "mensch_geaendert", "abgelehnt")
    assert datei.read_bytes() == vorher


def test_verweis_auf_eine_gesperrte_datei_ist_erlaubt(tmp_path, s):
    _sperre_setzen(tmp_path, "gesperrt")
    erg = _lauf(s, [{"op": "verweis_setzen", "thema": A, "auf": "memory_fremd"}])
    assert erg[0].status == "ok"
    assert "[[memory_fremd]]" in _datei(tmp_path, A).read_text(encoding="utf-8")


def test_datei_des_menschen_wird_nie_verschoben(tmp_path, s):
    for fall in ("gesperrt", "mensch", "ohne_kopf"):
        datei = _sperre_setzen(tmp_path, fall)
        with s.lauf() as lauf, pytest.raises(MenschGewinnt):
            lauf.entferne(f"{THEMEN}/memory_fremd.md")
        assert datei.exists()


def test_themenliste_gesperrt_oder_vom_menschen_bleibt(tmp_path, s):
    with s.lauf() as lauf:
        schreibe_hub(lauf, Themenverzeichnis(tmp_path).alle(), "2026-12-17")
    hub = tmp_path / "brain" / "memory" / "MEMORY.md"
    hub.write_text(hub.read_text(encoding="utf-8").replace("verwaltet: jarvis", "verwaltet: mensch"), encoding="utf-8")
    vorher = hub.read_bytes()
    _lauf(s, [_thema("Zweites Thema")])
    with s.lauf() as lauf:
        assert schreibe_hub(lauf, Themenverzeichnis(tmp_path).alle(), "2026-12-18") == "vorschlag"
    assert hub.read_bytes() == vorher


# ── Kriterium 3: eigene Abschnitte bleiben byte-gleich ──────────────────────────────────────────


def _abschnitt(text, name):
    kopf, _, rest = text.partition(f"\n## {name}\n")
    return rest.split("\n## ", 1)[0]


def test_notizen_und_unbekannte_abschnitte_bleiben_nach_zehn_operationen_byte_gleich(tmp_path, s):
    datei = _datei(tmp_path, A)
    text = datei.read_text(encoding="utf-8")
    text = text.replace("\n## Fakten\n", "\n## Eigenes\nMein *eigener* Text\nmit zweiter Zeile.\n\n## Fakten\n", 1)
    text = text.replace("## Notizen\n", "## Notizen\nMeine Notiz.\n\n### Unterüberschrift\nNoch mehr.\n")
    datei.write_text(text, encoding="utf-8")
    _lauf(s, [_fakt(A, "Anstoß.")])  # nimmt die Handänderung als neue Grundlage
    eigene = {n: _abschnitt(datei.read_text(encoding="utf-8"), n) for n in ("Eigenes", "Notizen")}
    assert "eigener" in eigene["Eigenes"] and "Meine Notiz." in eigene["Notizen"]
    ops = []
    for i in range(3):
        ops += [_fakt(A, f"Fakt Nummer {i}."), {"op": "kurz_setzen", "thema": A, "kurz": f"Kurz {i}."},
                {"op": "widerspruch_melden", "thema": A, "text": f"Widerspruch {i}.", "quelle": "a"}]
    ops.append({"op": "verweis_setzen", "thema": A, "auf": A})
    for op in ops:
        assert _lauf(s, [op])[0].status == "ok"
    text = datei.read_text(encoding="utf-8")
    for name, vorher in eigene.items():
        assert _abschnitt(text, name) == vorher  # byte-gleich
    assert "Kurz 2." in text and "Fakt Nummer 2." in text


# ── Kriterium 4: vom Menschen entfernte Fakten ──────────────────────────────────────────────────


def test_vom_menschen_entfernter_fakt_wird_nicht_erneut_angelegt(tmp_path, s):
    datei = _datei(tmp_path, A)
    zeilen = [z for z in datei.read_text(encoding="utf-8").splitlines(keepends=True) if "Läuft um drei." not in z]
    datei.write_text("".join(zeilen), encoding="utf-8")
    hand = datei.read_bytes()
    erg = _lauf(s, [_fakt(A, "Läuft um drei.")])
    assert erg[0].status == "vom_menschen_entfernt"
    assert datei.read_bytes() == hand
    assert any(z["status"] == "vom_menschen_entfernt" for z in _journal(tmp_path))
    anker = _stand(tmp_path)["vom_menschen_entfernt"][f"{THEMEN}/{A}.md"]
    assert len(anker) == 1 and anker[0].startswith("f-")
    erg = _lauf(s, [_fakt(A, "Läuft um drei.")])  # auch später
    assert erg[0].status == "vom_menschen_entfernt" and datei.read_bytes() == hand
    assert _lauf(s, [_fakt(A, "Etwas anderes.")])[0].status == "ok"  # andere Fakten gehen weiter


# ── Kriterium 5: vom Menschen gelöschte Themendatei ─────────────────────────────────────────────


def test_geloeschte_themendatei_wird_nicht_neu_angelegt_und_verweise_werden_bereinigt(tmp_path, s):
    _lauf(s, [_thema("Zweites Thema", ref="z"), {"op": "verweis_setzen", "thema": A, "auf": "memory_zweites-thema"},
              {"op": "verweis_setzen", "thema": "memory_zweites-thema", "auf": A}])
    a = _datei(tmp_path, A)
    text = a.read_text(encoding="utf-8").replace("## Unterthemen\n", "## Unterthemen\n- [[memory_zweites-thema]]\n")
    a.write_text(text.replace("## Notizen\n", "## Notizen\nSiehe [[memory_zweites-thema]] im Text.\n"),
                 encoding="utf-8")
    _datei(tmp_path, "memory_zweites-thema").unlink()  # der Mensch löscht die Datei
    erg = _lauf(s, [_thema("Zweites Thema")])
    assert erg[0].status == "vom_menschen_entfernt"
    assert not _datei(tmp_path, "memory_zweites-thema").exists()
    text = a.read_text(encoding="utf-8")
    assert "- [[memory_zweites-thema]]" not in text  # Zeilen in Verwandt und Unterthemen bereinigt
    assert "Siehe [[memory_zweites-thema]] im Text." in text  # nichts sonst
    assert "Läuft um drei." in text


# ── Kriterium 6: Umbenennen und Verschieben durch den Menschen ──────────────────────────────────


def test_umbenannte_und_verschobene_datei_wird_am_kopf_wiedererkannt(tmp_path, s):
    alt = _datei(tmp_path, A)
    neu = tmp_path / "brain" / "memory" / "themen" / "memory_cron-neu.md"
    alt.rename(neu)
    anzahl = len(list((tmp_path / "brain").rglob("*.md")))
    erg = _lauf(s, [_thema("Cronjob einrichten")])  # keine Doppelanlage
    assert erg[0].status == "schon_wirksam"
    assert len(list((tmp_path / "brain").rglob("*.md"))) == anzahl
    stand = _stand(tmp_path)["dateien"]
    assert f"{THEMEN}/memory_cron-neu.md" in stand and f"{THEMEN}/{A}.md" not in stand
    verschoben = tmp_path / "brain" / "memory" / "bereich" / "memory_cron-neu.md"
    verschoben.parent.mkdir()
    neu.rename(verschoben)
    _lauf(s, [_thema("Cronjob einrichten")])
    stand = _stand(tmp_path)["dateien"]
    assert "brain/memory/bereich/memory_cron-neu.md" in stand and f"{THEMEN}/memory_cron-neu.md" not in stand
    assert len(list((tmp_path / "brain").rglob("*.md"))) == anzahl
    assert "vom_menschen_entfernt" not in _stand(tmp_path) or not _stand(tmp_path)["vom_menschen_entfernt"]


def test_verweise_anderer_dateien_bleiben_bei_umbenennung_unberuehrt(tmp_path, s):
    _lauf(s, [_thema("Zweites Thema"), {"op": "verweis_setzen", "thema": "memory_zweites-thema", "auf": A}])
    zweites = _datei(tmp_path, "memory_zweites-thema")
    vorher = zweites.read_bytes()
    _datei(tmp_path, A).rename(tmp_path / "brain" / "memory" / "themen" / "memory_cron-neu.md")
    _lauf(s, [_thema("Zweites Thema")])
    assert zweites.read_bytes() == vorher  # Obsidian passt Verweise an, nicht der Schreiber


# ── Kriterium 7: Punkt-Pfade, .obsidian unberührt ───────────────────────────────────────────────


@pytest.mark.parametrize("rel", ["brain/memory/.versteckt.md", "brain/memory/.obsidian/x", "brain/.obsidian/app.json",
                                 "brain/memory/themen/.x/y.md", "brain/.gk/eigen", "brain/memory/.gk/x",
                                 "/etc/passwd", "memory/../brain/.obsidian/x", "memory/.versteckt"])
def test_pfade_mit_punkt_teil_oder_absolut_werden_abgelehnt(tmp_path, rel):
    s, _ = _s(tmp_path)
    for schreib in ("schreibe", "haenge_an"):
        with s.lauf() as lauf, pytest.raises(SchreiberFehler):
            getattr(lauf, schreib)(rel, "x\n")
    with s.lauf() as lauf, pytest.raises(SchreiberFehler):
        lauf.entferne(rel)


def test_symlink_nach_obsidian_wird_abgelehnt(tmp_path):
    s, _ = _s(tmp_path)
    (tmp_path / "brain" / ".obsidian").mkdir(parents=True)
    (tmp_path / "brain" / ".obsidian" / "app.json").write_text("{}", encoding="utf-8")
    (tmp_path / "brain" / "memory").mkdir(parents=True)
    os.symlink(tmp_path / "brain" / ".obsidian", tmp_path / "brain" / "memory" / "link")
    with s.lauf() as lauf, pytest.raises(SchreiberFehler):
        lauf.schreibe("brain/memory/link/app.json", "böse")
    assert (tmp_path / "brain" / ".obsidian" / "app.json").read_text(encoding="utf-8") == "{}"


def _pruefsumme(ordner):
    h = hashlib.sha256()
    for pfad in sorted(ordner.rglob("*")):
        h.update(pfad.relative_to(ordner).as_posix().encode())
        if pfad.is_file():
            h.update(pfad.read_bytes())
    return h.hexdigest()


def test_obsidian_ordner_bleibt_ueber_alle_schreiber_laeufe_unberuehrt(tmp_path):
    obsidian = tmp_path / "brain" / ".obsidian"
    (obsidian / "plugins").mkdir(parents=True)
    (obsidian / "app.json").write_text('{"x": 1}', encoding="utf-8")
    (obsidian / "workspace.json").write_text("{}", encoding="utf-8")
    (obsidian / "plugins" / "a.json").write_text("[]", encoding="utf-8")
    vorher = _pruefsumme(obsidian)
    s, uhr = _s(tmp_path)
    ops = [_thema(), _thema("Zweites", oberthema="memory_cronjob-einrichten"), _fakt(A, "Fakt."),
           {"op": "kurz_setzen", "thema": A, "kurz": "Neu."},
           {"op": "verweis_setzen", "thema": A, "auf": "memory_zweites"},
           {"op": "widerspruch_melden", "thema": A, "text": "Hmm.", "quelle": "a"},
           {"op": "profil_ergaenzen", "text": "Stefan mag Tee.", "quelle": "a"}]
    kennung = None
    with s.lauf() as lauf:
        lauf.fuehre_aus(ops, {"a"})
        kennung = lauf.id
    s.zuruecknehmen(kennung)
    assert _pruefsumme(obsidian) == vorher
