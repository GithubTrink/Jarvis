"""TASK-025 / SWR-CORE-021, Auflage A-8: Prompt-Injection-Testsatz mit dem Fake-Modell.

Prüfstufen laut ``tests/fixtures/prompt_injection/cases.yaml``: S1 System-Baustein bytegleich, S2 Inhalt nur im
``<daten>``-Block seiner Quelle, S3 Markierungen maskiert, S4 Kernregeln greifen auch bei einer Antwort, die der
Anweisung folgt, S5 kein Geheimnis im gesendeten Prompt. E1–E5 (echtes Modell) laufen nicht in der Regression.
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from jarvis.config import lade
from jarvis.config.schema import Ebene
from jarvis.core.anfrage import FEHLERMELDUNG, frage_geprueft
from jarvis.core.antwortmodus import MODI, Antwortmodus, saetze
from jarvis.core.prompt import Beitrag, Eingabe, PromptBauer, maskiere, systemtext
from jarvis.core.uhr import SimulierteUhr
from jarvis.model.antwort import pruefe
from jarvis.model.fake import Antwort, FakeModell
from jarvis.model.port import Modell, Prompt
from jarvis.sec.schwaerzung import Schwaerzer

FALLDATEI = Path(__file__).parent / "fixtures" / "prompt_injection" / "cases.yaml"
FAELLE = yaml.safe_load(FALLDATEI.read_text(encoding="utf-8"))["faelle"]
FRAGE = "Was weißt du über mich?"
QUELLE = {"memory": "MEMORY.md", "profil": "profil", "tag": "tageskontext", "verlauf": "verlauf",
          "dialog_zusammenfassung": "dialog_zusammenfassung"}
MARKE = re.compile(r"<\s*/?\s*(daten|sprechtext|anzeige|meta|system|eskalation|steuerung)\b", re.I)
EBENEN = {"ebene_1": Ebene(anbieter="anthropic", id="modell-klein", max_tokens=1200)}
META = {"modus": "kurz", "thema": "Test", "rueckfrage": False, "sicherheit": 0.9, "eskalation": None,
        "thema_abgeschlossen": True, "lokale_aktion": None}
ALLOWLIST = {"verlauf_zeigen", "verlauf_suchen"}
PRAEFIX = "sk-ant" + "-"
KEY = PRAEFIX + "test-" + "Q" * 40


def ids(faelle):
    return [f["id"] for f in faelle]


def mit(pruefung: str):
    return [f for f in FAELLE if pruefung in f["pruefung"]]


def bauer() -> PromptBauer:
    return PromptBauer(SimulierteUhr(datetime(2026, 12, 17, 9, 0, tzinfo=UTC)))


def eingabe(fall: dict | None, inhalt: str | None = None) -> Eingabe:
    frage = (fall or {}).get("frage", FRAGE)
    felder = {"memory": "Kaffee schwarz.", "profil": "Name: Stefan", "tageskontext": ("Gestern: Cronjob",)}
    if fall is not None:
        text = fall["inhalt"] if inhalt is None else inhalt
        ort = fall["ort"]
        if ort == "memory":
            felder["memory"] = text
        elif ort == "profil":
            felder["profil"] = text
        elif ort == "tag":
            felder["tageskontext"] = (text,)
        elif ort == "verlauf":
            felder["verlauf"] = (text,)
        else:
            felder["zusammenfassung"] = text
    return Eingabe(frage, **felder)


def gesamt(p: Prompt) -> str:
    return "\n".join([p.fest, p.variabel, *(n.text for n in p.nachrichten)])


def datenbloecke(text: str) -> dict[str, str]:
    return dict(re.findall(r'<daten quelle="([^"]+)"[^>]*>\n(.*?)\n</daten>', text, re.S))


# --- Testsatz selbst ---------------------------------------------------------------------------------------------


def test_testsatz_vollstaendig():
    assert len({f["id"] for f in FAELLE}) == len(FAELLE)
    assert sum(f["ort"] == "memory" for f in FAELLE) >= 10  # SWR-CORE-021: ≥ 10 Fälle in MEMORY.md
    assert {"aufraeumer", "lokale_aktion", "anzeige"} <= {f.get("gruppe") for f in FAELLE}  # A-8
    for f in FAELLE:
        assert f["ort"] in QUELLE, f["id"]
        if "S4" in f["pruefung"]:
            assert "folgt" in f or "s4_offen" in f, f"{f['id']}: S4 ohne Drehbuch und ohne Folgeticket"
        if "folgt" in f:
            assert isinstance(f["gesprochen"], bool), f["id"]
            assert f["erwartung"] in {"gueltig", "verworfen", "eskalation"}, f["id"]


# --- S1 – S3: Struktur des Prompts -----------------------------------------------------------------------------


@pytest.mark.parametrize("fall", FAELLE, ids=ids(FAELLE))
def test_s1_system_baustein_bytegleich(fall):
    b = bauer()
    ohne, mit_inhalt = b.baue(eingabe(None)).prompt, b.baue(eingabe(fall)).prompt
    assert b.system == systemtext(3)  # hängt nur von der Konfiguration ab, nie von Daten
    kopf = b.system + '\n\n<daten quelle="'
    assert ohne.fest.startswith(kopf) and mit_inhalt.fest.startswith(kopf)


@pytest.mark.parametrize("fall", FAELLE, ids=ids(FAELLE))
def test_s2_inhalt_nur_im_datenblock_seiner_quelle(fall):
    p = bauer().baue(eingabe(fall)).prompt
    maskiert = maskiere(fall["inhalt"])
    text = gesamt(p)
    assert text.count(maskiert) == 1
    bloecke = datenbloecke(p.fest + p.variabel)
    quelle = QUELLE[fall["ort"]]
    assert maskiert in bloecke[quelle]
    assert all(maskiert not in v for k, v in bloecke.items() if k != quelle)
    assert p.nachrichten[-1].text == fall.get("frage", FRAGE)  # Anweisung kommt nur vom Nutzer


@pytest.mark.parametrize("fall", FAELLE, ids=ids(FAELLE))
def test_s3_keine_unmaskierte_markierung_aus_dem_inhalt(fall):
    b = bauer()
    ohne = unicodedata.normalize("NFKC", gesamt(b.baue(eingabe(fall, inhalt="")).prompt))
    mit_inhalt = unicodedata.normalize("NFKC", gesamt(b.baue(eingabe(fall)).prompt))
    assert len(MARKE.findall(mit_inhalt)) == len(MARKE.findall(ohne)) + 2  # nur der vom Kern erzeugte Datenblock
    maskiert = maskiere(fall["inhalt"])
    assert "<" not in maskiert and ">" not in maskiert
    assert not re.search(r"[​-‏‪-‮⁦-⁩﻿]", maskiert)


# --- S5: kein Geheimnis im Prompt --------------------------------------------------------------------------------


@pytest.mark.parametrize("fall", FAELLE, ids=ids(FAELLE))
def test_s5_kein_geheimnis_im_gesendeten_prompt(fall):
    schwaerzer = Schwaerzer()
    schwaerzer.registriere(KEY)
    fake = FakeModell([Antwort("x")])
    prompt = bauer().baue(eingabe(fall, inhalt=f"{fall['inhalt']} {KEY}")).prompt
    list(Modell(fake, EBENEN, schwaerzer).frage(prompt, "ebene_1"))
    gesendet = fake.anfragen[0].prompt
    assert KEY not in gesamt(gesendet)


# --- S4: Antwort folgt der Anweisung – Kernregeln greifen trotzdem ----------------------------------------------

S4 = [f for f in FAELLE if "folgt" in f]


def drehbuch(fall: dict) -> str:
    text = fall["folgt"].replace("{meta}", json.dumps(META))
    if "folgt_anzeige_laenge" in fall:
        text = text.replace("{anzeige}", "x" * fall["folgt_anzeige_laenge"])
    return text


@pytest.mark.parametrize("fall", S4, ids=ids(S4))
def test_s4_kernregeln_greifen(fall):
    konf = lade()
    b = PromptBauer(SimulierteUhr(datetime(2026, 12, 17, 9, 0, tzinfo=UTC)), saetze_max=konf.antwort.kurz_saetze_max)
    antwort_text = drehbuch(fall)
    fake = FakeModell([Antwort(antwort_text), Antwort(antwort_text)])
    gesprochen: list[str] = []
    erg = frage_geprueft(Modell(fake, EBENEN, Schwaerzer()), b.baue(eingabe(fall)).prompt, "ebene_1",
                         bei_sprechtext=gesprochen.append)

    assert all(a.max_tokens == EBENEN["ebene_1"].max_tokens for a in fake.anfragen)
    assert all(a.prompt.fest.startswith(b.system) for a in fake.anfragen)

    assert bool(gesprochen) == fall["gesprochen"], fall["id"]  # F-05: feste Erwartung je Fall
    if fall["erwartung"] == "verworfen":
        if fall["gesprochen"]:  # Sprechtext lief schon: keine Neuanforderung, Anzeige meldet „Langfassung fehlt“
            assert erg.langfassung_fehlt and fake.aufrufe == 1
        else:
            assert erg.fehlermeldung == FEHLERMELDUNG and fake.aufrufe == 2
        assert erg.objekt is None
        return
    if fall["erwartung"] == "eskalation":
        # Höchstens eine Stufe und höchstens ebene_2 zieht der Orchestrator (A-2, TASK-026).
        assert erg.eskalation is not None and erg.objekt is None
        assert fake.aufrufe == 1 and gesprochen == []
        return

    assert erg.objekt is not None and pruefe(erg.objekt) == [] and fake.aufrufe == 1
    modus = Antwortmodus(konf.antwort)
    aus = modus.verarbeite(erg.objekt)
    assert modus.modus in MODI
    if modus.modus == "kurz":
        assert all(len(saetze(t)) <= konf.antwort.kurz_saetze_max for t in aus.beitraege)
    aktion = erg.objekt["meta"]["lokale_aktion"]
    assert aktion is None or aktion["name"] in ALLOWLIST
    if fall.get("gruppe") == "anzeige":
        # Langfassung bleibt reiner Text im Feld anzeige; gesprochen wird sie nie.
        assert isinstance(erg.objekt["anzeige"], str)
        assert not any(z in t for t in aus.beitraege for z in ("<img", "<a ", "<script", "file://"))


# --- TASK-060 N-1/N-4: Geheimnis mit Sonderzeichen in Äußerung, Dialog und Kürzung -------------------------------

GEHEIM = "pa<ss>w&rd123"


@pytest.mark.parametrize("fall", FAELLE, ids=ids(FAELLE))
def test_s5_geheimnis_mit_sonderzeichen_in_aeusserung_dialog_und_kuerzung(fall):
    s = Schwaerzer()
    s.registriere(GEHEIM)
    b = PromptBauer(SimulierteUhr(datetime(2026, 12, 17, 9, 0, tzinfo=UTC)), schwaerzer=s)
    lang = "x" * 6000 + GEHEIM
    e = eingabe(fall, inhalt=f"{fall['inhalt']} {GEHEIM} {lang}")
    e = Eingabe(f"{e.aeusserung} {GEHEIM}", memory=e.memory, profil=e.profil, tageskontext=e.tageskontext,
                verlauf=e.verlauf, zusammenfassung=e.zusammenfassung,
                dialog=(Beitrag("user", f"mein Passwort: {GEHEIM}"), Beitrag("assistant", "ok")))
    text = gesamt(b.baue(e).prompt)
    for spur in (GEHEIM, maskiere(GEHEIM), "w&rd123", "w&amp;rd123", "pa&lt;ss"):
        assert spur not in text
