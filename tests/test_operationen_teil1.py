"""TASK-121: Operationen Teil 1 im Schreiber (Konzept §9.3, §9.4, §9.6, §9.8, §9.11), temporärer Ordner."""

from __future__ import annotations

import json

import pytest

from jarvis.core.gedaechtnis_schreiber import Grenzen, Schreiber
from jarvis.core.tags import TagRegister
from jarvis.gk.arbeiter import Arbeiter
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

THEMEN = "brain/memory/themen"
EINGANG = "brain/memory/_eingang/vorschlaege.md"


def schreiber(tmp_path, **kw):
    uhr = SimulierteUhr(START)
    grenzen = kw.pop("grenzen", None)
    return Schreiber(tmp_path, uhr, Schwaerzer(), grenzen=Grenzen(**grenzen) if grenzen else None, **kw), uhr


def thema(titel="Cronjob einrichten", **felder):
    op = {"op": "thema_anlegen", "titel": titel, "tags": ["technik/linux"], "kurz": "Nächtliche Sicherung."}
    op.update(felder)
    return op


def datei(tmp_path, name="memory_cronjob-einrichten"):
    return tmp_path / THEMEN / f"{name}.md"


def vorschlaege(tmp_path):
    try:
        return (tmp_path / EINGANG).read_text(encoding="utf-8")
    except OSError:
        return ""


def journal(tmp_path):
    zeilen = []
    for d in sorted((tmp_path / "brain" / ".gk" / "journal").glob("*.jsonl")):
        zeilen += [json.loads(z) for z in d.read_text(encoding="utf-8").splitlines()]
    return zeilen


def fuehre(tmp_path, operationen, abschnitte=("a-2026-12-17-01",), **kw):
    s, _ = schreiber(tmp_path, **kw)
    with s.lauf() as lauf:
        return lauf.fuehre_aus(operationen, set(abschnitte))


# ── Kriterium 1: kurz_setzen, verweis_setzen, widerspruch_melden, profil_ergaenzen ──────────────


def test_kurz_setzen_aendert_kopf_und_abschnitt_und_journal_hat_den_alten_stand(tmp_path):
    fuehre(tmp_path, [thema()])
    vorher = datei(tmp_path).read_text(encoding="utf-8")
    erg = fuehre(tmp_path, [{"op": "kurz_setzen", "thema": "memory_cronjob-einrichten",
                             "kurz": "Neu: täglich um drei."}])
    assert erg[0].status == "ok"
    text = datei(tmp_path).read_text(encoding="utf-8")
    assert 'kurz: "Neu: täglich um drei."' in text
    assert "## Kurzfassung\nNeu: täglich um drei.\n" in text
    assert "Nächtliche Sicherung." not in text
    eintrag = [z for z in journal(tmp_path) if z["op"] == "kurz_setzen"][-1]
    assert eintrag["vorher_sha"] and eintrag["vorher_sha"] != eintrag["nachher_sha"]
    # der alte Stand liegt als Vorzustand des Laufs vor
    kopien = list((tmp_path / "brain" / ".gk" / "versionen").glob(f"*/{THEMEN}/memory_cronjob-einrichten.md"))
    assert any(k.read_text(encoding="utf-8") == vorher for k in kopien)


def test_kurz_setzen_zweimal_ist_schon_wirksam(tmp_path):
    fuehre(tmp_path, [thema()])
    op = {"op": "kurz_setzen", "thema": "memory_cronjob-einrichten", "kurz": "Neu."}
    assert fuehre(tmp_path, [op])[0].status == "ok"
    assert fuehre(tmp_path, [op])[0].status == "schon_wirksam"


def test_verweis_setzen_schreibt_die_syntax_selbst_und_nur_auf_vorhandene_themen(tmp_path):
    erg = fuehre(tmp_path, [thema(ref="t1"), thema("Netzwerk", ref="t2"),
                            {"op": "verweis_setzen", "thema": "t1", "auf": "t2"},
                            {"op": "verweis_setzen", "thema": "t1", "auf": "memory_gibt_es_nicht"},
                            {"op": "verweis_setzen", "thema": "t1", "auf": "[[t2]]"}])
    assert [e.status for e in erg] == ["ok", "ok", "ok", "abgelehnt", "abgelehnt"]
    text = datei(tmp_path).read_text(encoding="utf-8")
    assert "## Verwandt\n\n- [[memory_netzwerk]]\n" in text
    assert fuehre(tmp_path, [{"op": "verweis_setzen", "thema": "memory_cronjob-einrichten",
                              "auf": "memory_netzwerk"}])[0].status == "schon_wirksam"


def test_widerspruch_melden_steht_unter_offen_und_widersprueche_mit_quelle(tmp_path):
    fuehre(tmp_path, [thema()])
    op = {"op": "widerspruch_melden", "thema": "memory_cronjob-einrichten",
          "text": "Uhrzeit 03:00 oder 04:00?", "quelle": "a-2026-12-17-01"}
    assert fuehre(tmp_path, [op])[0].status == "ok"
    text = datei(tmp_path).read_text(encoding="utf-8")
    abschnitt = text.split("## Offen und Widersprüche\n", 1)[1].split("\n## ", 1)[0]
    assert "Uhrzeit 03:00 oder 04:00?" in abschnitt
    assert fuehre(tmp_path, [op])[0].status == "schon_wirksam"
    ohne_quelle = dict(op, quelle="a-fremd")
    assert fuehre(tmp_path, [ohne_quelle])[0].status == "abgelehnt"


def test_profil_ergaenzen_aus_dem_plan_wird_zum_vorschlag_und_schreibt_nicht_ins_profil(tmp_path):
    # SEC-F-20 (PO-Entscheidung 2026-12-20): vorher hängte die Operation einen datierten Abschnitt direkt ans Profil.
    s, _ = schreiber(tmp_path, nutzer="stefan")
    op = {"op": "profil_ergaenzen", "text": "Der Hund heißt Bello.", "quelle": "a-2026-12-17-01"}
    with s.lauf() as lauf:
        erg = lauf.fuehre_aus([op, dict(op, quelle="a-fremd")], {"a-2026-12-17-01"})
    assert [e.status for e in erg] == ["vorschlag", "abgelehnt"]
    assert not (tmp_path / "memory" / "users" / "stefan.md").exists()
    assert "Bello" in vorschlaege(tmp_path)
    assert any(z["op"] == "profil_ergaenzen" and z["status"] == "vorschlag" for z in journal(tmp_path))


def test_profil_ergaenzen_bei_gesperrtem_profil_wird_zum_vorschlag(tmp_path):
    profil = tmp_path / "memory" / "users" / "stefan.md"
    profil.parent.mkdir(parents=True)
    profil.write_text("---\ngesperrt: true\n---\nHand\n", encoding="utf-8")
    erg = fuehre(tmp_path, [{"op": "profil_ergaenzen", "text": "Neu.", "quelle": "a-2026-12-17-01"}])
    assert erg[0].status == "vorschlag"
    assert profil.read_text(encoding="utf-8") == "---\ngesperrt: true\n---\nHand\n"
    assert "profil_ergaenzen" in vorschlaege(tmp_path)


@pytest.mark.parametrize("op", [
    {"op": "kurz_setzen", "thema": "t1", "kurz": "k" * 301},
    {"op": "kurz_setzen", "thema": "t1", "kurz": "zwei\nZeilen"},
    {"op": "kurz_setzen", "thema": "t1", "kurz": "# Überschrift"},
    {"op": "kurz_setzen", "thema": "t1", "kurz": "siehe [[x]]"},
    {"op": "kurz_setzen", "thema": "t1", "kurz": "k", "pfad": "../x"},
    {"op": "kurz_setzen", "thema": "memory_unbekannt", "kurz": "k"},
    {"op": "widerspruch_melden", "thema": "t1", "text": "x" * 301, "quelle": "a-2026-12-17-01"},
    {"op": "widerspruch_melden", "thema": "t1", "text": "a\u2028b", "quelle": "a-2026-12-17-01"},
    {"op": "profil_ergaenzen", "text": "x" * 301, "quelle": "a-2026-12-17-01"},
    {"op": "profil_ergaenzen", "text": "## Neu", "quelle": "a-2026-12-17-01"},
    {"op": "verweis_setzen", "thema": "t1", "auf": "t1", "extra": 1},
])
def test_neue_operationen_pruefen_felder_laengen_einzeiligkeit(tmp_path, op):
    erg = fuehre(tmp_path, [thema(ref="t1"), op])
    assert erg[0].status == "ok" and erg[1].status == "abgelehnt"


def test_neue_operationen_maskieren_und_schwaerzen(tmp_path):
    schwaerzer = Schwaerzer()
    schluessel = "sk-ant-" + "api03-" + "B" * 30
    schwaerzer.registriere(schluessel)
    s = Schreiber(tmp_path, SimulierteUhr(START), schwaerzer)
    with s.lauf() as lauf:
        lauf.fuehre_aus([thema(ref="t1"),
                         {"op": "kurz_setzen", "thema": "t1", "kurz": f"mit <b> {schluessel}"},
                         {"op": "widerspruch_melden", "thema": "t1", "text": f"auch {schluessel} <i>",
                          "quelle": "a-2026-12-17-01"}], {"a-2026-12-17-01"})
    for d in tmp_path.rglob("*"):
        if d.is_file():
            roh = d.read_text(encoding="utf-8", errors="ignore")
            assert schluessel not in roh, d
    text = datei(tmp_path).read_text(encoding="utf-8")
    assert "<b>" not in text and "<i>" not in text and "‹b›" in text


# ── Kriterium 2: bereich_vorschlagen ist immer ein Vorschlag ────────────────────────────────────


@pytest.mark.parametrize("betriebsart", ["auto", "probe"])
def test_bereich_vorschlagen_ist_immer_nur_ein_vorschlag_und_aendert_das_register_nicht(tmp_path, betriebsart):
    s, uhr = schreiber(tmp_path, betriebsart=betriebsart)
    register = TagRegister(tmp_path / "brain", uhr)
    vorher_bereiche = register.bereiche()
    register_datei = tmp_path / "brain" / ".gk" / "tags.json"
    vorher = register_datei.read_bytes() if register_datei.exists() else None
    op = {"op": "bereich_vorschlagen", "bereich": "garten", "begruendung": "Mehrere Gespräche über Beete.",
          "beispiele": ["Tomaten pflanzen", "Rasen mähen"]}
    with s.lauf() as lauf:
        erg = lauf.fuehre_aus([op], set())
    assert erg[0].status == "vorschlag"
    assert register.bereiche() == vorher_bereiche and "garten" not in register.bereiche()
    assert (register_datei.read_bytes() if register_datei.exists() else None) == vorher
    zeile = vorschlaege(tmp_path)
    assert "bereich_vorschlagen" in zeile and "garten" in zeile and "Tomaten pflanzen" in zeile
    assert "Mehrere Gespräche über Beete." in zeile


def test_bereich_vorschlagen_pruefungen_und_idempotenz(tmp_path):
    ok = {"op": "bereich_vorschlagen", "bereich": "garten", "begruendung": "Beete.", "beispiele": ["a"]}
    erg = fuehre(tmp_path, [
        ok, ok,
        dict(ok, bereich="technik"),                       # gibt es schon
        dict(ok, bereich="Gar ten!"),                      # ungültiger Name
        dict(ok, begruendung="x" * 301),
        dict(ok, beispiele=["x"] * 6),
        dict(ok, beispiele="nicht-liste"),
    ])
    assert [e.status for e in erg] == ["vorschlag", "schon_wirksam", "abgelehnt", "abgelehnt", "abgelehnt",
                                       "abgelehnt", "abgelehnt"]
    assert sum("bereich_vorschlagen:" in z for z in vorschlaege(tmp_path).splitlines()) == 1


# ── Kriterium 3: neue Themen sind nicht begrenzt ────────────────────────────────────────────────


def test_fuenfundzwanzig_neue_themen_in_einem_plan_werden_alle_angelegt(tmp_path):
    ops = [thema(f"Thema Nummer {i:02d}") for i in range(25)]
    erg = fuehre(tmp_path, ops)
    assert [e.status for e in erg] == ["ok"] * 25
    assert len(list((tmp_path / THEMEN).glob("*.md"))) == 25
    assert vorschlaege(tmp_path) == ""


@pytest.mark.parametrize("betriebsart", ["auto", "probe"])
def test_thema_anlegen_wirkt_in_beiden_betriebsarten_direkt(tmp_path, betriebsart):
    erg = fuehre(tmp_path, [thema(), {"op": "fakt_hinzufuegen", "thema": "memory_cronjob-einrichten",
                                      "text": "Läuft um 03:00.", "quelle": "a-2026-12-17-01"}],
                 betriebsart=betriebsart)
    assert [e.status for e in erg] == ["ok", "ok"]
    assert datei(tmp_path).is_file()


def test_unbekannte_betriebsart_wird_abgelehnt(tmp_path):
    with pytest.raises(ValueError):
        Schreiber(tmp_path, SimulierteUhr(START), Schwaerzer(), betriebsart="egal")


def test_es_gibt_keine_eigene_themengrenze_nur_die_operationsgrenze(tmp_path):
    erg = fuehre(tmp_path, [thema(f"Thema {chr(97 + i)}x") for i in range(6)], grenzen={"operationen_max": 4})
    assert [e.status for e in erg] == ["ok"] * 4 + ["grenze"] * 2


# ── Kriterium 4: Kopfschema ─────────────────────────────────────────────────────────────────────

PFLICHT = ("typ", "titel", "tags", "status", "verwaltet", "gesperrt", "erstellt", "aktualisiert", "kurz", "schema")
ABSCHNITTE = ["## Kurzfassung", "## Fakten", "## Unterthemen", "## Verwandt", "## Offen und Widersprüche",
              "## Veraltet", "## Notizen"]


def pruefe_schema(text):
    kopf = {}
    zeilen = text.split("\n")
    assert zeilen[0] == "---"
    for z in zeilen[1:]:
        if z == "---":
            break
        if ":" in z and not z.startswith((" ", "-")):
            kopf[z.split(":", 1)[0]] = z.split(":", 1)[1].strip()
    for feld in PFLICHT:
        assert feld in kopf, feld
    positionen = [text.index("\n" + a + "\n") for a in ABSCHNITTE]
    assert positionen == sorted(positionen)


def test_jede_geschriebene_themendatei_besteht_die_schemapruefung(tmp_path):
    fuehre(tmp_path, [thema(ref="t1"), thema("Netzwerk", ref="t2"),
                      {"op": "fakt_hinzufuegen", "thema": "t1", "text": "Fakt.", "quelle": "a-2026-12-17-01"},
                      {"op": "kurz_setzen", "thema": "t1", "kurz": "Neu."},
                      {"op": "verweis_setzen", "thema": "t1", "auf": "t2"},
                      {"op": "widerspruch_melden", "thema": "t1", "text": "Streit.", "quelle": "a-2026-12-17-01"}])
    dateien = list((tmp_path / THEMEN).glob("*.md"))
    assert len(dateien) == 2
    for d in dateien:
        pruefe_schema(d.read_text(encoding="utf-8"))


@pytest.mark.parametrize("schaden", [
    lambda t: t.replace("schema: 1\n", ""),                       # Pflichtfeld fehlt
    lambda t: t.replace("kurz: ", "kurzx: "),                     # Pflichtfeld umbenannt
    lambda t: t.replace("## Veraltet\n", ""),                     # Abschnitt fehlt
    lambda t: t.replace("## Fakten\n", "## Fakten\n\n## Fakten\n"),  # doppelt -> Reihenfolge
])
def test_beschaedigte_themendatei_wird_nicht_geschrieben_sondern_wird_ein_vorschlag(tmp_path, schaden):
    fuehre(tmp_path, [thema()])
    ziel = datei(tmp_path)
    kaputt = schaden(ziel.read_text(encoding="utf-8"))
    ziel.write_text(kaputt, encoding="utf-8")
    # der Stand des Schreibers kennt die Hand-Änderung nicht: Prüfsumme anpassen, damit nur das Schema greift
    stand = tmp_path / "brain" / ".gk" / "stand.json"
    daten = json.loads(stand.read_text(encoding="utf-8"))
    import hashlib
    daten["dateien"][f"{THEMEN}/memory_cronjob-einrichten.md"] = hashlib.sha256(kaputt.encode()).hexdigest()
    stand.write_text(json.dumps(daten), encoding="utf-8")
    erg = fuehre(tmp_path, [{"op": "fakt_hinzufuegen", "thema": "memory_cronjob-einrichten", "text": "Neuer Fakt.",
                             "quelle": "a-2026-12-17-01"}])
    assert erg[0].status == "vorschlag"
    assert ziel.read_text(encoding="utf-8") == kaputt
    assert "fakt_hinzufuegen" in vorschlaege(tmp_path)


# ── Kriterium 5: Grenzen je Themendatei ─────────────────────────────────────────────────────────


def test_ueber_40_fakten_wird_geschrieben_und_genau_ein_teilen_vorschlag_abgelegt(tmp_path):
    fuehre(tmp_path, [thema()])
    ops = [{"op": "fakt_hinzufuegen", "thema": "memory_cronjob-einrichten", "text": f"Fakt Nummer {i}",
            "quelle": "a-2026-12-17-01"} for i in range(45)]
    erg = fuehre(tmp_path, ops)
    assert [e.status for e in erg] == ["ok"] * 45
    text = datei(tmp_path).read_text(encoding="utf-8")
    assert all(f"Fakt Nummer {i}" in text for i in range(45))
    assert vorschlaege(tmp_path).count("thema_teilen") == 1


def test_ueber_6000_zeichen_loest_den_teilen_vorschlag_einmal_aus(tmp_path):
    fuehre(tmp_path, [thema()])
    lang = "Lang " * 55  # 275 Zeichen je Fakt, 25 Fakten > 6000 Zeichen, aber < 40 Fakten
    ops = [{"op": "fakt_hinzufuegen", "thema": "memory_cronjob-einrichten", "text": f"{lang}{i}",
            "quelle": "a-2026-12-17-01"} for i in range(25)]
    fuehre(tmp_path, ops)
    assert len(datei(tmp_path).read_text(encoding="utf-8")) > 6000
    fuehre(tmp_path, [{"op": "fakt_hinzufuegen", "thema": "memory_cronjob-einrichten", "text": "Noch einer",
                       "quelle": "a-2026-12-17-01"}])
    assert vorschlaege(tmp_path).count("thema_teilen") == 1


def test_unter_den_grenzen_gibt_es_keinen_teilen_vorschlag(tmp_path):
    fuehre(tmp_path, [thema(), {"op": "fakt_hinzufuegen", "thema": "memory_cronjob-einrichten", "text": "Einer.",
                                "quelle": "a-2026-12-17-01"}])
    assert "thema_teilen" not in vorschlaege(tmp_path)


# ── Kriterium 6: Plan speichern, Idempotenz ─────────────────────────────────────────────────────


def test_der_plan_wird_vor_der_ausfuehrung_unter_dem_lauf_gespeichert(tmp_path):
    s, _ = schreiber(tmp_path)
    plan = [thema(), {"op": "unbekannt"}]
    with s.lauf() as lauf:
        lauf.fuehre_aus(plan, set())
    dateien = list((tmp_path / "brain" / ".gk" / "plaene").glob(f"{lauf.id}*.json"))
    assert len(dateien) == 1
    assert json.loads(dateien[0].read_text(encoding="utf-8"))["operationen"] == plan


def test_der_gespeicherte_plan_ist_geschwaerzt(tmp_path):
    schwaerzer = Schwaerzer()
    schluessel = "sk-ant-" + "api03-" + "C" * 30
    schwaerzer.registriere(schluessel)
    s = Schreiber(tmp_path, SimulierteUhr(START), schwaerzer)
    with s.lauf() as lauf:
        lauf.fuehre_aus([thema(kurz=f"mit {schluessel}")], set())
    for d in (tmp_path / "brain" / ".gk" / "plaene").glob("*.json"):
        assert schluessel not in d.read_text(encoding="utf-8")


def test_derselbe_plan_zweimal_aendert_nichts(tmp_path):
    plan = [thema(ref="t1"), {"op": "fakt_hinzufuegen", "thema": "t1", "text": "Fakt.", "quelle": "a-2026-12-17-01"},
            {"op": "kurz_setzen", "thema": "t1", "kurz": "Neu."},
            {"op": "verweis_setzen", "thema": "t1", "auf": "t1"},
            {"op": "widerspruch_melden", "thema": "t1", "text": "Streit.", "quelle": "a-2026-12-17-01"},
            ]  # profil_ergaenzen ist seit SEC-F-20 immer ein Vorschlag (kein Zustand, der „schon wirksam“ sein kann)
    fuehre(tmp_path, plan)
    stand = {p: p.read_bytes() for p in tmp_path.rglob("*.md")}
    erg = fuehre(tmp_path, plan)
    assert all(e.status == "schon_wirksam" for e in erg), [(e.op, e.status) for e in erg]
    assert {p: p.read_bytes() for p in tmp_path.rglob("*.md")} == stand


# ── Kriterium 7: Arbeiter mit den neuen Operationen ─────────────────────────────────────────────


def test_arbeiter_fuehrt_im_abschnitt_nur_die_erlaubten_operationen_aus_und_lehnt_die_uebrigen_ab(tmp_path):
    from jarvis.core.gedaechtnis import Gedaechtnis
    from jarvis.core.gk_auftrag import Auftragsordner
    from jarvis.core.prompt import Beitrag

    uhr = SimulierteUhr(START)
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    g = Gedaechtnis(tmp_path, uhr, lambda t: "Es ging um den Cronjob.\nMERKEN: Der Hund heißt Bello.", auftraege=ordner)
    ordner.herzschlag_schreiben()

    def planer(auftrag):
        quelle = f"a-{auftrag['id']}"
        return {"operationen": [
            {"op": "thema_anlegen", "ref": "t1", "titel": "Cronjob", "tags": [], "kurz": "Sicherung."},
            {"op": "thema_anlegen", "ref": "t2", "titel": "Netz", "tags": [], "kurz": "Router."},
            {"op": "fakt_hinzufuegen", "thema": "t1", "text": "Läuft um drei.", "quelle": quelle},
            {"op": "kurz_setzen", "thema": "t1", "kurz": "Nächtliche Sicherung um drei."},
            {"op": "verweis_setzen", "thema": "t1", "auf": "t2"},
            {"op": "widerspruch_melden", "thema": "t1", "text": "Oder vier?", "quelle": quelle},
            {"op": "profil_ergaenzen", "text": "Mag Cronjobs.", "quelle": quelle},
            {"op": "bereich_vorschlagen", "bereich": "garten", "begruendung": "Beete.", "beispiele": ["Rasen"]},
            {"op": "themen_loeschen", "thema": "t1"},
        ]}

    assert g.aufraeumen([Beitrag("user", "a"), Beitrag("assistant", "b")]) is not None
    arbeiter = Arbeiter(tmp_path, uhr, planer)
    arbeiter.lauf_einmal()
    cron = datei(tmp_path, "memory_cronjob").read_text(encoding="utf-8")
    # Seit TASK-145 führt der Arbeiter zu einem Abschnitt nur noch dessen drei Operationen aus (SEC-F-12); die
    # übrigen Operationen des Schreibers sind oben direkt geprüft, hier werden sie je Auftragsart abgelehnt.
    assert "Läuft um drei." in cron and "Nächtliche Sicherung um drei." not in cron
    assert "[[memory_netz]]" not in cron and "Oder vier?" not in cron
    # SEC-F-20 (PO 2026-12-20): profil_ergaenzen aus dem Plan landet als Vorschlag, nicht im Profil
    assert not (tmp_path / "memory" / "users" / "stefan.md").exists()  # TASK-152: auch „MERKEN:“ ist nur Vorschlag
    assert "Mag Cronjobs." in vorschlaege(tmp_path)
    assert "bereich_vorschlagen" not in vorschlaege(tmp_path)
    abgelehnt = {z["op"] for z in journal(tmp_path) if z["status"] == "abgelehnt"}
    # unbekannte Operationsnamen stehen nie im Journal, sondern als „?“ (SEC-F-21)
    assert {"kurz_setzen", "verweis_setzen", "widerspruch_melden", "bereich_vorschlagen", "?"} <= abgelehnt
    assert "themen_loeschen" not in abgelehnt
