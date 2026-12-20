"""TASK-125: strukturelle Operationen (veraltet, verschieben, teilen, zusammenführen, archivieren), Betriebsart
``probe``/``auto``, Auslöser der Regeln aus Konzept §9.9, Erlaubnis je Auftragsart, Rücknehmbarkeit."""

from __future__ import annotations

import hashlib
import json

import pytest

from jarvis.core.gedaechtnis_schreiber import Schreiber, SchreiberFehler, maskiere
from jarvis.core.themen import Themenverzeichnis
from jarvis.gk.arbeiter import ABSCHNITT_OPERATIONEN
from jarvis.gk.pflegehinweise import Auswahl, berechne_hinweise
from jarvis.gk.statistik import Gruppe
from jarvis.gk.themenpflege import ERLAUBTE_OPERATIONEN
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

THEMEN = "brain/memory/themen"
ARCHIV = "brain/memory/_archiv"
A, B = "memory_cronjob-einrichten", "memory_backup"
TEXTE = ["Läuft um drei.", "Sichert nach Hetzner.", "Logs liegen in var-log."]


def anker(text: str) -> str:
    return "f-" + hashlib.sha1(maskiere(text).encode("utf-8")).hexdigest()[:6]


def _thema(titel, **felder):
    op = {"op": "thema_anlegen", "titel": titel, "tags": [], "kurz": f"Kurz zu {titel}."}
    op.update(felder)
    return op


def _fakt(thema, text):
    return {"op": "fakt_hinzufuegen", "thema": thema, "text": text, "quelle": "a"}


def _lauf(s, ops, erlaubt=None):
    with s.lauf() as lauf:
        return lauf.fuehre_aus(ops, {"a"}, erlaubt=erlaubt)


def _datei(wurzel, stamm, ordner=THEMEN):
    return wurzel / ordner / f"{stamm}.md"


def _text(wurzel, stamm, ordner=THEMEN):
    return _datei(wurzel, stamm, ordner).read_text(encoding="utf-8")


def _baum(wurzel):
    return {p.relative_to(wurzel).as_posix(): p.read_bytes() for p in sorted(wurzel.rglob("*"))
            if p.is_file() and not p.relative_to(wurzel).as_posix().startswith(("brain/.gk/", "gk/"))
            and p.name != "index.sqlite"}


def _journal(wurzel):
    zeilen = []
    for datei in sorted((wurzel / "brain" / ".gk" / "journal").glob("*.jsonl")):
        zeilen += [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines()]
    return zeilen


def _abschnitt(text, name):
    return text.partition(f"\n## {name}\n")[2].split("\n## ", 1)[0]


def _aufbau(tmp_path, betriebsart="auto"):
    s = Schreiber(tmp_path, SimulierteUhr(START), Schwaerzer(), modell="fake", betriebsart=betriebsart)
    _lauf(s, [_thema("Cronjob einrichten"), _thema("Backup"), *(_fakt(A, t) for t in TEXTE),
              _fakt(B, "Täglich um vier.")])
    return s


@pytest.fixture
def s(tmp_path):
    return _aufbau(tmp_path)


def veraltet(thema=A, fakt=TEXTE[0], **rest):
    return {"op": "fakt_veraltet", "thema": thema, "fakt": anker(fakt), "grund": "nicht mehr aktuell", **rest}


# ── Kriterium 1: Feldlisten und abgelehnte Fälle ────────────────────────────────────────────────


@pytest.mark.parametrize("op", [
    {"op": "fakt_veraltet", "thema": A, "fakt": "f-000000", "grund": "x"},                      # unbekannter Anker
    {"op": "fakt_veraltet", "thema": "memory_gibtsnicht", "fakt": "f-000000", "grund": "x"},    # unbekanntes Thema
    {"op": "fakt_veraltet", "thema": A, "fakt": TEXTE[0], "grund": "x"},                        # Text statt Anker
    {"op": "fakt_veraltet", "thema": A, "fakt": anker(TEXTE[0]), "grund": "x", "pfad": "../x"},  # unbekanntes Feld
    {"op": "fakt_veraltet", "thema": A, "fakt": anker(TEXTE[0]), "grund": "zwei\nZeilen"},      # eine Zeile
    {"op": "fakt_veraltet", "thema": A, "fakt": anker(TEXTE[0]), "grund": "siehe [[x]]"},       # keine Verweise
    {"op": "fakt_verschieben", "von": A, "nach": A, "fakt": anker(TEXTE[0])},                   # Ziel = Quelle
    {"op": "fakt_verschieben", "von": A, "nach": B, "fakt": "f-000000"},
    {"op": "fakt_verschieben", "von": A, "nach": "memory_gibtsnicht", "fakt": anker(TEXTE[0])},
    {"op": "themen_zusammenfuehren", "von": A, "nach": A},
    {"op": "themen_zusammenfuehren", "von": A, "nach": "memory_gibtsnicht"},
    {"op": "thema_archivieren", "thema": "memory_gibtsnicht", "grund": "x"},
    {"op": "thema_archivieren", "thema": A, "grund": "x", "extra": 1},
    {"op": "thema_teilen", "thema": A, "unterthemen": []},
    {"op": "thema_teilen", "thema": A, "unterthemen": [{"titel": "Zu", "kurz": "k", "fakten": [], "x": 1}]},
    {"op": "thema_teilen", "thema": A, "unterthemen": [{"titel": "sk-abcdefghijklmnop12345", "kurz": "k",
                                                          "fakten": []}]},                      # Titelprüfung
    {"op": "thema_teilen", "thema": A, "unterthemen": [{"titel": "Neu", "kurz": "k", "fakten": ["f-000000"]}]},
])
def test_abgelehnte_faelle_aendern_nichts(tmp_path, s, op):
    vorher = _baum(tmp_path)
    erg = _lauf(s, [op])
    assert erg[0].status == "abgelehnt"
    assert _baum(tmp_path) == vorher


# ── Kriterium 2: fakt_veraltet ──────────────────────────────────────────────────────────────────


def test_fakt_veraltet_wandert_durchgestrichen_mit_enddatum_nach_veraltet(tmp_path, s):
    erg = _lauf(s, [veraltet()])
    assert erg[0].status == "ok"
    text = _text(tmp_path, A)
    assert anker(TEXTE[0]) not in _abschnitt(text, "Fakten")
    zeile = next(z for z in _abschnitt(text, "Veraltet").splitlines() if anker(TEXTE[0]) in z)
    assert "~~" in zeile and "2026-12-17" in zeile and zeile.endswith(f"^{anker(TEXTE[0])}")
    assert TEXTE[1] in _abschnitt(text, "Fakten")  # die anderen bleiben


def test_fakt_veraltet_mit_ersatz_legt_den_neuen_fakt_an(tmp_path, s):
    """``ersetzt_durch_text`` entfällt vorerst (PO 2026-12-20): der Schreiber lehnt das Feld ab, ohne Änderung."""
    vorher = _text(tmp_path, A)
    erg = _lauf(s, [veraltet(ersetzt_durch_text="Läuft um vier.")])
    assert erg[0].status == "abgelehnt"
    assert _text(tmp_path, A) == vorher
    assert "Läuft um vier." not in _text(tmp_path, A)


def test_zeilen_ohne_anker_werden_nie_veraltet_markiert(tmp_path, s):
    datei = _datei(tmp_path, A)
    text = _text(tmp_path, A).replace("## Fakten\n", "## Fakten\n- Handzeile ohne Anker.\n")
    datei.write_text(text, encoding="utf-8")
    _lauf(s, [veraltet()])  # nimmt die Handänderung als Grundlage
    erg = _lauf(s, [{"op": "fakt_veraltet", "thema": A, "fakt": "Handzeile ohne Anker.", "grund": "x"},
                    veraltet(fakt=TEXTE[1])])
    assert erg[0].status == "abgelehnt" and erg[1].status == "ok"
    assert "- Handzeile ohne Anker." in _abschnitt(_text(tmp_path, A), "Fakten")


def test_fakt_veraltet_ist_idempotent(tmp_path, s):
    _lauf(s, [veraltet()])
    danach = _baum(tmp_path)
    erg = _lauf(s, [veraltet()])
    assert erg[0].status == "schon_wirksam" and _baum(tmp_path) == danach
    assert any(z["status"] == "schon_wirksam" and z["op"] == "fakt_veraltet" for z in _journal(tmp_path))


# ── Kriterium 3: fakt_verschieben ───────────────────────────────────────────────────────────────


def _verschiebe(fakt=TEXTE[0]):
    return {"op": "fakt_verschieben", "von": A, "nach": B, "fakt": anker(fakt)}


def test_fakt_verschieben_steht_danach_nur_im_zielthema(tmp_path, s):
    assert _lauf(s, [_verschiebe()])[0].status == "ok"
    assert anker(TEXTE[0]) not in _text(tmp_path, A)
    ziel = _abschnitt(_text(tmp_path, B), "Fakten")
    assert f"- {TEXTE[0]} ^{anker(TEXTE[0])}" in ziel
    assert _lauf(s, [_verschiebe()])[0].status == "schon_wirksam"


def test_fakt_verschieben_mit_gesperrtem_ziel_aendert_beide_dateien_nicht(tmp_path, s):
    ziel = _datei(tmp_path, B)
    ziel.write_text(_text(tmp_path, B).replace("gesperrt: false", "gesperrt: true"), encoding="utf-8")
    vorher = _baum(tmp_path)
    erg = _lauf(s, [_verschiebe()])
    assert erg[0].status == "vorschlag"
    nachher = _baum(tmp_path)
    assert {k: v for k, v in nachher.items() if "_eingang" not in k} == {k: v for k, v in vorher.items()
                                                                          if "_eingang" not in k}


def test_fakt_verschieben_ist_alles_oder_nichts_auch_bei_fehler_in_der_zweiten_datei(tmp_path, s, monkeypatch):
    from jarvis.core import gedaechtnis_schreiber as modul
    echt = modul.Lauf._schreibe_thema
    aufrufe = []

    def zweiter_scheitert(self, rel, text, op):
        aufrufe.append(rel)
        if len(aufrufe) == 2:
            raise SchreiberFehler("Platte voll")
        return echt(self, rel, text, op)

    vorher = _baum(tmp_path)
    monkeypatch.setattr(modul.Lauf, "_schreibe_thema", zweiter_scheitert)
    erg = _lauf(s, [_verschiebe()])
    assert erg[0].status == "abgelehnt" and len(aufrufe) == 2
    assert _baum(tmp_path) == vorher  # die erste Datei ist zurückgenommen


# ── Kriterium 4: thema_teilen ───────────────────────────────────────────────────────────────────


def _teilen(**felder):
    op = {"op": "thema_teilen", "thema": A, "unterthemen": [
        {"titel": "Zeitplan", "kurz": "Wann es läuft.", "fakten": [anker(TEXTE[0])]},
        {"titel": "Ablage", "kurz": "Wohin gesichert wird.", "fakten": [anker(TEXTE[1])]}]}
    op.update(felder)
    return op


def test_thema_teilen_legt_unterthemen_an_und_verliert_keinen_fakt(tmp_path, s):
    vor = len([z for z in _abschnitt(_text(tmp_path, A), "Fakten").splitlines() if z.startswith("- ")])
    assert _lauf(s, [_teilen()])[0].status == "ok"
    kinder = [f"{A}_zeitplan", f"{A}_ablage"]
    assert all(_datei(tmp_path, k).is_file() for k in kinder)
    nach = sum(len([z for z in _abschnitt(_text(tmp_path, t), "Fakten").splitlines() if z.startswith("- ")])
               for t in (A, *kinder))
    assert nach == vor
    assert TEXTE[0] in _text(tmp_path, kinder[0]) and TEXTE[0] not in _abschnitt(_text(tmp_path, A), "Fakten")
    assert TEXTE[2] in _abschnitt(_text(tmp_path, A), "Fakten")  # nicht genannte Fakten bleiben
    unter = _abschnitt(_text(tmp_path, A), "Unterthemen")
    assert all(f"[[{k}]]" in unter for k in kinder)
    assert f'oberthema: "[[{A}]]"' in _text(tmp_path, kinder[0])
    assert _lauf(s, [_teilen()])[0].status == "schon_wirksam"


def test_thema_teilen_haelt_die_namensregeln_ein(tmp_path, s):
    _lauf(s, [_thema("Tief", oberthema=A, ref="t1"), _thema("Tiefer", oberthema="t1")])
    tief = f"{A}_tief_tiefer"  # drei Unterstriche: tiefer geht es nicht
    assert _datei(tmp_path, tief).is_file()
    vorher = _baum(tmp_path)
    erg = _lauf(s, [{"op": "thema_teilen", "thema": tief, "unterthemen": [{"titel": "Zu tief", "kurz": "k",
                                                                            "fakten": []}]}])
    assert erg[0].status == "abgelehnt" and _baum(tmp_path) == vorher


def test_thema_teilen_legt_kein_vom_menschen_geloeschtes_unterthema_wieder_an(tmp_path, s):
    """Korrekturrunde (F-01 Kritiker, SEC-F-59): Mensch gewinnt auch beim Teilen."""
    assert _lauf(s, [_teilen()])[0].status == "ok"
    kind = f"{A}_zeitplan"
    _datei(tmp_path, kind).unlink()  # der Mensch löscht das Unterthema
    erg = _lauf(s, [_teilen()])
    assert erg[0].status == "vom_menschen_entfernt"
    assert not _datei(tmp_path, kind).exists()


def test_thema_teilen_lehnt_den_namen_eines_archivierten_themas_ab(tmp_path, s):
    """Korrekturrunde (F-01 Kritiker, SEC-F-64): der Dateiname bleibt im Vault eindeutig."""
    _lauf(s, [_thema("Zeitplan", oberthema=A)])
    kind = f"{A}_zeitplan"
    assert _lauf(s, [{"op": "thema_archivieren", "thema": kind, "grund": "alt"}])[0].status == "ok"
    vorher = _baum(tmp_path)
    erg = _lauf(s, [_teilen()])
    assert erg[0].status == "abgelehnt" and _baum(tmp_path) == vorher


# ── Kriterium 5: themen_zusammenfuehren ─────────────────────────────────────────────────────────


def _zusammen(von=A, nach=B):
    return {"op": "themen_zusammenfuehren", "von": von, "nach": nach}


def test_zusammenfuehren_verschiebt_fakten_und_archiviert_das_quellthema(tmp_path, s):
    _lauf(s, [_fakt(B, TEXTE[0])])  # derselbe Fakt steht schon im Ziel: nur einmal
    assert _lauf(s, [_zusammen()])[0].status == "ok"
    ziel = _abschnitt(_text(tmp_path, B), "Fakten")
    assert ziel.count(f"^{anker(TEXTE[0])}") == 1 and TEXTE[1] in ziel and TEXTE[2] in ziel
    assert not _datei(tmp_path, A).exists()
    archiv = _text(tmp_path, A, ARCHIV)
    assert "status: archiviert" in archiv and f'ersetzt_durch: "[[{B}]]"' in archiv
    namen = [p.name for p in (tmp_path / "brain").rglob(f"{A}.md") if ".gk" not in p.parts]
    assert namen == [f"{A}.md"]  # Dateiname im Vault bleibt eindeutig, Verweise lösen weiter auf
    assert [t.stamm for t in Themenverzeichnis(tmp_path).alle()] == [B]  # nicht mehr in der Themenliste
    assert _lauf(s, [_zusammen()])[0].status == "schon_wirksam"


@pytest.mark.parametrize("merkmal", ["fest: true", "gesperrt: true"])
@pytest.mark.parametrize("seite", ["von", "nach"])
def test_fest_oder_gesperrte_themen_werden_nie_zusammengefuehrt(tmp_path, s, merkmal, seite):
    stamm = A if seite == "von" else B
    datei = _datei(tmp_path, stamm)
    text = _text(tmp_path, stamm)
    datei.write_text(text.replace("gesperrt: false", merkmal) if merkmal.startswith("gesperrt")
                     else text.replace("status: aktiv", f"status: aktiv\n{merkmal}"), encoding="utf-8")
    _lauf(s, [_fakt(stamm, "Anstoß.")])  # Handänderung übernehmen, falls nötig
    vorher = {k: v for k, v in _baum(tmp_path).items() if "_eingang" not in k}
    erg = _lauf(s, [_zusammen()])
    assert erg[0].status in ("abgelehnt", "vorschlag")
    assert {k: v for k, v in _baum(tmp_path).items() if "_eingang" not in k} == vorher


# ── Kriterium 6: thema_archivieren ──────────────────────────────────────────────────────────────


def test_archivieren_setzt_status_und_verschiebt_nach_archiv(tmp_path, s):
    assert _lauf(s, [{"op": "thema_archivieren", "thema": A, "grund": "nicht mehr gebraucht"}])[0].status == "ok"
    assert not _datei(tmp_path, A).exists()
    archiv = _text(tmp_path, A, ARCHIV)
    assert "status: archiviert" in archiv and "nicht mehr gebraucht" in archiv and TEXTE[0] in archiv  # durchsuchbar
    assert A not in [t.stamm for t in Themenverzeichnis(tmp_path).alle()]
    erg = _lauf(s, [{"op": "thema_archivieren", "thema": A, "grund": "nicht mehr gebraucht"}])
    assert erg[0].status == "schon_wirksam"
    assert _lauf(s, [_thema("Cronjob einrichten")])[0].status == "abgelehnt"  # Name bleibt eindeutig


def test_fest_themen_werden_nie_archiviert(tmp_path, s):
    datei = _datei(tmp_path, A)
    datei.write_text(_text(tmp_path, A).replace("status: aktiv", "status: aktiv\nfest: true"), encoding="utf-8")
    _lauf(s, [_fakt(A, "Anstoß.")])
    erg = _lauf(s, [{"op": "thema_archivieren", "thema": A, "grund": "x"}])
    assert erg[0].status in ("abgelehnt", "vorschlag") and datei.exists()


def test_themenliste_erscheint_ohne_archivierte_themen(tmp_path, s):
    from jarvis.core.themen import schreibe_hub
    _lauf(s, [{"op": "thema_archivieren", "thema": A, "grund": "x"}])
    with s.lauf() as lauf:
        schreibe_hub(lauf, Themenverzeichnis(tmp_path).alle(), "2026-12-17")
    hub = (tmp_path / "brain" / "memory" / "MEMORY.md").read_text(encoding="utf-8")
    assert A not in hub and B in hub


# ── Kriterium 7: Betriebsart ────────────────────────────────────────────────────────────────────

_STRUKTUR = [veraltet(), _verschiebe(), _teilen(), _zusammen(), {"op": "thema_archivieren", "thema": A, "grund": "x"}]


def test_probe_legt_die_fuenf_operationen_nur_als_vorschlag_ab(tmp_path):
    s = _aufbau(tmp_path, "probe")
    vorher = {k: v for k, v in _baum(tmp_path).items() if "_eingang" not in k}
    erg = _lauf(s, _STRUKTUR)
    assert [e.status for e in erg] == ["vorschlag"] * 5
    assert {k: v for k, v in _baum(tmp_path).items() if "_eingang" not in k} == vorher  # Themendateien byte-gleich
    vorschlaege = (tmp_path / "brain" / "memory" / "_eingang" / "vorschlaege.md").read_text(encoding="utf-8")
    for name in ("fakt_veraltet", "fakt_verschieben", "thema_teilen", "themen_zusammenfuehren", "thema_archivieren"):
        assert f"{name}:" in vorschlaege


def test_probe_dieselbe_operation_wird_nicht_doppelt_vorgeschlagen(tmp_path):
    s = _aufbau(tmp_path, "probe")
    _lauf(s, [veraltet()])
    _lauf(s, [veraltet()])
    vorschlaege = (tmp_path / "brain" / "memory" / "_eingang" / "vorschlaege.md").read_text(encoding="utf-8")
    assert vorschlaege.count("fakt_veraltet:") == 1


def test_probe_laesst_hinzufuegende_und_kleine_operationen_direkt_wirken(tmp_path):
    s = _aufbau(tmp_path, "probe")
    erg = _lauf(s, [_thema("Neu"), _fakt(A, "Noch ein Fakt."), {"op": "kurz_setzen", "thema": A, "kurz": "Neu."},
                    {"op": "verweis_setzen", "thema": A, "auf": B},
                    {"op": "bereich_vorschlagen", "bereich": "garten", "begruendung": "x", "beispiele": []}])
    assert [e.status for e in erg] == ["ok", "ok", "ok", "ok", "vorschlag"]


def test_auto_fuehrt_direkt_aus(tmp_path, s):
    assert [e.status for e in _lauf(s, [veraltet(), _verschiebe(TEXTE[1])])] == ["ok", "ok"]


# ── Kriterium 8: Auslöser (Konzept §9.9) ────────────────────────────────────────────────────────


def _auswahl(stamm="t", titel="Thema", tags=("technik/a",), zeichen=100, fakten=5, aliases=(), fest=False, tage=0,
             bereich=None):
    return Auswahl(stamm=stamm, titel=titel, tags=tuple(tags), aliases=tuple(aliases), zeichen=zeichen, fakten=fakten,
                   fest=fest, tage_ohne_quelle=tage)


def _regeln(themen, gruppen=()):
    return [h["regel"] for h in berechne_hinweise(themen, list(gruppen))]


@pytest.mark.parametrize("zeichen,fakten,teilgruppe,erwartet", [
    (6000, 40, 8, False), (6001, 40, 8, True), (6000, 41, 8, True), (6001, 41, 7, False), (6001, 41, 8, True)])
def test_teilen_genau_an_den_grenzen(zeichen, fakten, teilgruppe, erwartet):
    thema = _auswahl(tags=("technik/a", "technik/b", "technik/c"), zeichen=zeichen, fakten=fakten)
    gruppe = Gruppe(tags=("technik/a", "technik/b"), abschnitte=teilgruppe, tage=3)
    assert ("teilen" in _regeln([thema], [gruppe])) is erwartet


def test_zusammenfuehren_tag_aehnlichkeit_genau_an_der_grenze():
    a = _auswahl("a", "Alpha", ("t/a", "t/b", "t/c", "t/d"), fakten=5)
    b = _auswahl("b", "Beta", ("t/a", "t/b", "t/c", "t/e"), fakten=9)  # 3 von 5 = 0,6
    treffer = [h for h in berechne_hinweise([a, b], []) if h["regel"] == "zusammenfuehren"]
    assert len(treffer) == 1 and treffer[0]["aehnlichkeit"] == 0.6  # 3/5 = 0,6: genau auf der Grenze zählt


def test_zusammenfuehren_unter_der_grenze_und_fakten_grenze():
    a = _auswahl("a", "Alpha", ("t/a", "t/b", "t/c", "t/d"), fakten=5)
    assert "zusammenfuehren" not in _regeln([a, _auswahl("b", "Beta", ("t/a", "t/b", "t/e", "t/f", "t/g"))])  # 2/7
    nah = ("t/a", "t/b", "t/c", "t/d")
    assert "zusammenfuehren" in _regeln([a, _auswahl("b", "Beta", nah, fakten=9)])
    assert "zusammenfuehren" not in _regeln([a, _auswahl("b", "Beta", nah, fakten=10)])
    assert "zusammenfuehren" not in _regeln([_auswahl("a", "Alpha", nah, fakten=10), _auswahl("b", "Beta", nah)])


def test_zusammenfuehren_bei_ueberschneidenden_titeln_oder_aliasen():
    a = _auswahl("a", "Cronjob", ("t/x",))
    assert "zusammenfuehren" in _regeln([a, _auswahl("b", "cronjob", ("t/y",))])
    assert "zusammenfuehren" in _regeln([a, _auswahl("b", "Zeitplan", ("t/y",), aliases=("Cronjob",))])
    assert "zusammenfuehren" not in _regeln([a, _auswahl("b", "Zeitplan", ("t/y",))])


@pytest.mark.parametrize("tage,erwartet", [(179, False), (180, True)])
def test_archivieren_nach_180_tagen(tage, erwartet):
    assert ("archivieren" in _regeln([_auswahl(tage=tage)])) is erwartet
    assert "archivieren" not in _regeln([_auswahl(tage=tage, fest=True)])


@pytest.mark.parametrize("anzahl,erwartet", [(12, False), (13, True)])
def test_zwischenebene_bei_mehr_als_zwoelf_themen_je_bereich(anzahl, erwartet):
    themen = [_auswahl(f"t{i}", f"Thema {i}", ("technik/x",)) for i in range(anzahl)]
    hinweise = [h for h in berechne_hinweise(themen, []) if h["regel"] == "zwischenebene"]
    assert bool(hinweise) is erwartet
    if erwartet:
        assert hinweise[0]["bereich"] == "technik" and hinweise[0]["themen"] == anzahl


def test_hinweise_enthalten_nur_titel_und_zahlen_keine_faktentexte():
    thema = _auswahl(titel="Cronjob", tags=("t/a", "t/b"), zeichen=7000, fakten=50, tage=200)
    for h in berechne_hinweise([thema], [Gruppe(tags=("t/a",), abschnitte=9, tage=4)]):
        for wert in h.values():
            assert isinstance(wert, (int, float, str, list, bool))
        assert set(h) <= {"regel", "thema", "themen", "titel", "zeichen", "fakten", "teilgruppe", "tage", "bereich",
                          "stamm", "staemme", "aehnlichkeit"}


def test_hinweise_aus_dem_verzeichnis_gehen_in_den_auftrag_themenpflege(tmp_path):
    from tests.test_themenpflege import aufbau, beispiel
    beispiel(tmp_path)
    a, _, ordner = aufbau(tmp_path)
    a.themenpflege.nach_abschnitt()
    auftrag = json.loads(next(ordner.offen.glob("*.json")).read_text(encoding="utf-8"))
    assert "hinweise" in auftrag and isinstance(auftrag["hinweise"], list)
    assert "Kurz zu" not in json.dumps(auftrag["hinweise"])


# ── Kriterium 9: Erlaubnis je Auftragsart ───────────────────────────────────────────────────────


def test_abschnitt_plan_mit_thema_teilen_wird_einzeln_abgelehnt_und_im_journal_vermerkt(tmp_path, s):
    vorher = _baum(tmp_path)
    erg = _lauf(s, [_teilen(), _fakt(A, "Noch einer.")], erlaubt=ABSCHNITT_OPERATIONEN)
    assert [e.status for e in erg] == ["abgelehnt", "ok"]
    assert any(z["op"] == "thema_teilen" and z["status"] == "abgelehnt" for z in _journal(tmp_path))
    assert not _datei(tmp_path, f"{A}_zeitplan").exists()
    assert vorher != _baum(tmp_path)


def test_themenpflege_darf_die_fuenf_operationen(tmp_path, s):
    assert {"fakt_veraltet", "fakt_verschieben", "thema_teilen", "themen_zusammenfuehren",
            "thema_archivieren"} <= set(ERLAUBTE_OPERATIONEN)
    assert _lauf(s, [veraltet()], erlaubt=ERLAUBTE_OPERATIONEN)[0].status == "ok"


# ── Kriterium 10: Rücknehmbarkeit und Idempotenz ────────────────────────────────────────────────


@pytest.mark.parametrize("op", [_teilen(), _zusammen(), {"op": "thema_archivieren", "thema": A, "grund": "x"},
                                veraltet(), _verschiebe()])
def test_ruecknahme_stellt_den_baum_byte_gleich_her(tmp_path, s, op):
    vorher = _baum(tmp_path)
    with s.lauf() as lauf:
        assert lauf.fuehre_aus([op], {"a"})[0].status == "ok"
        kennung = lauf.id
    assert _baum(tmp_path) != vorher
    ergebnis = s.zuruecknehmen(kennung)
    assert ergebnis.status == "ok" and not ergebnis.konflikte
    assert _baum(tmp_path) == vorher  # auch bei nach _archiv/ verschobenen Dateien


# ── Kriterium 11: Mensch gewinnt ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("op", [veraltet(), _verschiebe(), _teilen(), _zusammen(),
                                {"op": "thema_archivieren", "thema": A, "grund": "x"}])
def test_handgeaendertes_ziel_wird_neue_grundlage_und_die_operation_laeuft_nicht(tmp_path, s, op):
    datei = _datei(tmp_path, A)
    datei.write_text(_text(tmp_path, A).replace("## Notizen\n", "## Notizen\nHandtext.\n"), encoding="utf-8")
    hand = datei.read_bytes()
    assert _lauf(s, [op])[0].status == "mensch_geaendert"
    assert datei.read_bytes() == hand
    assert not _datei(tmp_path, A, ARCHIV).exists() and not _datei(tmp_path, f"{A}_zeitplan").exists()
    assert _lauf(s, [op])[0].status == "ok"  # im nächsten Lauf wirkt sie auf der geänderten Datei
    archiv = _datei(tmp_path, A, ARCHIV)
    text = archiv.read_text(encoding="utf-8") if archiv.exists() else _text(tmp_path, A)
    assert "Handtext." in text


@pytest.mark.parametrize("op", [veraltet(), _teilen(), {"op": "thema_archivieren", "thema": A, "grund": "x"}])
def test_gesperrtes_quellthema_bleibt_unveraendert(tmp_path, s, op):
    datei = _datei(tmp_path, A)
    datei.write_text(_text(tmp_path, A).replace("gesperrt: false", "gesperrt: true"), encoding="utf-8")
    vorher = {k: v for k, v in _baum(tmp_path).items() if "_eingang" not in k}
    assert _lauf(s, [op])[0].status == "vorschlag"
    assert {k: v for k, v in _baum(tmp_path).items() if "_eingang" not in k} == vorher


def test_keine_grenze_fuer_unterthemen_je_lauf(tmp_path, s):
    unter = [{"titel": f"Teil {i}", "kurz": "k", "fakten": []} for i in range(40)]
    assert _lauf(s, [{"op": "thema_teilen", "thema": A, "unterthemen": unter}])[0].status == "ok"
    assert len(list((tmp_path / THEMEN).glob(f"{A}_teil-*.md"))) == 40



def test_arbeiter_reicht_die_betriebsart_an_den_schreiber_weiter(tmp_path):
    from jarvis.gk.arbeiter import Arbeiter, fake_planer
    assert Arbeiter(tmp_path, SimulierteUhr(START), fake_planer, betriebsart="probe")._schreiber.betriebsart == "probe"
    assert Arbeiter(tmp_path, SimulierteUhr(START), fake_planer)._schreiber.betriebsart == "auto"


@pytest.mark.parametrize("op", [_verschiebe(), _zusammen()])
def test_handgeaendertes_ziel_bei_verschieben_und_zusammenfuehren_wird_neue_grundlage(tmp_path, s, op):
    """TASK-161 (F-09): Ist das **Ziel** (B) von Hand geändert, läuft die Operation nicht; beide Dateien bleiben."""
    ziel = _datei(tmp_path, B)
    ziel.write_text(_text(tmp_path, B).replace("## Notizen\n", "## Notizen\nHandtext im Ziel.\n"),
                    encoding="utf-8")
    hand, quelle = ziel.read_bytes(), _datei(tmp_path, A).read_bytes()
    assert _lauf(s, [op])[0].status == "mensch_geaendert"
    assert ziel.read_bytes() == hand and _datei(tmp_path, A).read_bytes() == quelle
    assert not _datei(tmp_path, A, ARCHIV).exists()
    assert _lauf(s, [op])[0].status == "ok"  # im nächsten Lauf wirkt sie auf dem geänderten Ziel
    assert "Handtext im Ziel." in _text(tmp_path, B)
