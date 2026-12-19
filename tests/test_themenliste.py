"""TASK-122: ``MEMORY.md`` als erzeugte Themenliste, getrennte Prompt-Budgets (Konzept §9.5, §9.6)."""

from __future__ import annotations

import json
import re

import pytest

from jarvis.core.gedaechtnis import Einstellungen, Gedaechtnis
from jarvis.core.gedaechtnis_schreiber import Schreiber
from jarvis.core.prompt import Eingabe, PromptBauer
from jarvis.core.themen import kuerze, kuerze_hub
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

HUB = "brain/memory/MEMORY.md"
EINGANG = "brain/memory/_eingang/vorschlaege.md"
THEMEN = "brain/memory/themen"


def aufbau(tmp_path, **einst):
    uhr = SimulierteUhr(START)
    return Gedaechtnis(tmp_path, uhr, None, einstellungen=Einstellungen(**einst) if einst else None), uhr


def themen_anlegen(tmp_path, ops):
    s = Schreiber(tmp_path, SimulierteUhr(START), Schwaerzer())
    with s.lauf() as lauf:
        return lauf.fuehre_aus(ops, set())


def baum(tmp_path):
    return themen_anlegen(tmp_path, [
        {"op": "thema_anlegen", "ref": "t1", "titel": "Technik", "tags": [], "kurz": "Linux, Sicherung, Netz"},
        {"op": "thema_anlegen", "ref": "t2", "titel": "Linux", "oberthema": "t1", "tags": [],
         "kurz": "Cronjob, Pakete"},
        {"op": "thema_anlegen", "ref": "t3", "titel": "Cronjob", "oberthema": "t2", "tags": [],
         "kurz": "Nachts um drei"},
        {"op": "thema_anlegen", "titel": "Familie", "tags": [], "kurz": "Termine, Urlaub"},
    ])


def hub(tmp_path):
    return (tmp_path / HUB).read_text(encoding="utf-8")


def themenabschnitt(text):
    return text.split("## Themen\n", 1)[1].split("\n## ", 1)[0]


def vorschlaege(tmp_path):
    try:
        return (tmp_path / EINGANG).read_text(encoding="utf-8")
    except OSError:
        return ""


def baustein(kontext, name):
    """Text eines Bausteins im Datenblock ohne Kennzeichnung (``[Name]``) und ohne Abschlussmarke."""
    rest = kontext.split(f"[{name}]\n", 1)[1]
    return rest.split("\n\n[", 1)[0].rsplit("\n</gedaechtnis>", 1)[0]


def hub_mit_vielen_themen(tmp_path, anzahl=40, immer="IMMERWICHTIG Antworten kurz halten",
                          notizen="ALTMERKPUNKT Espresso"):
    """Viele Themen (lange Beschreibungen) plus Zeilen unter Immer wichtig und Notizen (wie nach der Migration)."""
    themen_anlegen(tmp_path, [{"op": "thema_anlegen", "titel": f"Thema {i:02d}", "tags": [],
                               "kurz": "Eine ziemlich lange Beschreibung des Themas mit vielen Wörtern. " * 3}
                              for i in range(anzahl)])
    g, _ = aufbau(tmp_path)
    g.hub_aktualisieren()
    ziel = tmp_path / HUB
    text = ziel.read_text(encoding="utf-8")
    text = text.replace("## Immer wichtig\n", f"## Immer wichtig\n- {immer}\n", 1)
    text = text.replace("<!-- Bereich des Menschen -->\n", f"<!-- Bereich des Menschen -->\n{notizen}\n", 1)
    ziel.write_text(text, encoding="utf-8")
    return g


def journal(tmp_path):
    zeilen = []
    for d in sorted((tmp_path / "brain" / ".gk" / "journal").glob("*.jsonl")):
        zeilen += [json.loads(z) for z in d.read_text(encoding="utf-8").splitlines()]
    return zeilen


# ── Kriterium 1: Aufbau und erzeugte Themenliste ────────────────────────────────────────────────


def test_hub_hat_kopfdaten_abschnitte_und_themenliste_aus_den_dateien(tmp_path):
    baum(tmp_path)
    g, _ = aufbau(tmp_path)
    assert g.hub_aktualisieren() == "ok"
    text = hub(tmp_path)
    kopf = text.split("\n---\n", 1)[0]
    for zeile in ("typ: hub", "verwaltet: jarvis", "schema: 1", "aktualisiert: 2026-12-17"):
        assert zeile in kopf
    assert text.index("## Themen") < text.index("## Immer wichtig") < text.index("## Notizen")
    assert themenabschnitt(text).strip().splitlines() == [
        "- [[memory_familie|Familie]] – Termine, Urlaub",
        "- [[memory_technik|Technik]] – Linux, Sicherung, Netz",
        "  - [[memory_technik_linux|Linux]] – Cronjob, Pakete",
    ]  # zwei Ebenen, Unterthemen der zweiten Ebene stehen nur in den Dateien; stabile Reihenfolge nach Name


def test_nur_aktive_themen_stehen_in_der_liste(tmp_path):
    baum(tmp_path)
    ziel = tmp_path / THEMEN / "memory_familie.md"
    ziel.write_text(ziel.read_text(encoding="utf-8").replace("status: aktiv", "status: archiviert"), encoding="utf-8")
    g, _ = aufbau(tmp_path)
    g.hub_aktualisieren()
    assert "Familie" not in themenabschnitt(hub(tmp_path))


def test_reihenfolge_ist_stabil_bei_wiederholtem_erzeugen(tmp_path):
    baum(tmp_path)
    g, _ = aufbau(tmp_path)
    g.hub_aktualisieren()
    erstes = themenabschnitt(hub(tmp_path))
    g.hub_aktualisieren()
    assert themenabschnitt(hub(tmp_path)) == erstes


# ── Kriterium 2: Bereiche des Menschen ──────────────────────────────────────────────────────────


def test_immer_wichtig_und_notizen_bleiben_beim_erzeugen_unveraendert(tmp_path):
    baum(tmp_path)
    g, _ = aufbau(tmp_path)
    g.hub_aktualisieren()
    ziel = tmp_path / HUB
    von_hand = (ziel.read_text(encoding="utf-8").replace("## Immer wichtig\n", "## Immer wichtig\n- Antworten kurz.\n")
                + "Eigene Notiz von Hand.\n")
    ziel.write_text(von_hand, encoding="utf-8")
    themen_anlegen(tmp_path, [{"op": "thema_anlegen", "titel": "Garten", "tags": [], "kurz": "Beete"}])
    assert g.hub_aktualisieren() == "ok"
    neu = hub(tmp_path)
    assert "[[memory_garten|Garten]]" in themenabschnitt(neu)
    assert neu.split("## Immer wichtig", 1)[1] == von_hand.split("## Immer wichtig", 1)[1]


def test_handaenderung_an_der_themenliste_gilt_mensch_gewinnt(tmp_path):
    baum(tmp_path)
    g, _ = aufbau(tmp_path)
    g.hub_aktualisieren()
    ziel = tmp_path / HUB
    von_hand = ziel.read_text(encoding="utf-8").replace(
        "- [[memory_familie|Familie]]", "- Meine Familie, handgemacht\n- [[memory_familie|Familie]]")
    ziel.write_text(von_hand, encoding="utf-8")
    themen_anlegen(tmp_path, [{"op": "thema_anlegen", "titel": "Garten", "tags": [], "kurz": "Beete"}])
    assert g.hub_aktualisieren() == "vorschlag"
    assert ziel.read_text(encoding="utf-8") == von_hand
    assert "hub" in vorschlaege(tmp_path) and "Garten" in vorschlaege(tmp_path)


def test_gesperrter_hub_wird_nicht_geschrieben(tmp_path):
    baum(tmp_path)
    ziel = tmp_path / HUB
    ziel.write_text("---\ntyp: hub\ngesperrt: true\n---\n# Gedächtnis\n", encoding="utf-8")
    g, _ = aufbau(tmp_path)
    assert g.hub_aktualisieren() == "vorschlag"
    assert ziel.read_text(encoding="utf-8") == "---\ntyp: hub\ngesperrt: true\n---\n# Gedächtnis\n"


# ── Kriterium 3: Bestandsdatei ──────────────────────────────────────────────────────────────────


def test_bestehende_freie_memory_md_wandert_nach_notizen_und_der_vorzustand_bleibt(tmp_path):
    alt = tmp_path / "memory" / "MEMORY.md"
    alt.parent.mkdir(parents=True)
    alt.write_text("Der Hund heißt Bello.\n- Stefan mag Espresso\n", encoding="utf-8")
    baum(tmp_path)
    g, _ = aufbau(tmp_path)
    assert g.hub_aktualisieren() == "ok"
    notizen = hub(tmp_path).split("## Notizen\n", 1)[1]
    assert "Der Hund heißt Bello." in notizen and "- Stefan mag Espresso" in notizen
    assert not alt.exists()
    kopien = list((tmp_path / "brain" / ".gk").rglob("MEMORY.md"))
    assert any("Der Hund heißt Bello." in k.read_text(encoding="utf-8") for k in kopien
               if "versionen" in k.parts and "erststand" not in k.parts)
    assert any("Bello" in k.read_text(encoding="utf-8") for k in kopien if "papierkorb" in k.parts)
    assert "Bello" in g.kontext()


# ── Kriterium 4: idempotent, über den Schreiber ─────────────────────────────────────────────────


def test_zweites_erzeugen_bei_gleichem_stand_schreibt_nichts(tmp_path):
    baum(tmp_path)
    g, uhr = aufbau(tmp_path)
    assert g.hub_aktualisieren() == "ok"
    vorher = (tmp_path / HUB).read_bytes()
    zeilen = len(journal(tmp_path))
    versionen = sorted(p.name for p in (tmp_path / "brain" / ".gk" / "versionen").iterdir())
    from datetime import timedelta
    uhr.vorspulen(timedelta(days=2))  # anderer Tag: „aktualisiert“ darf sich ohne Inhaltsänderung nicht ändern
    assert g.hub_aktualisieren() == "schon_wirksam"
    assert (tmp_path / HUB).read_bytes() == vorher
    assert len(journal(tmp_path)) == zeilen
    assert sorted(p.name for p in (tmp_path / "brain" / ".gk" / "versionen").iterdir()) == versionen


def test_hub_entsteht_ueber_den_schreiber_mit_journal(tmp_path):
    baum(tmp_path)
    g, _ = aufbau(tmp_path)
    g.hub_aktualisieren()
    assert any(z["op"] == "hub_erzeugen" and z["datei"] == HUB for z in journal(tmp_path))
    assert not list((tmp_path / "brain" / "memory").glob(".*.tmp"))


def test_der_arbeiter_aktualisiert_den_hub_nach_einem_plan(tmp_path):
    from jarvis.core.gk_auftrag import Auftragsordner
    from jarvis.core.prompt import Beitrag
    from jarvis.gk.arbeiter import Arbeiter

    uhr = SimulierteUhr(START)
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    g = Gedaechtnis(tmp_path, uhr, lambda t: "Es ging um den Cronjob.", auftraege=ordner)
    ordner.herzschlag_schreiben()
    assert g.aufraeumen([Beitrag("user", "a"), Beitrag("assistant", "b")]) is not None
    Arbeiter(tmp_path, uhr, lambda a: {"operationen": [
        {"op": "thema_anlegen", "titel": "Cronjob", "tags": [], "kurz": "Sicherung."}]}).lauf_einmal()
    assert "[[memory_cronjob|Cronjob]] – Sicherung." in themenabschnitt(hub(tmp_path))


# ── Kriterium 5: getrennte Budgets ──────────────────────────────────────────────────────────────


def test_themenliste_wird_auf_das_budget_gekuerzt_beschreibungen_zuerst_dann_die_zweite_ebene(tmp_path):
    ops = []
    for i in range(30):
        ops.append({"op": "thema_anlegen", "ref": f"r{i}", "titel": f"Bereich {i:02d}", "tags": [],
                    "kurz": "Eine ziemlich lange Beschreibung des Bereichs. " * 3})
    themen_anlegen(tmp_path, ops)
    themen_anlegen(tmp_path, [{"op": "thema_anlegen", "titel": f"Unter {i:02d}", "oberthema": f"memory_bereich-{i:02d}",
                               "tags": [], "kurz": "kurz"} for i in range(30)])
    g, _ = aufbau(tmp_path)
    g.hub_aktualisieren()
    liste = themenabschnitt(hub(tmp_path))
    assert len(liste) <= 1500
    for zeile in liste.strip().splitlines():
        assert re.fullmatch(r"(  )?- \[\[[a-z0-9_äöüß-]+\|[^\]]+\]\]( – .+)?", zeile), zeile  # ganze Zeilen
    assert "[[memory_bereich-00|Bereich 00]]" in liste  # die Bereiche selbst bleiben


def test_kleine_liste_bleibt_vollstaendig(tmp_path):
    baum(tmp_path)
    g, _ = aufbau(tmp_path)
    g.hub_aktualisieren()
    assert "Cronjob, Pakete" in themenabschnitt(hub(tmp_path))


def test_langes_profil_verdraengt_die_themenliste_nicht_und_umgekehrt(tmp_path):
    baum(tmp_path)
    g, _ = aufbau(tmp_path)
    g.hub_aktualisieren()
    profil = tmp_path / "memory" / "users" / "stefan.md"
    profil.parent.mkdir(parents=True)
    profil.write_text("PROFILANFANG\n" + "- Merkpunkt Zeile\n" * 600 + "PROFILENDE\n", encoding="utf-8")
    k = g.kontext()
    assert "[[memory_technik|Technik]]" in k and "PROFILANFANG" in k and "PROFILENDE" not in k
    assert k.count("<gedaechtnis>") == 1 and len(k) <= 4000 + 200
    profil_teil = baustein(k, "Profil")
    assert len(profil_teil) <= 1500 and "gekürzt" in profil_teil
    # umgekehrt: ein sehr langer Notizenbereich im Hub verdrängt das Profil nicht
    ziel = tmp_path / HUB
    ziel.write_text(ziel.read_text(encoding="utf-8") + "Notiz\n" * 2000, encoding="utf-8")
    profil.write_text("PROFIL KURZ\n", encoding="utf-8")
    k2 = g.kontext()
    assert "PROFIL KURZ" in k2 and "[[memory_technik|Technik]]" in k2
    assert len(baustein(k2, "Themenliste")) <= 1500


def test_viele_themen_verdraengen_immer_wichtig_und_notizen_nicht_aus_dem_prompt(tmp_path):
    g = hub_mit_vielen_themen(tmp_path, anzahl=40)
    teil = baustein(g.kontext(), "Themenliste")
    assert len(teil) <= 1500
    assert "IMMERWICHTIG Antworten kurz halten" in teil and "ALTMERKPUNKT Espresso" in teil
    assert "## Immer wichtig" in teil and "## Notizen" in teil
    verweise = [z for z in teil.splitlines() if z.startswith("- [[")]
    assert len(verweise) == 40  # alle Themen der ersten Ebene bleiben, nur die Beschreibungen schrumpfen
    for z in verweise:
        assert re.fullmatch(r"- \[\[[a-z0-9_äöüß-]+\|[^\]]+\]\]( – .+)?", z), z  # nie mitten in der Zeile


def test_zu_grosse_notizen_werden_zuletzt_am_ende_gekuerzt_die_themenliste_bleibt(tmp_path):
    g = hub_mit_vielen_themen(tmp_path, anzahl=30, notizen="ALTMERKPUNKT Anfang\n" + "Notiz Zeile\n" * 600)
    teil = baustein(g.kontext(), "Themenliste")
    assert len(teil) <= 1500
    assert len([z for z in teil.splitlines() if z.startswith("- [[")]) == 30
    assert "IMMERWICHTIG Antworten kurz halten" in teil and "ALTMERKPUNKT Anfang" in teil
    assert teil.endswith("… (gekürzt)") and "Notiz Zeile" in teil


def test_kuerze_hub_kuerzt_beschreibungen_vor_der_zweiten_ebene():
    liste = "".join(f"- [[memory_b{i}|B{i}]] – {'Beschreibung ' * 8}\n  - [[memory_b{i}_u|U{i}]] – {'klein ' * 8}\n"
                    for i in range(8))
    text = f"# Gedächtnis\n\n## Themen\n{liste}\n## Immer wichtig\n- WICHTIG\n\n## Notizen\nNOTIZ\n"
    aus = kuerze_hub(text, 1000)
    assert len(aus) <= 1000
    assert "WICHTIG" in aus and "NOTIZ" in aus
    assert aus.count("  - [[memory_b") == 8  # zweite Ebene noch vollständig, nur die Beschreibungen sind kürzer
    assert "Beschreibung Beschreibung Beschreibung Beschreibung Beschreibung Beschreibung Beschreibung Beschreibung" \
        not in aus


@pytest.mark.parametrize("budget", [40, 80, 150, 400])
def test_kuerze_haelt_das_budget_exakt_ein_auch_mit_vermerk(budget):
    text = "".join(f"- Zeile Nummer {i:04d} ENDE\n" for i in range(200))
    aus = kuerze(text, budget)
    assert len(aus) <= budget
    zeilen = aus.splitlines()
    assert zeilen[-1].endswith("gekürzt)")
    assert all(z.endswith("ENDE") for z in zeilen[:-1])


def test_kuerze_schneidet_eine_einzelne_lange_zeile_am_wortende_und_haelt_das_budget():
    aus = kuerze("wort " * 200, 100)
    assert len(aus) <= 100 and aus.endswith("… (gekürzt)") and "wor\n" not in aus
    assert all(w in ("wort", "… (gekürzt)", "(gekürzt)", "…") for w in aus.replace("\n", " ").split())
    hart = kuerze("x" * 500, 100)  # ohne Leerzeichen bleibt nur der harte Schnitt, das Budget gilt trotzdem
    assert len(hart) <= 100 and hart.endswith("… (gekürzt)")


def test_kuerze_laesst_kurzen_text_unveraendert():
    assert kuerze("  kurz  ", 50) == "kurz"


def test_summe_der_bausteine_bleibt_unter_kontext_max_zeichen(tmp_path):
    baum(tmp_path)
    g, _ = aufbau(tmp_path, kontext_max_zeichen=900)
    g.hub_aktualisieren()
    profil = tmp_path / "memory" / "users" / "stefan.md"
    profil.parent.mkdir(parents=True)
    profil.write_text("- Zeile\n" * 500, encoding="utf-8")
    ziel = tmp_path / HUB
    ziel.write_text(ziel.read_text(encoding="utf-8") + "Notiz\n" * 500, encoding="utf-8")
    k = g.kontext()
    inhalt = k.split("\n", 2)[2].rsplit("\n</gedaechtnis>", 1)[0]
    assert len(inhalt) <= 900 + 120  # Kennzeichnungen der Bausteine kommen dazu


def test_kuerzen_schneidet_nie_mitten_in_der_zeile(tmp_path):
    g, _ = aufbau(tmp_path)
    profil = tmp_path / "memory" / "users" / "stefan.md"
    profil.parent.mkdir(parents=True)
    profil.write_text("".join(f"- Zeile Nummer {i:04d} ENDE\n" for i in range(400)), encoding="utf-8")
    teil = g.kontext().split("[Profil]\n", 1)[1].rsplit("\n</gedaechtnis>", 1)[0]
    zeilen = teil.splitlines()
    assert zeilen[-1].endswith("gekürzt)")
    assert all(z.endswith("ENDE") for z in zeilen[:-1] if z)


# ── Kriterium 6: fester Teil byte-gleich, Auszug im veränderlichen Teil ─────────────────────────


def test_fester_teil_ist_bei_unveraendertem_gedaechtnis_byte_gleich(tmp_path):
    baum(tmp_path)
    g, uhr = aufbau(tmp_path)
    g.hub_aktualisieren()
    profil = tmp_path / "memory" / "users" / "stefan.md"
    profil.parent.mkdir(parents=True)
    profil.write_text("Stefan mag Espresso.\n", encoding="utf-8")
    bauer = PromptBauer(uhr)
    p1 = bauer.baue(Eingabe(aeusserung="Hallo", gedaechtnis=g.kontext())).prompt
    from datetime import timedelta
    uhr.vorspulen(timedelta(minutes=7))
    p2 = bauer.baue(Eingabe(aeusserung="Ganz was anderes", gedaechtnis=g.kontext(), modus="lang")).prompt
    assert p1.fest == p2.fest
    assert "[[memory_technik|Technik]]" in p1.fest and "Espresso" in p1.fest
    assert "[[memory_technik|Technik]]" not in p1.variabel and "Espresso" not in p1.variabel
    assert p1.variabel != p2.variabel  # Zeit und Modus stehen im veränderlichen Teil


def test_ohne_themendateien_und_ohne_hub_gibt_es_keinen_block(tmp_path):
    g, _ = aufbau(tmp_path)
    assert g.kontext() == ""


# ── TASK-122 Korrektur Z-01: Kürzen von MEMORY.md ist monoton und folgt den Abschnittsnamen ────────


def _hub_text(anzahl: int, notizen: str, titel=lambda i: f"Thema{i:02d}", wichtig: str = "- WICHTIG Kurz antworten",
              beschreibung: str = "Eine längere Beschreibung des Themas mit Einzelheiten. ") -> str:
    liste = "".join(f"- [[memory_t{i:02d}|{titel(i)}]] – {beschreibung * 2}\n" for i in range(anzahl))
    return (f"# Gedächtnis\n\n## Themen\n{liste}\n## Immer wichtig\n{wichtig}\n\n"
            f"## Notizen\n<!-- Bereich des Menschen -->\n{notizen}")


def _erste_ebene(text: str) -> list[str]:
    return [z for z in text.splitlines() if z.startswith("- [[")]


@pytest.mark.parametrize("anzahl", [30, 40])
def test_themenzahl_faellt_mit_wachsenden_notizen_nie_ab_und_nie_auf_null(anzahl):
    zahlen = []
    for groesse in range(0, 3001, 40):
        notizen = ("Notizzeile Nummer eins\n" * 200)[:groesse]
        aus = kuerze_hub(_hub_text(anzahl, notizen), 1500)
        assert len(aus) <= 1500
        assert "WICHTIG Kurz antworten" in aus
        zahlen.append(len(_erste_ebene(aus)))
    assert min(zahlen) == anzahl, zahlen  # alle Namen passen neben Kopf und Immer wichtig, also bleiben sie auch alle
    assert zahlen == sorted(zahlen, reverse=True)


def test_titel_mit_gedankenstrich_verdraengt_die_themenliste_nicht():
    notizen = "Notizzeile Nummer eins\n" * 200
    aus = kuerze_hub(_hub_text(30, notizen, titel=lambda i: f"Haus – Garten {i:02d}"), 1500)
    assert len(_erste_ebene(aus)) == 30 and len(aus) <= 1500


def test_abschnitte_werden_nach_namen_gefunden_auch_bei_vertauschter_reihenfolge_und_anderem_titel():
    liste = "".join(f"- [[memory_t{i:02d}|Thema{i:02d}]] – {'Beschreibung ' * 8}\n" for i in range(30))
    notiz = "Notizzeile\n" * 150
    text = (f"# Mein eigener Titel\n\n## Notizen\n{notiz}\n## Immer wichtig\n- WICHTIG Kurz antworten\n\n"
            f"## Themen\n{liste}")
    aus = kuerze_hub(text, 1500)
    assert len(aus) <= 1500
    assert "WICHTIG Kurz antworten" in aus and "# Mein eigener Titel" in aus
    assert len(_erste_ebene(aus)) == 30
    assert aus.index("## Notizen") < aus.index("## Immer wichtig") < aus.index("## Themen")  # Reihenfolge bleibt


def test_sehr_kleines_budget_liefert_kein_bruchstueck_des_vermerks():
    text = _hub_text(30, "Notizzeile\n" * 100)
    for budget in (0, 1, 5, 10, 14):
        aus = kuerze_hub(text, budget)
        assert len(aus) <= budget
        assert "(ge" not in aus or "(gekürzt)" in aus
    for budget in (1, 5, 10):
        aus = kuerze("x" * 500, budget)
        assert len(aus) <= budget and "(ge" not in aus


def test_lange_zeile_ohne_leerzeichen_in_immer_wichtig_wird_gekuerzt_und_nicht_verworfen():
    aus = kuerze_hub(_hub_text(30, "Notizzeile\n" * 20, wichtig="x" * 5000), 1500)
    assert len(aus) <= 1500
    assert "xxxx" in aus and len(_erste_ebene(aus)) == 30
