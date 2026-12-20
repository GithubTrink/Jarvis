"""TASK-158 (SEC-F-61): Archivieren, Zusammenführen und Teilen sind im Schreiber an die berechneten Hinweise gebunden,
nicht nur im Prompt. Keine Obergrenze je Lauf (PO 2026-12-20)."""

from __future__ import annotations

from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.themen import Thema, Themenverzeichnis
from jarvis.gk.arbeiter import Arbeiter
from jarvis.gk.pflegehinweise import berechne_hinweise, bindung_aus_hinweisen
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START
from tests.test_operationen_teil2 import (
    ARCHIV,
    TEXTE,
    A,
    B,
    _aufbau,
    _auswahl,
    _baum,
    _datei,
    _journal,
    _lauf,
    anker,
)

ARCHIVIEREN = {"op": "thema_archivieren", "thema": A, "grund": "nicht mehr gebraucht"}
ZUSAMMEN = {"op": "themen_zusammenfuehren", "von": A, "nach": B}
TEILEN = {"op": "thema_teilen", "thema": A,
          "unterthemen": [{"titel": "Zeit", "kurz": "k", "fakten": [anker(TEXTE[0])]}]}


def _binde(s, ops, bindung):
    with s.lauf() as lauf:
        return lauf.fuehre_aus(ops, {"a"}, bindung=bindung)


def test_archivieren_ohne_passenden_hinweis_wird_vom_schreiber_abgelehnt(tmp_path):
    s = _aufbau(tmp_path)
    vorher = _baum(tmp_path)
    erg = _binde(s, [ARCHIVIEREN], {"archivieren": frozenset({B})})  # Hinweis trägt nur ein anderes Thema
    assert erg[0].status == "abgelehnt" and "Hinweis" in erg[0].grund
    assert _baum(tmp_path) == vorher and not _datei(tmp_path, A, ARCHIV).exists()
    assert any(z["op"] == "thema_archivieren" and z["status"] == "abgelehnt" for z in _journal(tmp_path))


def test_ohne_jeden_hinweis_wird_keine_strukturelle_operation_mit_bindung_ausgefuehrt(tmp_path):
    s = _aufbau(tmp_path)
    vorher = _baum(tmp_path)
    erg = _binde(s, [ARCHIVIEREN, ZUSAMMEN, TEILEN], {})
    assert [e.status for e in erg] == ["abgelehnt"] * 3
    assert _baum(tmp_path) == vorher


def test_archivieren_mit_passendem_hinweis_wird_ausgefuehrt(tmp_path):
    s = _aufbau(tmp_path)
    erg = _binde(s, [ARCHIVIEREN], {"archivieren": frozenset({A})})
    assert erg[0].status == "ok" and _datei(tmp_path, A, ARCHIV).exists()


def test_zusammenfuehren_nur_fuer_das_hinweispaar_in_beliebiger_reihenfolge(tmp_path):
    s = _aufbau(tmp_path)
    vorher = _baum(tmp_path)
    assert _binde(s, [ZUSAMMEN], {"zusammenfuehren": frozenset({frozenset({A, "memory_anderes"})})})[0].status \
        == "abgelehnt"
    assert _baum(tmp_path) == vorher
    umgekehrt = {"op": "themen_zusammenfuehren", "von": B, "nach": A}
    assert _binde(s, [umgekehrt], {"zusammenfuehren": frozenset({frozenset({A, B})})})[0].status == "ok"


def test_teilen_nur_fuer_ein_thema_mit_hinweis(tmp_path):
    s = _aufbau(tmp_path)
    vorher = _baum(tmp_path)
    assert _binde(s, [TEILEN], {"teilen": frozenset({B})})[0].status == "abgelehnt"
    assert _baum(tmp_path) == vorher
    assert _binde(s, [TEILEN], {"teilen": frozenset({A})})[0].status == "ok"


def test_keine_obergrenze_je_lauf_mit_hinweis_laufen_alle_archivierungen(tmp_path):
    s = _aufbau(tmp_path)
    titel = [f"Thema {n}" for n in range(8)]
    _lauf(s, [{"op": "thema_anlegen", "titel": t, "tags": [], "kurz": "k"} for t in titel])
    stamm = [f"memory_thema-{n}" for n in range(8)]
    ops = [{"op": "thema_archivieren", "thema": st, "grund": "alt"} for st in stamm]
    erg = _binde(s, ops, {"archivieren": frozenset(stamm)})
    assert [e.status for e in erg] == ["ok"] * 8


def test_ohne_bindung_bleibt_der_volle_satz_des_schreibers_fuer_direkte_aufrufe(tmp_path):
    s = _aufbau(tmp_path)
    assert _lauf(s, [ARCHIVIEREN])[0].status == "ok"


def test_fakt_operationen_sind_nicht_an_hinweise_gebunden(tmp_path):
    s = _aufbau(tmp_path)
    veraltet = {"op": "fakt_veraltet", "thema": A, "fakt": anker(TEXTE[0]), "grund": "überholt"}
    assert _binde(s, [veraltet], {})[0].status == "ok"


# ── Bindung aus den Hinweisen des Auftrags ──────────────────────────────────────────────────────


def test_bindung_aus_hinweisen_bildet_stamm_mengen(tmp_path):
    _aufbau(tmp_path)
    themen = Themenverzeichnis(tmp_path).alle()
    hinweise = [{"regel": "archivieren", "thema": "Cronjob einrichten", "stamm": A, "tage": 200},
                {"regel": "teilen", "thema": "Backup", "stamm": B, "zeichen": 7000, "fakten": 50, "teilgruppe": 9},
                {"regel": "zusammenfuehren", "themen": ["Cronjob einrichten", "Backup"], "staemme": [A, B],
                 "aehnlichkeit": 0.7},
                {"regel": "zwischenebene", "bereich": "x", "themen": 13},
                {"regel": "archivieren", "thema": "Gibt es nicht", "stamm": "memory_gibtsnicht", "tage": 300},
                {"regel": "archivieren", "thema": "Backup", "tage": 1},  # nur ein Titel: bindet nichts
                "kaputt", {"regel": 5}]
    assert bindung_aus_hinweisen(hinweise, themen) == {
        "archivieren": frozenset({A}), "teilen": frozenset({B}),
        "zusammenfuehren": frozenset({frozenset({A, B})})}
    assert bindung_aus_hinweisen([], themen) == {}
    assert bindung_aus_hinweisen("kein-list", themen) == {}  # type: ignore[arg-type]


def test_arbeiter_bindet_die_themenpflege_an_die_hinweise_des_auftrags(tmp_path):
    uhr = SimulierteUhr(START)
    _aufbau(tmp_path)
    plan = {"operationen": [ARCHIVIEREN, {"op": "thema_archivieren", "thema": B, "grund": "alt"}]}
    arbeiter = Arbeiter(tmp_path, uhr, lambda auftrag: plan, name="a1")
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    tag = uhr.jetzt().date().isoformat()
    ordner.lege_ab({"id": f"{tag}-90", "art": "themenpflege", "ts": uhr.jetzt().isoformat(), "tag": tag, "nr": 90,
                    "gruendlich": False, "gruppen": [], "themen": [], "pruefsumme": "x",
                    "hinweise": [{"regel": "archivieren", "thema": "Backup", "stamm": B, "tage": 200}]})
    arbeiter.herzschlag()
    arbeiter.lauf_einmal()
    assert not _datei(tmp_path, B).exists() and _datei(tmp_path, B, ARCHIV).exists()  # Hinweis trägt Backup
    assert _datei(tmp_path, A).exists()                                                 # Cronjob ohne Hinweis


# ── Korrekturrunde 1 (SEC-F-67, F-05, F-11): Bindung über Dateinamen (Stämme), nicht über Titel ─────────────────


def _thema_stamm(stamm, titel):
    return Thema(stamm, titel, "k", "aktiv", None, ("t/a",), (), False, "2026-12-01")


def test_hinweise_tragen_den_stamm_der_themen():
    a, b = _auswahl("memory_a", "(entfernt)"), _auswahl("memory_b", "(entfernt)")
    hinweise = berechne_hinweise([a, b], [])
    zusammen = next(h for h in hinweise if h["regel"] == "zusammenfuehren")
    assert zusammen["staemme"] == ["memory_a", "memory_b"]
    archiv = berechne_hinweise([_auswahl("memory_c", "Alt", tage=200)], [])
    assert archiv[0]["stamm"] == "memory_c"


def test_zwei_themen_mit_gleichem_titel_geben_kein_fremdes_paar_frei():
    themen = [_thema_stamm(f"memory_{n}", "(entfernt)") for n in "abc"]
    hinweise = [{"regel": "zusammenfuehren", "themen": ["(entfernt)", "(entfernt)"],
                 "staemme": ["memory_a", "memory_b"], "aehnlichkeit": 0.0}]
    assert bindung_aus_hinweisen(hinweise, themen) == {
        "zusammenfuehren": frozenset({frozenset({"memory_a", "memory_b"})})}


def test_hinweis_auf_ein_thema_bindet_nicht_alle_themen_mit_gleichem_titel():
    themen = [_thema_stamm("memory_a", "Backup"), _thema_stamm("memory_b", "Backup")]
    hinweise = [{"regel": "archivieren", "thema": "Backup", "stamm": "memory_a", "tage": 200},
                {"regel": "teilen", "thema": "Backup", "stamm": "memory_b", "zeichen": 1, "fakten": 1,
                 "teilgruppe": 9}]
    assert bindung_aus_hinweisen(hinweise, themen) == {"archivieren": frozenset({"memory_a"}),
                                                       "teilen": frozenset({"memory_b"})}


def test_hinweis_ohne_stamm_oder_mit_fremdem_stamm_bindet_nichts():
    themen = [_thema_stamm("memory_a", "Backup")]
    assert bindung_aus_hinweisen([{"regel": "archivieren", "thema": "Backup", "tage": 200},
                                  {"regel": "archivieren", "stamm": "memory_x", "tage": 200},
                                  {"regel": "zusammenfuehren", "staemme": ["memory_a", "memory_a"]},
                                  {"regel": "zusammenfuehren", "staemme": ["memory_a", 5]}], themen) == {}
