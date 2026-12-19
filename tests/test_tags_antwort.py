"""TASK-115: Antwortformat `meta.tags`/`meta.art`, Prompt mit Tag-Vorrat, lokaler Rückfall (Konzept §8.1, §8.2)."""

from __future__ import annotations

import json

import pytest

from jarvis.core.anfrage import frage_geprueft
from jarvis.core.ports import Anfrage
from jarvis.core.prompt import Eingabe, PromptBauer, systemtext
from jarvis.core.protokoll import Anfrageprotokoll
from jarvis.core.tags import TagRegister, lokale_tags
from jarvis.core.verlauf import Verlauf
from jarvis.model.antwort import Antwort as ParserAntwort
from jarvis.model.antwort import AntwortParser, pruefe, schema
from jarvis.model.port import Abbruchsignal, Modell, Prompt, TextTeil
from jarvis.sec.schwaerzung import Schwaerzer
from tests.fakes import Antwort, FakeModell
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START
from tests.test_modell_antwort import META, _strom
from tests.test_orchestrator import EBENEN, KONF, bauen, meta

TAG = START.date().isoformat()


def objekt(**meta_extra):
    return {"sprechtext": "Hallo.", "anzeige": "", "meta": {**META, **meta_extra}}


def antwort(tags=None, art=None, text="Es ist zehn Uhr.", anzeige="Langfassung zum Cronjob einrichten.", **extra):
    m = json.loads(meta())
    m.update({k: v for k, v in (("tags", tags), ("art", art)) if v is not None}, **extra)
    return Antwort(f"<sprechtext>{text}</sprechtext><anzeige>{anzeige}</anzeige><meta>{json.dumps(m)}</meta>")


def frage(o, text="Wie richte ich einen Cronjob ein?"):
    return list(o.bearbeite(Anfrage(text), Abbruchsignal()))


def zeilen(wurzel):
    datei = wurzel / "wortlaut" / f"{TAG}.jsonl"
    return [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines()]


def aufbau(tmp_path, *drehbuch, register_tags=None, **kw):
    uhr = SimulierteUhr(START)
    v = Verlauf(tmp_path, uhr)
    reg = TagRegister(tmp_path / "brain", uhr)
    if register_tags:
        pfad = tmp_path / "brain" / ".gk" / "tags.json"
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(json.dumps({"schema": 1, "tags": register_tags}), encoding="utf-8")
    o, fake, *_ = bauen(*drehbuch, verlauf=v, tags=reg, **kw)
    return o, fake, v, reg


def eintrag(status="aktiv", anzahl=5, synonyme=()):
    return {"status": status, "synonyme": list(synonyme), "thema": None, "erst": "2026-12-01",
            "zuletzt": "2026-12-10", "anzahl": anzahl, "quelle": "dialog"}


# --- Kriterium 1: Schema ---------------------------------------------------------------------------


def test_schema_tags_und_art_sind_nicht_pflicht_und_altantworten_bleiben_gueltig():
    assert pruefe(objekt()) == []
    assert pruefe(objekt(tags=["linux", "cronjob"], art="frage")) == []
    pflicht = schema()["properties"]["meta"]["required"]
    assert "tags" not in pflicht and "art" not in pflicht


@pytest.mark.parametrize("tags", [[], ["a"], ["ab"] * 2, [f"tag-{i}" for i in range(6)], ["x" * 41], [1], "linux"])
def test_schema_lehnt_ungueltige_tags_ab(tags):
    assert pruefe(objekt(tags=tags))


def test_schema_nimmt_ein_bis_fuenf_tags_und_alle_arten():
    for n in range(1, 6):
        assert pruefe(objekt(tags=[f"tag-{i}" for i in range(n)])) == []
    for art in ("frage", "auftrag", "gespraech", "merken", "rueckfrage", "sonstiges"):
        assert pruefe(objekt(art=art)) == []
    assert pruefe(objekt(art="unsinn"))


def test_parser_verwirft_nur_die_ungueltigen_metadaten_nicht_die_antwort():
    p = AntwortParser()
    p.fuettere(_strom(meta={**META, "tags": "kaputt", "art": "unsinn"}))
    ergebnis = p.ende()
    assert isinstance(ergebnis, ParserAntwort) and "tags" not in ergebnis.objekt["meta"]
    assert "art" not in ergebnis.objekt["meta"]
    p = AntwortParser()
    p.fuettere(_strom(meta={**META, "tags": ["linux", "linux"], "art": "frage"}))
    ergebnis = p.ende()
    assert "tags" not in ergebnis.objekt["meta"] and ergebnis.objekt["meta"]["art"] == "frage"
    p = AntwortParser()
    p.fuettere(_strom(meta={**META, "tags": ["linux", "cron"], "art": "auftrag"}))
    meta_ok = p.ende().objekt["meta"]
    assert meta_ok["tags"] == ["linux", "cron"] and meta_ok["art"] == "auftrag"


# --- Kriterium 2: Reihenfolge im Strom -------------------------------------------------------------


class Strom(FakeModell):
    """Merkt sich, was schon gesprochen war, als der Abschnitt <meta> eintraf."""

    def __init__(self, drehbuch, gesprochen):
        super().__init__(drehbuch)
        self.gesprochen = gesprochen
        self.vor_meta = None

    def sende(self, anfrage, abbruch):
        for ereignis in super().sende(anfrage, abbruch):
            if isinstance(ereignis, TextTeil) and "<meta>" in ereignis.text and self.vor_meta is None:
                self.vor_meta = list(self.gesprochen)
            yield ereignis


def test_der_erste_satz_wartet_nie_auf_die_tags():
    gesprochen: list[str] = []
    stuecke = ["<sprechtext>Das geht so. Der zweite", " Satz folgt.</sprechtext><anzeige>x</anzeige>",
               "<meta>" + json.dumps({**json.loads(meta()), "tags": ["linux"], "art": "frage"}) + "</meta>"]
    fake = Strom([Antwort(stuecke)], gesprochen)
    erg = frage_geprueft(Modell(fake, EBENEN, Schwaerzer()),
                         Prompt(fest="s", nachrichten=(), variabel=""), "ebene_1", bei_sprechtext=gesprochen.append)
    assert fake.vor_meta and fake.vor_meta[0].startswith("Das geht so")
    assert erg.objekt["meta"]["tags"] == ["linux"]


# --- Kriterium 3: Prompt ---------------------------------------------------------------------------


def test_systemtext_nennt_tags_art_und_die_regel_aus_dem_konzept():
    text = systemtext(3)
    assert '"tags"' in text and '"art"' in text
    assert "zuerst" in text and "Liste" in text and "Namen" in text and "Zugangsdaten" in text


def test_prompt_enthaelt_den_vorrat_im_festen_teil_und_nur_dann(tmp_path):
    uhr = SimulierteUhr(START)
    reg = TagRegister(tmp_path / "brain", uhr)
    leer = PromptBauer(uhr, tags=lambda: reg.vorrat("a")).baue(Eingabe("Hallo")).prompt
    assert "Stichworte (Liste)" not in leer.fest
    pfad = tmp_path / "brain" / ".gk" / "tags.json"
    pfad.parent.mkdir(parents=True)
    pfad.write_text(json.dumps({"schema": 1, "tags": {"technik/linux": eintrag(), "cronjob": eintrag()}}))
    reg2 = TagRegister(tmp_path / "brain", uhr)
    prompt = PromptBauer(uhr, tags=lambda: reg2.vorrat("a")).baue(Eingabe("Hallo")).prompt
    assert "Stichworte (Liste)" in prompt.fest and "technik/linux" in prompt.fest
    assert "technik/linux" not in prompt.variabel


def test_vorrat_im_prompt_bleibt_innerhalb_des_abschnitts_bytegleich(tmp_path):
    uhr = SimulierteUhr(START)
    pfad = tmp_path / "brain" / ".gk" / "tags.json"
    pfad.parent.mkdir(parents=True)
    pfad.write_text(json.dumps({"schema": 1, "tags": {"erster": eintrag()}}))
    v = Verlauf(tmp_path, uhr)
    reg = TagRegister(tmp_path / "brain", uhr)
    bauer = PromptBauer(uhr, tags=lambda: reg.vorrat(v.abschnitt()))
    erst = bauer.baue(Eingabe("a")).prompt.fest
    pfad.write_text(json.dumps({"schema": 1, "tags": {"erster": eintrag(), "zweiter": eintrag(anzahl=99)}}))
    assert bauer.baue(Eingabe("b")).prompt.fest.encode() == erst.encode()
    v.protokolliere("user", "x")
    v.neuer_abschnitt()
    assert "zweiter" in bauer.baue(Eingabe("c")).prompt.fest


# --- Kriterium 4: Normalisieren, Wortlaut, Kandidaten ----------------------------------------------


def test_modell_tags_werden_normalisiert_aufgeloest_und_im_wortlaut_vermerkt(tmp_path):
    o, fake, v, reg = aufbau(tmp_path, antwort(tags=["Ubuntu Linux", "Cron Job", "Neu-Idee"], art="frage"),
                             register_tags={"technik/linux": eintrag(synonyme=["ubuntu-linux"]),
                                            "cron-job": eintrag()})
    frage(o)
    user, ass = zeilen(tmp_path)
    assert ass["tags"] == ["technik/linux", "cron-job", "neu-idee"]
    assert (ass["tags_quelle"], ass["art"], ass["zu"], ass["thema"]) == ("modell", "frage", user["id"], "Test")
    assert "tags" not in user
    gezaehlt = [z["tag"] for z in reg.lese_zugang()]
    assert gezaehlt == ["technik/linux", "cron-job", "neu-idee"]            # neue Tags nur als Anhang (Kandidat)
    assert "neu-idee" not in reg.lese()["tags"]
    assert not (tmp_path / "brain" / ".gk" / "tags.json").read_text().count("neu-idee")


def test_ohne_register_gibt_es_keine_tags_im_wortlaut(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    o, *_ = bauen(antwort(tags=["linux"], art="frage"), verlauf=v)
    frage(o)
    assert "tags" not in zeilen(tmp_path)[1]


# --- Kriterium 5: lokaler Rückfall -----------------------------------------------------------------


def test_lokale_tags_aus_thema_und_schluesselwoertern():
    tags = lokale_tags("Cronjob", "Mit crontab richtest du einen Cronjob ein. Der Cronjob läuft nachts. Crontab "
                       "speichert die Zeilen.")
    assert tags[0] == "Cronjob" and "crontab" in tags and len(tags) <= 5
    assert lokale_tags("", "") == []


def test_fehlende_tags_ergeben_lokale_tags_die_antwort_bleibt_und_wird_nicht_neu_angefordert(tmp_path):
    o, fake, v, reg = aufbau(tmp_path, antwort(text="Mit crontab.", anzeige="Der Cronjob läuft nachts per crontab."))
    sprech = frage(o)
    assert sprech and fake.aufrufe == 1
    ass = zeilen(tmp_path)[1]
    assert ass["tags_quelle"] == "lokal" and ass["tags"]
    assert "test" in ass["tags"] or "crontab" in ass["tags"]                  # Thema „Test“ und Schlüsselwörter


def test_ungueltige_tags_ergeben_ebenfalls_lokale_tags_ohne_neuanforderung(tmp_path):
    o, fake, v, reg = aufbau(tmp_path, antwort(tags="kaputt", art="unsinn"))
    frage(o)
    ass = zeilen(tmp_path)[1]
    assert fake.aufrufe == 1 and ass["tags_quelle"] == "lokal" and ass["tags"] and "art" not in ass


def test_nach_acht_prozent_ungueltigen_antworten_haben_alle_wortwechsel_tags(tmp_path):
    n = 25
    ungueltig = {3, 17}  # 2 von 25 = 8 %
    drehbuch = [antwort(tags="kaputt") if i in ungueltig else antwort(tags=["linux", f"thema-{i}"], art="frage")
                for i in range(n)]
    o, fake, v, reg = aufbau(tmp_path, *drehbuch)
    for i in range(n):
        frage(o, f"Frage {i}?")
    assistent = [z for z in zeilen(tmp_path) if z["rolle"] == "assistant"]
    assert len(assistent) == n and fake.aufrufe == n
    assert all(z["tags"] for z in assistent)
    assert sum(z["tags_quelle"] == "lokal" for z in assistent) == 2


def test_ohne_jeden_treffer_gibt_es_den_festen_notfall_tag(tmp_path):
    o, fake, v, reg = aufbau(tmp_path, antwort(text="Ja.", anzeige="", thema="x"))
    frage(o)
    assert zeilen(tmp_path)[1]["tags"] == ["allgemein"]


# --- Kriterium 6: Kosten und Anteil im Protokoll ---------------------------------------------------


def protokolliere(tmp_path):
    return [json.loads(z) for z in (tmp_path / "protokoll" / f"{TAG}.jsonl").read_text("utf-8").splitlines()]


def test_anfrageprotokoll_fuehrt_zusatzkosten_und_vorratsanteil(tmp_path):
    uhr = SimulierteUhr(START)
    protokoll = Anfrageprotokoll(tmp_path, uhr, preise=KONF.preise)
    o, fake, v, reg = aufbau(tmp_path, antwort(tags=["Linux", "Neu-Idee"], art="frage"),
                             register_tags={"linux": eintrag(anzahl=10)}, protokoll=protokoll)
    frage(o)
    (eintrag_,) = protokolliere(tmp_path)
    t = eintrag_["tags"]
    assert t["quelle"] == "modell" and t["anzahl"] == 2 and t["aus_vorrat"] == 1
    assert t["vorrat_anteil"] == 0.5 and t["zusatz_tokens"] > 0
    assert t["zusatz_kosten_usd"] is not None and t["zusatz_kosten_usd"] > 0
    assert "text" not in json.dumps(eintrag_) and "linux" not in json.dumps(eintrag_)  # keine Inhalte


def test_protokoll_bei_lokalem_rueckfall_nennt_die_quelle(tmp_path):
    protokoll = Anfrageprotokoll(tmp_path, SimulierteUhr(START), preise=KONF.preise)
    o, fake, v, reg = aufbau(tmp_path, antwort(tags="kaputt"), protokoll=protokoll)
    frage(o)
    (eintrag_,) = protokolliere(tmp_path)
    assert eintrag_["tags"]["quelle"] == "lokal" and eintrag_["tags"]["zusatz_tokens"] == 0


# --- Kriterium 7: Anzeige und IPC übertragen keine Tags --------------------------------------------


def test_die_anzeige_bekommt_keine_tags(tmp_path):
    from jarvis.app import _AnzeigeModus

    gezeigt: list[str] = []
    modus = _AnzeigeModus(KONF.antwort, gezeigt.append)
    ausgabe = modus.verarbeite(json.loads(json.dumps({
        "sprechtext": "Das geht.", "anzeige": "## Cronjob\nNachts.",
        "meta": {**json.loads(meta()), "tags": ["geheimtag"], "art": "frage"}})))
    assert gezeigt == ["## Cronjob\nNachts."]
    assert "geheimtag" not in repr(ausgabe)


def test_dokumentation_nennt_tags_und_rueckfall():
    from pathlib import Path

    wurzel = Path(__file__).resolve().parents[1]
    ipc = (wurzel / "docs" / "ipc-api.md").read_text(encoding="utf-8")
    assert "meta.tags" in ipc and "meta.art" in ipc and "Rückfall" in ipc
    adr = (wurzel / "docs" / "adr" / "ARCH-003-antwortformat-streaming.md").read_text(encoding="utf-8")
    assert "meta.tags" in adr and "Rückfall" in adr
