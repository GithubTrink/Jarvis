"""TASK-114: Tag-Normalform, Tag-Register, Zugangsanhang, Vorrat, Bereiche (Konzept §8.3, §8.4; ARCH-055)."""

from __future__ import annotations

import json
import threading
from datetime import date, timedelta

import pytest

from jarvis.core import tags as t
from jarvis.core.gedaechtnis_schreiber import Schreiber
from jarvis.core.tags import START_BEREICHE, TagRegister, normalisiere_tag
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START


def register(tmp_path, uhr=None, **kw):
    return TagRegister(tmp_path / "brain", uhr or SimulierteUhr(START), **kw)


def schreibe_register(tmp_path, tags: dict, **extra):
    pfad = tmp_path / "brain" / ".gk" / "tags.json"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps({"schema": 1, "tags": tags, **extra}), encoding="utf-8")


def eintrag(status="aktiv", anzahl=5, erst="2026-12-01", zuletzt="2026-12-10", synonyme=(), thema=None):
    return {"status": status, "synonyme": list(synonyme), "thema": thema, "erst": erst, "zuletzt": zuletzt,
            "anzahl": anzahl, "quelle": "dialog"}


# --- Kriterium 1: Normalform (Konzept §8.3) --------------------------------------------------------


@pytest.mark.parametrize("roh, erwartet", [
    ("Linux", ["linux"]),                                   # Kleinbuchstaben
    ("u\u0308ber", ["über"]),                              # NFC
    ("Raspberry Pi", ["raspberry-pi"]),                    # Leerzeichen → Bindestrich
    ("raspberry_pi", ["raspberry-pi"]),                    # Unterstrich → Bindestrich
    ("a  --  b ", ["a-b"]),                                # mehrere Bindestriche → einer, Rand sauber
    ("Müller Straße", ["müller-straße"]),                  # ä ö ü ß erlaubt
    ("Linux 6.1", ["linux-61"]),                           # Ziffern erlaubt, Punkt entfällt
    ("#linux", ["linux"]),                                  # Obsidian-Raute entfällt
    ("c++", ["cpp"]),                                       # Ausnahmeliste
    ("technik/linux", ["technik/linux"]),
    ("technik/linux/cron", ["technik/linux", "cron"]),     # höchstens zwei Ebenen
    ("ab/cd/ef/gh", ["ab/cd", "ef", "gh"]),
    ("2026", []),                                           # mindestens ein Buchstabe
    ("a", []),                                              # zu kurz
    ("ab", ["ab"]),
    ("x" * 41, []),                                         # zu lang
    ("x" * 40, ["x" * 40]),
    ("???", []),
    ("", []),
])
def test_normalform_je_regel(roh, erwartet):
    assert normalisiere_tag(roh) == erwartet


def test_hoechstens_fuenf_tags_und_zwei_neue_je_wortwechsel(tmp_path):
    r = register(tmp_path)
    assert r.bereite_auf(["eins-a", "zwei-b", "drei-c", "vier-d"]) == ["eins-a", "zwei-b"]  # nur 2 neue
    schreibe_register(tmp_path, {n: eintrag() for n in ("a1", "b2", "c3", "d4", "e5", "f6", "g7")})
    assert r.bereite_auf(["a1", "b2", "c3", "d4", "e5", "f6", "g7"]) == ["a1", "b2", "c3", "d4", "e5"]
    assert r.bereite_auf(["a1", "neu-x", "neu-y", "neu-z", "b2"]) == ["a1", "neu-x", "neu-y", "b2"]


def test_doppelte_tags_werden_zusammengefasst(tmp_path):
    assert register(tmp_path).bereite_auf(["Linux", "linux", "LINUX"]) == ["linux"]


# --- Kriterium 2: gesperrte Muster -----------------------------------------------------------------


@pytest.mark.parametrize("roh", [
    "stefan@example.com",
    "sk-" + "ant-" + "test-0123456789abcdefghij",
    "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0",
    "AK" + "IA" + "0123456789ABCDEF",
    "0170 1234567", "+49 170 1234567", "089/1234567",
    "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4",
    "eyJ" + "hbGciOiJIUzI1NiJ9",
])
def test_gesperrte_muster_werden_verworfen(tmp_path, roh):
    assert register(tmp_path).bereite_auf([roh, "gueltig"]) == ["gueltig"]


def test_ein_registrierter_schluessel_wird_verworfen(tmp_path):
    s = Schwaerzer()
    s.registriere("meinGeheimerWert123")
    assert register(tmp_path, schwaerzer=s).bereite_auf(["meinGeheimerWert123", "ok-tag"]) == ["ok-tag"]


def test_normale_woerter_mit_zahlen_bleiben_erlaubt(tmp_path):
    schreibe_register(tmp_path, {n: eintrag() for n in ("raspberry-pi-4", "python3", "wlan-6")})
    assert register(tmp_path).bereite_auf(["raspberry-pi-4", "python3", "wlan-6"]) == [
        "raspberry-pi-4", "python3", "wlan-6"]


def test_ausnahmeliste_kommt_aus_dem_register(tmp_path):
    schreibe_register(tmp_path, {}, ausnahmen={"c#": "csharp"})
    assert register(tmp_path).bereite_auf(["C#", "c++"]) == ["csharp", "cpp"]


# --- Kriterium 3: Register, Synonyme ---------------------------------------------------------------


def test_register_wird_gelesen_und_synonyme_beim_lesen_aufgeloest(tmp_path):
    schreibe_register(tmp_path, {
        "technik/linux": eintrag(synonyme=["ubuntu-linux", "linux-system"], thema="memory_technik_linux"),
        "cronjob": eintrag(status="kandidat", anzahl=1, erst="2026-12-17", zuletzt="2026-12-17"),
    })
    r = register(tmp_path)
    daten = r.lese()
    assert daten["schema"] == 1 and daten["tags"]["technik/linux"]["status"] == "aktiv"
    assert r.bereite_auf(["Ubuntu Linux", "cronjob"]) == ["technik/linux", "cronjob"]
    assert r.loese_auf("linux-system") == "technik/linux"
    assert r.loese_auf("unbekannt") == "unbekannt"


def test_fehlendes_oder_kaputtes_register_ist_leer_und_wirft_nicht(tmp_path):
    r = register(tmp_path)
    assert r.lese()["tags"] == {}
    pfad = tmp_path / "brain" / ".gk" / "tags.json"
    pfad.parent.mkdir(parents=True)
    pfad.write_text("{kaputt", encoding="utf-8")
    assert r.lese()["tags"] == {} and r.bereite_auf(["linux"]) == ["linux"]


def test_der_kern_schreibt_das_register_nie_und_laesst_wortlaut_tags_unberuehrt(tmp_path):
    schreibe_register(tmp_path, {"technik/linux": eintrag(synonyme=["ubuntu"])})
    pfad = tmp_path / "brain" / ".gk" / "tags.json"
    vorher = pfad.read_bytes()
    r = register(tmp_path)
    r.bereite_auf(["ubuntu", "neu-a"])
    r.zaehle(["technik/linux", "neu-a"])
    assert pfad.read_bytes() == vorher


# --- Kriterium 4: Übergänge ------------------------------------------------------------------------


def zeile(tag, tag_datum):
    return {"ts": f"{tag_datum}T10:00:00+00:00", "tag": tag, "quelle": "dialog"}


def test_kandidat_wird_aktiv_nach_drei_vorkommen_an_zwei_tagen():
    heute = date(2026, 12, 20)
    daten = {"schema": 1, "tags": {}}
    daten = t.wende_zugang_an(daten, [zeile("cronjob", "2026-12-18"), zeile("cronjob", "2026-12-18"),
                                      zeile("cronjob", "2026-12-18")], heute)
    assert daten["tags"]["cronjob"]["status"] == "kandidat"  # 3 Vorkommen, aber nur ein Tag
    assert daten["tags"]["cronjob"]["anzahl"] == 3
    daten = t.wende_zugang_an(daten, [zeile("cronjob", "2026-12-19")], heute)
    e = daten["tags"]["cronjob"]
    assert (e["status"], e["anzahl"], e["erst"], e["zuletzt"]) == ("aktiv", 4, "2026-12-18", "2026-12-19")


def test_zwei_vorkommen_an_zwei_tagen_reichen_nicht():
    daten = t.wende_zugang_an({"schema": 1, "tags": {}}, [zeile("kurz", "2026-12-18"), zeile("kurz", "2026-12-19")],
                              date(2026, 12, 19))
    assert daten["tags"]["kurz"]["status"] == "kandidat"


def test_aktiv_wird_ruhend_nach_90_tagen_und_bei_wiederverwendung_wieder_aktiv():
    daten = {"schema": 1, "tags": {"alt-tag": eintrag(zuletzt="2026-09-01")}}
    assert t.pflege_status(daten, date(2026, 11, 29))["tags"]["alt-tag"]["status"] == "aktiv"   # 89 Tage
    ruhend = t.pflege_status(daten, date(2026, 11, 30))                                           # 90 Tage
    assert ruhend["tags"]["alt-tag"]["status"] == "ruhend"
    neu = t.wende_zugang_an(ruhend, [zeile("alt-tag", "2026-12-05")], date(2026, 12, 5))
    assert neu["tags"]["alt-tag"]["status"] == "aktiv" and neu["tags"]["alt-tag"]["zuletzt"] == "2026-12-05"


def test_fest_aendert_der_kern_nie():
    daten = {"schema": 1, "tags": {"fest-tag": eintrag(status="fest", zuletzt="2020-01-01")}}
    ergebnis = t.pflege_status(daten, date(2026, 12, 20))
    assert ergebnis["tags"]["fest-tag"]["status"] == "fest"
    ergebnis = t.wende_zugang_an(ergebnis, [zeile("fest-tag", "2026-12-20")], date(2026, 12, 20))
    assert ergebnis["tags"]["fest-tag"]["status"] == "fest"


def test_pflege_veraendert_die_eingabe_nicht():
    daten = {"schema": 1, "tags": {"alt-tag": eintrag(zuletzt="2026-01-01")}}
    t.pflege_status(daten, date(2026, 12, 20))
    assert daten["tags"]["alt-tag"]["status"] == "aktiv"


def test_synonym_im_zugang_zaehlt_fuer_das_ziel():
    daten = {"schema": 1, "tags": {"technik/linux": eintrag(synonyme=["ubuntu-linux"], anzahl=1)}}
    daten = t.wende_zugang_an(daten, [zeile("ubuntu-linux", "2026-12-20")], date(2026, 12, 20))
    assert daten["tags"]["technik/linux"]["anzahl"] == 2 and "ubuntu-linux" not in daten["tags"]


# --- Kriterium 5: Zugangsanhang --------------------------------------------------------------------


def test_zaehle_haengt_nur_an_den_zugang_an(tmp_path):
    r = register(tmp_path)
    r.zaehle(["technik/linux", "cronjob"])
    pfad = tmp_path / "brain" / ".gk" / "tag-zugang.jsonl"
    zeilen = [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines()]
    assert [z["tag"] for z in zeilen] == ["technik/linux", "cronjob"]
    assert zeilen[0]["ts"].startswith("2026-12-17") and zeilen[0]["quelle"] == "dialog"
    assert not (tmp_path / "brain" / ".gk" / "tags.json").exists()


def test_zwei_schreiber_verlieren_und_zerreissen_keine_zeile(tmp_path):
    uhr = SimulierteUhr(START)
    a, b = register(tmp_path, uhr), register(tmp_path, uhr)

    def lauf(reg, name):
        for i in range(60):
            reg.zaehle([f"{name}-{i}"])

    fäden = [threading.Thread(target=lauf, args=(a, "alpha")), threading.Thread(target=lauf, args=(b, "beta"))]
    for f in fäden:
        f.start()
    for f in fäden:
        f.join()
    zeilen = (tmp_path / "brain" / ".gk" / "tag-zugang.jsonl").read_text(encoding="utf-8").splitlines()
    tags = [json.loads(z)["tag"] for z in zeilen]  # jede Zeile ist gültiges JSON
    assert len(tags) == 120 and len(set(tags)) == 120
    assert sorted(zeile["tag"] for zeile in a.lese_zugang()) == sorted(tags)  # Lesen ohne Sperre


# --- Kriterium 6: Vorrat ---------------------------------------------------------------------------


def test_vorrat_nimmt_die_haeufigsten_60_aktiven_und_festen_stabil_sortiert(tmp_path):
    tags = {f"tag-{i:03d}": eintrag(anzahl=100 - i) for i in range(70)}
    tags["fest-wichtig"] = eintrag(status="fest", anzahl=1)
    tags["ruhend-x"] = eintrag(status="ruhend", anzahl=999)
    tags["kandidat-x"] = eintrag(status="kandidat", anzahl=999)
    tags["ersetzt-x"] = eintrag(status="ersetzt", anzahl=999)
    tags["gleich-b"] = eintrag(anzahl=70)
    tags["gleich-a"] = eintrag(anzahl=70)
    schreibe_register(tmp_path, tags)
    zeile = register(tmp_path).vorrat("2026-12-17-01")
    namen = zeile.split(", ")
    assert "\n" not in zeile and len(namen) == 60
    assert namen[0] == "tag-000" and "fest-wichtig" not in namen  # nach Häufigkeit; fest mit 1 liegt hinter Rang 60
    assert not {"ruhend-x", "kandidat-x", "ersetzt-x"} & set(namen)
    assert namen.index("gleich-a") < namen.index("gleich-b")       # gleiche Häufigkeit: nach Namen


def test_feste_tags_gehoeren_in_den_vorrat(tmp_path):
    schreibe_register(tmp_path, {"fest-wichtig": eintrag(status="fest", anzahl=1), "a-b": eintrag(anzahl=3)})
    assert register(tmp_path).vorrat("x-01") == "a-b, fest-wichtig"


def test_vorrat_ist_je_abschnitt_eingefroren(tmp_path):
    schreibe_register(tmp_path, {"erster": eintrag(anzahl=9)})
    r = register(tmp_path)
    erst = r.vorrat("2026-12-17-01")
    schreibe_register(tmp_path, {"erster": eintrag(anzahl=9), "zweiter": eintrag(anzahl=50)})
    assert r.vorrat("2026-12-17-01").encode() == erst.encode()      # bytegleich innerhalb des Abschnitts
    assert "zweiter" in r.vorrat("2026-12-17-02")                    # neuer Abschnitt: neuer Stand


def test_leeres_register_ergibt_leeren_vorrat(tmp_path):
    assert register(tmp_path).vorrat("x") == ""


# --- Kriterium 7: neue Bereiche nie automatisch ----------------------------------------------------


def test_startvorrat_der_bereiche():
    assert START_BEREICHE == ("technik", "haushalt", "familie", "gesundheit", "arbeit", "freizeit", "finanzen",
                              "projekt", "jarvis")


def test_unbekannter_bereich_bleibt_kandidat_und_erscheint_nicht_im_vorrat():
    heute = date(2026, 12, 20)
    zugang = [zeile("haustiere/hund", f"2026-12-{tag:02d}") for tag in (10, 11, 12, 13, 14)]
    daten = t.wende_zugang_an({"schema": 1, "tags": {}}, zugang, heute)
    assert daten["tags"]["haustiere/hund"]["status"] == "kandidat"
    linux = [zeile("technik/linux", "2026-12-10")] * 3 + [zeile("technik/linux", "2026-12-12")]
    daten = t.wende_zugang_an(daten, linux, heute)
    assert daten["tags"]["technik/linux"]["status"] == "aktiv"      # bekannter Bereich: Regel greift


def test_aktiver_eintrag_mit_unbekanntem_bereich_kommt_nicht_in_den_vorrat(tmp_path):
    schreibe_register(tmp_path, {"haustiere/hund": eintrag(anzahl=50), "technik/linux": eintrag(anzahl=3)})
    assert register(tmp_path).vorrat("x") == "technik/linux"


def test_bestaetigte_bereiche_stehen_im_register_und_vorschlaege_tragen_ein_eigenes_feld(tmp_path):
    schreibe_register(tmp_path, {"haustiere/hund": eintrag(anzahl=5)}, bereiche=["haustiere"],
                      bereich_vorschlaege={"auto": {"begruendung": "x", "beispiele": ["auto/tuev"]}})
    r = register(tmp_path)
    assert "haustiere" in r.bereiche() and set(START_BEREICHE) <= set(r.bereiche())
    assert "auto" not in r.bereiche()                                  # Vorschlag ist noch kein Bereich
    assert r.lese()["bereich_vorschlaege"]["auto"]["beispiele"] == ["auto/tuev"]
    assert r.vorrat("x") == "haustiere/hund"


def test_der_kern_legt_nie_einen_bereich_an(tmp_path):
    r = register(tmp_path)
    r.bereite_auf(["haustiere/hund"])
    r.zaehle(["haustiere/hund"])
    assert not (tmp_path / "brain" / ".gk" / "tags.json").exists()
    assert "haustiere" not in r.bereiche()


# --- Kriterium 8: Tags.md --------------------------------------------------------------------------


def test_tags_md_ist_deterministisch_und_idempotent(tmp_path):
    schreibe_register(tmp_path, {
        "technik/linux": eintrag(synonyme=["ubuntu-linux"], thema="memory_technik_linux", anzahl=42),
        "cronjob": eintrag(status="kandidat", anzahl=1), "fest-tag": eintrag(status="fest")})
    r = register(tmp_path)
    erst = r.uebersicht()
    assert erst == r.uebersicht() == register(tmp_path).uebersicht()
    with Schreiber(tmp_path, SimulierteUhr(START), Schwaerzer()).lauf() as lauf:  # einziger Schreibweg (TASK-162)
        pfad = lauf.schreibe_tags_uebersicht(r)
    assert pfad == tmp_path / "brain" / "memory" / "Tags.md"
    inhalt = pfad.read_bytes()
    with Schreiber(tmp_path, SimulierteUhr(START), Schwaerzer()).lauf() as lauf:
        assert lauf.schreibe_tags_uebersicht(r) == pfad
    assert pfad.read_bytes() == inhalt
    text = inhalt.decode()
    assert "technik/linux" in text and "ubuntu-linux" in text and "[[memory_technik_linux]]" in text
    assert "nicht von Hand" in text and text.index("fest-tag") > 0
    assert not list(pfad.parent.glob(".tmp*")) and not list(pfad.parent.glob("*.tmp"))


def test_tags_md_ohne_register_ist_leer_aber_gueltig(tmp_path):
    text = register(tmp_path).uebersicht()
    assert text.startswith("---") and "# Tags" in text


def test_uhr_wird_fuer_zeitstempel_genutzt(tmp_path):
    uhr = SimulierteUhr(START)
    r = register(tmp_path, uhr)
    uhr.vorspulen(timedelta(days=3))
    r.zaehle(["abc"])
    assert r.lese_zugang()[0]["ts"].startswith("2026-12-20")
