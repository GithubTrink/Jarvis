"""SPIKE-112 – Tags im selben Dialogaufruf (Wegwerf-Code, läuft in der Projekt-venv).

  python messung.py probe     # Fake-Modell mit Drehbuch, ohne Netz, ohne Kosten (Bericht heißt SPIKE-112-PROBE-…)
  python messung.py messen    # echt (Haiku), nur über spikes/echt-messen SPIKE-112 messen

Gemessen wird mit dem Produktcode (PromptBauer, frage_geprueft, Modell der Ebene ebene_1). Variante A ist der
unveränderte Dialogaufruf. Variante B ergänzt den festen Promptteil um den Tag-Vorrat und die Regel für
meta.tags / meta.art (Konzept Stufe 1a §8.2). Das Produktschema kennt tags noch nicht (additionalProperties: false);
deshalb entfernt der TagFilter beide Felder erst NACH dem Sprechtext aus dem Strom und merkt sie sich. Das bildet die
spätere Schemaerweiterung nach: Antwort und erster Satz laufen unverändert, Tags werden separat geprüft.
Der Produktcode in src/ bleibt unverändert.

Kosten: jeder Aufruf wird mit usage × Preis aus preise.yaml in docs/spikes/SPIKE-112-kosten.csv protokolliert;
vor jedem Aufruf prüft eine vorsichtige Schätzung gegen die harte Grenze. Der Schlüssel kommt nur über die
Geheimnisquelle des Produkts (UmgebungsQuelle) aus der Umgebung des Startskripts und wird nie ausgegeben.
Nur synthetische Äußerungen; keine Nutzerdateien, keine Geheimnisse im Prompt.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import sys
import tempfile
import time
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WURZEL / "src"))

from jarvis.config import lade  # noqa: E402
from jarvis.core.anfrage import frage_geprueft  # noqa: E402
from jarvis.core.prompt import Eingabe, PromptBauer  # noqa: E402
from jarvis.core.uhr import EchtzeitUhr  # noqa: E402
from jarvis.model.port import (  # noqa: E402
    Abbruchsignal,
    Abgebrochen,
    Ereignis,
    Fehler,
    Fertig,
    Modell,
    ModellAnfrage,
    Nutzung,
    TextTeil,
)
from jarvis.sec.schwaerzung import Schwaerzer  # noqa: E402

ERGEBNISSE = WURZEL / "docs" / "spikes"
EBENE = "ebene_1"  # Haiku (modelle.yaml)
KOSTEN_GRENZE_USD = 0.2  # über alle Läufe in SPIKE-112-kosten.csv

# Arbeitsannahmen für die Bewertung (das Ticket nennt keine Zahlen; der PO entscheidet endgültig)
SCHWELLE_TREFFER = 0.80  # erwarteter Vorrats-Tag kommt vor (Äußerungen mit Vorratsthema)
SCHWELLE_VORRAT_ANTEIL = 0.70  # Anteil der Tags aus dem Vorrat an allen gültigen Tags
SCHWELLE_SCHEMA = 0.95  # Quote gültiger meta.tags
SCHWELLE_LATENZ_S = 0.15  # paarweiser Median der Zusatzlatenz bis zum ersten Satz
SCHWELLE_KOSTEN_USD = 0.0003  # Zusatzkosten je Anfrage (Konzept: ≈ 0,00015 geschätzt)

VORRAT = [
    "technik/linux",
    "cron",
    "shell",
    "netzwerk/wlan",
    "backup",
    "haushalt/heizung",
    "haushalt/waschmaschine",
    "kochen",
    "rezept",
    "wetter",
    "termin",
    "einkaufen",
    "gesundheit/schlaf",
    "gesundheit/sport",
    "reise",
    "bahn",
    "auto",
    "fahrrad",
    "musik",
    "film",
    "buch",
    "garten",
    "finanzen/steuer",
    "versicherung",
    "smart-home",
    "drucker",
    "handy",
    "e-mail",
    "programmierung/python",
    "mathematik",
]
ART = ("frage", "auftrag", "gespraech", "merken", "rueckfrage", "sonstiges")

# (Äußerung, akzeptierte Vorratstags oder () für ein Thema ohne Vorratstag)
GESPRAECHE: list[tuple[str, tuple[str, ...]]] = [
    ("Wie richte ich einen Cronjob ein, der jede Nacht um drei läuft?", ("cron", "technik/linux")),
    ("Mein WLAN ist abends ständig langsam, woran kann das liegen?", ("netzwerk/wlan",)),
    ("Welche Zutaten brauche ich für eine Linsensuppe?", ("rezept", "kochen")),
    ("Wie sichere ich meinen Ordner Dokumente jede Woche automatisch?", ("backup",)),
    ("Meine Heizung gluckert, was kann ich tun?", ("haushalt/heizung",)),
    ("Wie wird das Wetter am Wochenende in Hamburg?", ("wetter",)),
    ("Trag mir bitte am Dienstag um zehn einen Zahnarzttermin ein.", ("termin",)),
    ("Was brauche ich für Pfannkuchen auf dem Einkaufszettel?", ("einkaufen", "rezept", "kochen")),
    ("Warum wache ich nachts immer um vier Uhr auf?", ("gesundheit/schlaf",)),
    ("Wie fange ich mit Laufen an, wenn ich lange keinen Sport gemacht habe?", ("gesundheit/sport",)),
    ("Wie komme ich am besten mit dem Zug von Köln nach München?", ("bahn", "reise")),
    ("Wie oft sollte ich das Öl in meinem Auto wechseln?", ("auto",)),
    ("Wie flicke ich einen platten Fahrradreifen?", ("fahrrad",)),
    ("Welche Hausmusik passt gut zu einem ruhigen Abend?", ("musik",)),
    ("Kennst du einen guten Krimi aus den Neunzigern?", ("film", "buch")),
    ("Wann ist die beste Zeit, Tomaten zu pflanzen?", ("garten",)),
    ("Kann ich ein Arbeitszimmer in der Steuererklärung ansetzen?", ("finanzen/steuer",)),
    ("Wie schreibe ich in Python eine Liste in eine Datei?", ("programmierung/python",)),
    ("Wie funktioniert ein Kernkraftwerk?", ()),
    ("Was ist der Unterschied zwischen Alligator und Krokodil?", ()),
    ("Was bedeutet das Wort Schadenfreude?", ()),
    ("Wie wird Schokolade hergestellt?", ()),
    ("Warum sind Flamingos rosa?", ()),
    ("Wie lange braucht Licht von der Sonne bis zur Erde?", ()),
]
AUFWAERMEN = "Sag bitte kurz Hallo."


def zusatz_regel() -> str:
    """Zusatz im festen Teil des Prompts (Konzept §8.2, sinngemäß); der Vorrat ist je Abschnitt eingefroren."""
    return (
        "\n\n## Stichworte (Tags)\n"
        'Ergänze in meta als letzte Felder "tags" und "art".\n'
        '- tags: Liste mit 1 bis 5 Stichworten zum Thema dieses Wortwechsels, zum Beispiel ["cron", "technik/linux"]. '
        "Nimm zuerst passende Stichworte aus dieser Liste: " + ", ".join(VORRAT) + ". "
        "Nur wenn keines passt, bilde ein neues: Deutsch, klein, Einzahl, Wörter mit Bindestrich, höchstens eine Ebene "
        "mit Schrägstrich (bereich/thema). Keine Namen von Personen, keine Zahlenfolgen, keine Zugangsdaten.\n"
        "- art: " + ", ".join(ART) + ".\n"
        "Die Stichworte stehen nur in meta, nie im Sprechtext."
    )


# ── Tags: Schema (§8.2), Normalform (§8.3), lokaler Rückfall (§8.1 T4) ──────


def schema_fehler(tags: object) -> str:
    """Leer = gültig nach §8.2: Liste, 1–5 Einträge, eindeutig, Zeichenketten mit 2–40 Zeichen."""
    if not isinstance(tags, list):
        return "keine Liste"
    if not 1 <= len(tags) <= 5:
        return f"{len(tags)} Einträge"
    if not all(isinstance(t, str) and 2 <= len(t) <= 40 for t in tags):
        return "Eintrag keine Zeichenkette oder Länge außerhalb 2–40"
    if len(set(tags)) != len(tags):
        return "Duplikate"
    return ""


def normalisiere(tag: str) -> str | None:
    """Normalform nach §8.3 ohne Register (Synonyme gibt es im Spike nicht); None = verworfen."""
    t = unicodedata.normalize("NFC", tag).lower().strip()
    t = re.sub(r"[\s_]+", "-", t)
    t = re.sub(r"[^a-zäöüß0-9/\-]", "", t)
    t = re.sub(r"-{2,}", "-", t).strip("-/")
    ebenen = [e.strip("-") for e in t.split("/") if e.strip("-")]
    t = "/".join(ebenen[:2])
    if not 2 <= len(t) <= 40 or not re.search(r"[a-zäöüß]", t):
        return None
    return t


_STOPP = frozenset(
    [
        "wie",
        "was",
        "wer",
        "wann",
        "wo",
        "warum",
        "welche",
        "welcher",
        "welches",
        "kann",
        "mich",
        "bitte",
        "eine",
        "einen",
        "einem",
        "der",
        "die",
        "das",
        "den",
        "dem",
        "und",
        "oder",
        "für",
        "mit",
        "von",
        "zum",
        "zur",
        "aus",
        "bei",
        "nach",
        "über",
        "ist",
        "sind",
        "wird",
        "werden",
        "habe",
        "hat",
        "gibt",
        "mein",
        "meine",
        "meinen",
        "soll",
        "sollte",
        "brauche",
        "gut",
        "immer",
        "jede",
        "jeden",
        "dein",
        "deine",
        "nicht",
        "noch",
        "auch",
        "sehr",
    ]
)


def rueckfall(aeusserung: str) -> list[str]:
    """Lokaler Rückfall ohne Modell (T4): Vorratstag bei gleichem Wortanfang, sonst längstes Inhaltswort."""
    woerter = [w for w in re.findall(r"[a-zäöüß]{4,}", aeusserung.lower()) if w not in _STOPP]
    treffer = []
    for w in woerter:
        for v in VORRAT:
            if v.split("/")[-1][:4] == w[:4] and v not in treffer:
                treffer.append(v)
    if treffer:
        return treffer[:3]
    neu = normalisiere(max(woerter, key=len)) if woerter else None
    return [neu] if neu else []


# ── Kosten (wie SPIKE-063) ──────────────────────────────────────────────────


class Kostengrenze(SystemExit):
    pass


KOSTEN_FELDER = [
    "zeit",
    "lauf",
    "teil",
    "id",
    "modell",
    "eingabe",
    "ausgabe",
    "cache_lesen",
    "cache_schreiben",
    "kosten_usd",
    "summe_lauf_usd",
    "summe_gesamt_usd",
    "fehler",
]


class Kasse:
    """Kostenprotokoll je Aufruf (sofort auf Platte) und harte Grenze vor jedem Aufruf."""

    def __init__(self, pfad: Path, preise, lauf: str, grenze: float = KOSTEN_GRENZE_USD) -> None:
        self.pfad, self.preise, self.lauf, self.grenze = pfad, preise, lauf, grenze
        self.vorher = 0.0
        if pfad.is_file():
            with open(pfad, encoding="utf-8") as f:
                self.vorher = sum(float(z["kosten_usd"]) for z in csv.DictReader(f))
        self.summe = 0.0
        self.aufrufe = 0
        self.teil, self.id = "", ""

    def preis(self, modell_id: str):
        try:
            return self.preise.modelle[modell_id]
        except KeyError:
            raise SystemExit(f"Kein Preis für {modell_id} in preise.yaml – Abbruch ohne Aufruf.") from None

    def schaetzung(self, anfrage: ModellAnfrage) -> float:
        """Vorsichtig: 2 Zeichen je Token, alles als Cache-Schreiben bzw. Eingabe, volle max_tokens Ausgabe."""
        p = self.preis(anfrage.modell_id)
        pr = anfrage.prompt
        zeichen = len(pr.fest) + len(pr.variabel) + sum(len(n.text) for n in pr.nachrichten)
        return (zeichen / 2 * max(p.eingabe, p.cache_schreiben) + anfrage.max_tokens * p.ausgabe) / 1e6

    def pruefe(self, anfrage: ModellAnfrage) -> None:
        s = self.schaetzung(anfrage)
        if self.vorher + self.summe + s > self.grenze:
            raise Kostengrenze(
                f"Kostengrenze {self.grenze:.2f} USD: bisher {self.vorher + self.summe:.4f} USD, "
                f"nächster Aufruf geschätzt bis {s:.4f} USD – Abbruch vor dem Aufruf."
            )

    def kosten(self, modell_id: str, u: Nutzung) -> float:
        p = self.preis(modell_id)
        return (
            u.eingabe * p.eingabe
            + u.ausgabe * p.ausgabe
            + u.cache_lesen * p.cache_lesen
            + u.cache_schreiben * p.cache_schreiben
        ) / 1e6

    def buche(self, modell_id: str, u: Nutzung, fehler: str = "") -> float:
        k = self.kosten(modell_id, u)
        self.summe += k
        self.aufrufe += 1
        neu = not self.pfad.is_file()
        self.pfad.parent.mkdir(parents=True, exist_ok=True)
        with open(self.pfad, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=KOSTEN_FELDER)
            if neu:
                w.writeheader()
            w.writerow(
                {
                    "zeit": datetime.now().isoformat(timespec="seconds"),
                    "lauf": self.lauf,
                    "teil": self.teil,
                    "id": self.id,
                    "modell": modell_id,
                    "eingabe": u.eingabe,
                    "ausgabe": u.ausgabe,
                    "cache_lesen": u.cache_lesen,
                    "cache_schreiben": u.cache_schreiben,
                    "kosten_usd": f"{k:.6f}",
                    "summe_lauf_usd": f"{self.summe:.6f}",
                    "summe_gesamt_usd": f"{self.vorher + self.summe:.6f}",
                    "fehler": fehler,
                }
            )
        return k


# ── Messadapter und TagFilter ───────────────────────────────────────────────

_ERSTER_SATZ = re.compile(r"<sprechtext>.*?[.!?](?:\s|<)", re.S)


@dataclass
class Aufruf:
    t_start: float
    t_erstes_token: float | None = None
    t_erster_satz: float | None = None
    t_sprechtext_ende: float | None = None
    t_ende: float | None = None
    kosten: float = 0.0
    nutzung: Nutzung = field(default_factory=Nutzung)


class MessAdapter:
    """Kostenprüfung, Buchung und Zeitpunkte je Aufruf, gemessen am rohen Strom des Modells."""

    def __init__(self, inner, kasse: Kasse) -> None:
        self.inner, self.kasse = inner, kasse
        self.aufrufe: list[Aufruf] = []

    def sende(self, anfrage: ModellAnfrage, abbruch: Abbruchsignal) -> Iterator[Ereignis]:
        self.kasse.pruefe(anfrage)
        a = Aufruf(time.perf_counter())
        self.aufrufe.append(a)
        roh = ""
        for e in self.inner.sende(anfrage, abbruch):
            if isinstance(e, TextTeil):
                jetzt = time.perf_counter() - a.t_start
                if a.t_erstes_token is None:
                    a.t_erstes_token = jetzt
                roh += e.text
                if a.t_erster_satz is None and _ERSTER_SATZ.search(roh):
                    a.t_erster_satz = jetzt
                if a.t_sprechtext_ende is None and "</sprechtext>" in roh:
                    a.t_sprechtext_ende = jetzt
            elif isinstance(e, Fertig | Abgebrochen):
                a.t_ende = time.perf_counter() - a.t_start
                a.nutzung = e.nutzung
                a.kosten = self.kasse.buche(anfrage.modell_id, e.nutzung)
            elif isinstance(e, Fehler):
                a.t_ende = time.perf_counter() - a.t_start
                a.kosten = self.kasse.buche(anfrage.modell_id, Nutzung(), fehler=e.art)
            yield e


_META_AUF = "<meta>"
_META_ZU = "</meta>"


class TagFilter:
    """Hält ab `<meta>` den Text zurück, entfernt tags und art aus dem JSON und merkt sie sich je Aufruf.
    Sprechtext und Anzeige laufen ungebremst durch; nur das Stromende von meta wartet auf `</meta>`."""

    def __init__(self, inner) -> None:
        self.inner = inner
        self.ergebnisse: list[dict] = []

    def sende(self, anfrage: ModellAnfrage, abbruch: Abbruchsignal) -> Iterator[Ereignis]:
        zurueck, gefunden = "", False
        for e in self.inner.sende(anfrage, abbruch):
            if isinstance(e, TextTeil):
                if gefunden:
                    zurueck += e.text
                    continue
                offen = zurueck + e.text
                i = offen.find(_META_AUF)
                if i >= 0:
                    gefunden = True
                    zurueck = offen[i + len(_META_AUF) :]
                    yield TextTeil(offen[: i + len(_META_AUF)])
                else:
                    halten = len(_META_AUF) - 1
                    zurueck = offen[-halten:]
                    if len(offen) > halten:
                        yield TextTeil(offen[:-halten])
                continue
            rest, erg = self._pruefe(zurueck, gefunden)
            zurueck = ""
            self.ergebnisse.append(erg)
            if rest:
                yield TextTeil(rest)
            yield e

    @staticmethod
    def _pruefe(text: str, gefunden: bool) -> tuple[str, dict]:
        if not gefunden:
            return text, {"tags": None, "art": None, "grund": "kein meta im Strom"}
        i = text.find(_META_ZU)
        koerper, nach = (text, "") if i < 0 else (text[:i], text[i:])
        try:
            meta = json.loads(koerper)
        except ValueError:
            return text, {"tags": None, "art": None, "grund": "meta kein JSON"}
        if not isinstance(meta, dict):
            return text, {"tags": None, "art": None, "grund": "meta kein Objekt"}
        tags, art = meta.pop("tags", None), meta.pop("art", None)
        grund = "" if tags is not None else "tags fehlen"
        return json.dumps(meta, ensure_ascii=False) + nach, {"tags": tags, "art": art, "grund": grund}


# ── Probe: Fake-Modell mit Drehbuch ─────────────────────────────────────────


def antwort_text(sprechtext: str, anzeige: str, extra: dict | None) -> str:
    meta = {
        "modus": "kurz",
        "thema": "Probe",
        "rueckfrage": False,
        "sicherheit": 0.9,
        "eskalation": None,
        "thema_abgeschlossen": True,
        "lokale_aktion": None,
        **(extra or {}),
    }
    return (
        f"<sprechtext>{sprechtext}</sprechtext><anzeige>{anzeige}</anzeige>"
        f"<meta>{json.dumps(meta, ensure_ascii=False)}</meta>"
    )


def probe_tags(i: int, erwartet: tuple[str, ...]) -> dict:
    """Drehbuch für Variante B: überwiegend Treffer, dazu je ein Fall für Normalisierung und die beiden Fehlerarten."""
    if i == 5:
        return {}  # tags fehlen → Rückfall
    if i == 11:
        return {"tags": [f"thema-{n}" for n in range(7)], "art": "frage"}  # 7 Einträge → Schemafehler → Rückfall
    if i == 17:
        return {"tags": ["Programmierung/Python", "Datei Ausgabe"], "art": "frage"}  # Normalisierung
    if erwartet:
        return {"tags": [erwartet[0]], "art": "frage"}
    return {"tags": ["energie/kernkraft" if i == 18 else f"neues-thema-{i}"], "art": "frage"}


class ProbeAdapter:
    """Eigener Fake-Adapter (ohne Netz). Zeiten: erstes Stück nach 0,05 s, dann 8 Zeichen je 2 ms (nur Probe).
    Tokens aus der Länge geschätzt; die Zwischenspeicherung bildet ab dem 2. Aufruf je Variante Cache-Lesen nach."""

    def __init__(self) -> None:
        self.gesehen: set[bool] = set()

    def sende(self, anfrage: ModellAnfrage, abbruch: Abbruchsignal) -> Iterator[Ereignis]:
        frage = anfrage.prompt.nachrichten[-1].text
        mit_tags = "## Stichworte (Tags)" in anfrage.prompt.fest
        index = next((i for i, (g, _) in enumerate(GESPRAECHE) if g == frage), None)
        extra = probe_tags(index, GESPRAECHE[index][1]) if mit_tags and index is not None else None
        if mit_tags and index is None:
            extra = {"tags": ["gruss"], "art": "sonstiges"}
        text = antwort_text(
            f"Kurz gesagt: Probeantwort zu \u201e{frage[:30]}\u201c. Mehr steht in der Anzeige.",
            "Probe-Langfassung.",
            extra,
        )
        fest = math.ceil(len(anfrage.prompt.fest) / 3.5)
        rest = math.ceil((len(anfrage.prompt.variabel) + len(frage)) / 3.5)
        erster = mit_tags not in self.gesehen
        self.gesehen.add(mit_tags)
        time.sleep(0.05)
        for i in range(0, len(text), 8):
            if abbruch.abgebrochen:
                yield Abgebrochen(Nutzung(eingabe=rest))
                return
            time.sleep(0.002)
            yield TextTeil(text[i : i + 8])
        yield Fertig(
            Nutzung(
                eingabe=rest + (fest if erster else 0),
                ausgabe=math.ceil(len(text) / 3.5),
                cache_lesen=0 if erster else fest,
                cache_schreiben=fest if erster else 0,
            ),
            "end_turn",
        )


# ── Messung ─────────────────────────────────────────────────────────────────


@dataclass
class Umgebung:
    konf: object
    bauer: PromptBauer
    modell_a: Modell
    modell_b: Modell
    mess: MessAdapter
    filt: TagFilter
    kasse: Kasse
    echt: bool


def frage(u: Umgebung, variante: str, id_: str, text: str):
    """Ein Wortwechsel über Produktpfad; Variante B bekommt nur den Zusatz im festen Promptteil."""
    u.kasse.teil, u.kasse.id = f"{variante}", id_
    start, start_tags = len(u.mess.aufrufe), len(u.filt.ergebnisse)
    prompt = u.bauer.baue(Eingabe(text, modus="kurz")).prompt
    if variante == "B":
        prompt = replace(prompt, fest=prompt.fest + zusatz_regel())
    modell = u.modell_b if variante == "B" else u.modell_a
    erg = frage_geprueft(modell, prompt, EBENE)
    aufrufe = u.mess.aufrufe[start:]
    tags = u.filt.ergebnisse[start_tags:]
    return erg, aufrufe, (tags[-1] if tags else None)


def bewerte_tags(aeusserung: str, erwartet: tuple[str, ...], roh: dict | None) -> dict:
    """Prüft die Tags eines Wortwechsels nach §8.2/§8.3 und wendet bei Fehlern den lokalen Rückfall an."""
    ergebnis = {
        "roh": "",
        "schema_ok": False,
        "grund": "",
        "tags": [],
        "aus_vorrat": 0,
        "neu": 0,
        "normalisiert": 0,
        "verworfen": 0,
        "treffer": None,
        "rueckfall": False,
        "rueckfall_tags": [],
    }
    if roh is None:
        roh = {"tags": None, "grund": "kein Aufruf"}
    ergebnis["roh"] = json.dumps(roh.get("tags"), ensure_ascii=False)
    fehler = schema_fehler(roh.get("tags")) if roh.get("tags") is not None else (roh.get("grund") or "tags fehlen")
    ergebnis["schema_ok"] = not fehler
    ergebnis["grund"] = fehler
    if not fehler:
        for t in roh["tags"]:
            n = normalisiere(t)
            if n is None:
                ergebnis["verworfen"] += 1
                continue
            ergebnis["normalisiert"] += n != t
            if n not in ergebnis["tags"]:
                ergebnis["tags"].append(n)
        ergebnis["aus_vorrat"] = sum(t in VORRAT for t in ergebnis["tags"])
        ergebnis["neu"] = len(ergebnis["tags"]) - ergebnis["aus_vorrat"]
    if not ergebnis["tags"]:
        ergebnis["rueckfall"] = True
        ergebnis["rueckfall_tags"] = rueckfall(aeusserung)
    if erwartet:
        ergebnis["treffer"] = any(t in erwartet for t in (ergebnis["tags"] or ergebnis["rueckfall_tags"]))
    return ergebnis


def kennzahl(werte: list[float | None]) -> tuple[float, float]:
    w = sorted(x for x in werte if x is not None and not math.isnan(x))
    if not w:
        return float("nan"), float("nan")
    return statistics.median(w), w[min(len(w) - 1, round(0.9 * (len(w) - 1)))]


def f3(x: float) -> str:
    return "–" if math.isnan(x) else f"{x:.3f}"


def anteil(zaehler: int, nenner: int) -> float:
    return zaehler / nenner if nenner else float("nan")


def prozent(x: float) -> str:
    return "–" if math.isnan(x) else f"{100 * x:.0f} %"


def erfuellt(ok: bool) -> str:
    return "**erfüllt**" if ok else "**nicht erfüllt**"


def zelle(text: object) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def messe(u: Umgebung) -> list[dict]:
    print("Aufwärmen (zählt in die Kosten, nicht in die Messung) …", flush=True)
    for v in ("A", "B"):
        frage(u, v, f"{v}-warm", AUFWAERMEN)
    zeilen = []
    for i, (text, erwartet) in enumerate(GESPRAECHE):
        reihe = ("A", "B") if i % 2 == 0 else ("B", "A")  # Reihenfolge wechselt gegen Drift
        zeile: dict = {"nr": f"G{i + 1:02d}", "aeusserung": text, "erwartet": ", ".join(erwartet)}
        for v in reihe:
            erg, aufrufe, roh = frage(u, v, f"G{i + 1:02d}", text)
            a = aufrufe[-1] if aufrufe else Aufruf(0.0)
            zeile[v] = {
                "gueltig": erg.objekt is not None,
                "versuche": erg.versuche,
                "t_token": a.t_erstes_token,
                "t_satz": a.t_erster_satz,
                "t_ende_sprech": a.t_sprechtext_ende,
                "t_ende": a.t_ende,
                "kosten": sum(x.kosten for x in aufrufe),
                "eingabe": sum(x.nutzung.eingabe for x in aufrufe),
                "ausgabe": sum(x.nutzung.ausgabe for x in aufrufe),
                "cache_lesen": sum(x.nutzung.cache_lesen for x in aufrufe),
                "cache_schreiben": sum(x.nutzung.cache_schreiben for x in aufrufe),
            }
            if v == "B":
                zeile["tags"] = bewerte_tags(text, erwartet, roh)
        zeilen.append(zeile)
        t = zeile["tags"]
        sa, sb = (f3(zeile[v]["t_satz"] or math.nan) for v in ("A", "B"))
        print(
            f"  {zeile['nr']} A {sa} s · B {sb} s · Tags {t['roh']}{' → Rückfall' if t['rueckfall'] else ''}",
            flush=True,
        )
    return zeilen


# ── Bericht ─────────────────────────────────────────────────────────────────


def schreibe_bericht(echt: bool, kasse: Kasse, modell_id: str, zeilen: list[dict]) -> None:
    praefix = "SPIKE-112" if echt else "SPIKE-112-PROBE"
    md_pfad = ERGEBNISSE / f"{praefix}-tags-im-dialogaufruf.md"
    n = len(zeilen)
    a, b = [z["A"] for z in zeilen], [z["B"] for z in zeilen]
    tg = [z["tags"] for z in zeilen]
    mit_thema = [z for z in zeilen if z["erwartet"]]

    def lat(feld: str) -> tuple[tuple[float, float], tuple[float, float], float]:
        diffe = [y[feld] - x[feld] for x, y in zip(a, b, strict=True) if x[feld] is not None and y[feld] is not None]
        return (
            kennzahl([x[feld] for x in a]),
            kennzahl([x[feld] for x in b]),
            (statistics.median(diffe) if diffe else math.nan),
        )

    satz_a, satz_b, satz_d = lat("t_satz")
    mittel_a, mittel_b = statistics.mean(x["kosten"] for x in a), statistics.mean(x["kosten"] for x in b)
    d_usd = mittel_b - mittel_a
    d_pct = d_usd / mittel_a if mittel_a else math.nan
    schema_ok = sum(t["schema_ok"] for t in tg)
    tags_gueltig = sum(len(t["tags"]) for t in tg)
    aus_vorrat = sum(t["aus_vorrat"] for t in tg)
    treffer = sum(1 for z in mit_thema if z["tags"]["treffer"])
    neue_themen = [z for z in zeilen if not z["erwartet"]]
    neu_bei_neuem = sum(1 for z in neue_themen if z["tags"]["neu"] > 0)
    rueck = [t for t in tg if t["rueckfall"]]
    rueck_ok = sum(1 for t in rueck if t["rueckfall_tags"])
    antworten_ok_b = sum(x["gueltig"] and x["versuche"] == 1 for x in b)
    antworten_ok_a = sum(x["gueltig"] and x["versuche"] == 1 for x in a)

    krit = [
        (
            "Zusatzlatenz erster Satz (paarweiser Median)",
            satz_d <= SCHWELLE_LATENZ_S,
            f"{f3(satz_d)} s ≤ {SCHWELLE_LATENZ_S} s",
        ),
        (
            "Zusatzkosten je Anfrage",
            d_usd <= SCHWELLE_KOSTEN_USD,
            f"{d_usd:.6f} USD ({prozent(d_pct)}) ≤ {SCHWELLE_KOSTEN_USD} USD",
        ),
        (
            "Treffer erwarteter Vorratstag",
            anteil(treffer, len(mit_thema)) >= SCHWELLE_TREFFER,
            f"{treffer}/{len(mit_thema)} = {prozent(anteil(treffer, len(mit_thema)))} ≥ {prozent(SCHWELLE_TREFFER)}",
        ),
        (
            "Anteil Vorratstags an allen Tags",
            anteil(aus_vorrat, tags_gueltig) >= SCHWELLE_VORRAT_ANTEIL,
            f"{aus_vorrat}/{tags_gueltig} = {prozent(anteil(aus_vorrat, tags_gueltig))} "
            f"≥ {prozent(SCHWELLE_VORRAT_ANTEIL)}",
        ),
        (
            "Quote gültiger meta.tags",
            anteil(schema_ok, n) >= SCHWELLE_SCHEMA,
            f"{schema_ok}/{n} = {prozent(anteil(schema_ok, n))} ≥ {prozent(SCHWELLE_SCHEMA)}",
        ),
        (
            "Rückfall liefert Tags, Antwort bleibt gültig",
            rueck_ok == len(rueck) and antworten_ok_b >= antworten_ok_a,
            f"Rückfall {rueck_ok}/{len(rueck)}; gültige Antworten im 1. Versuch A {antworten_ok_a}/{n}, "
            f"B {antworten_ok_b}/{n}",
        ),
    ]
    alle = all(k[1] for k in krit)
    kopf = (
        [f"# SPIKE-112 – Tags im selben Dialogaufruf, Messung mit echtem Modell ({modell_id})", ""]
        if echt
        else [
            "# SPIKE-112 – PROBE mit Fake-Modell – KEINE MESSUNG",
            "",
            "> **PROBE.** Antworten, Tags, Tokens und Zeiten stammen aus dem Drehbuch des Fake-Modells. "
            "Kein Ergebnis dieser Datei gilt als Nachweis. Diese Datei nicht einchecken.",
            "",
        ]
    )
    md = kopf + [
        f"- Lauf: {datetime.now():%Y-%m-%d %H:%M} · Modell {modell_id} (Ebene {EBENE}) · Adapter: "
        + ("AnthropicAdapter (Produkt)" if echt else "FakeModell (Produkt) mit Drehbuch"),
        f"- {n} synthetische Wortwechsel, je einmal ohne (A) und mit Tags (B), Reihenfolge wechselnd; je Variante "
        "ein Aufwärmaufruf, der nicht zählt. Tag-Vorrat: " + f"{len(VORRAT)} Tags; {len(mit_thema)} Wortwechsel mit "
        f"Vorratsthema, {len(neue_themen)} ohne.",
        f"- Kosten dieses Laufs: {kasse.summe:.4f} USD in {kasse.aufrufe} Aufrufen · alle Läufe: "
        f"{kasse.vorher + kasse.summe:.4f} USD (`{kasse.pfad.name}`) · Grenze {KOSTEN_GRENZE_USD} USD",
        "- Schwellen sind Arbeitsannahmen dieses Spikes (das Ticket nennt keine Zahlen); der PO entscheidet.",
        "",
        "## Übersicht",
        "",
        "| Kriterium | Messwert | Urteil |",
        "|---|---|---|",
        *[f"| {k[0]} | {k[2]} | {erfuellt(k[1])} |" for k in krit],
        "",
        "## 1. Latenz (Sekunden ab Anfrage, Median / P90)",
        "",
        "| Zeitpunkt | A ohne Tags | B mit Tags | Differenz (Median, paarweise) |",
        "|---|---|---|---|",
    ]
    for name, feld in (
        ("erstes Token", "t_token"),
        ("**erster Satz**", "t_satz"),
        ("Ende Sprechtext", "t_ende_sprech"),
        ("Ende Antwort", "t_ende"),
    ):
        ka, kb, d = lat(feld)
        md.append(f"| {name} | {f3(ka[0])} / {f3(ka[1])} | {f3(kb[0])} / {f3(kb[1])} | {f3(d)} |")
    md += [
        "",
        "Erwartung: Tags stehen hinter Sprechtext und Anzeige. Der erste Satz bleibt unberührt; nur das "
        "Ende der Antwort wächst um die Zeit für rund 25 Token.",
        "",
        "## 2. Kosten je Anfrage",
        "",
        "| | A ohne Tags | B mit Tags | Differenz |",
        "|---|---|---|---|",
        f"| Kosten (Mittel) | {mittel_a:.6f} USD | {mittel_b:.6f} USD | {d_usd:.6f} USD ({prozent(d_pct)}) |",
    ]
    for name, feld in (
        ("Eingabe-Tokens", "eingabe"),
        ("Cache lesen", "cache_lesen"),
        ("Cache schreiben", "cache_schreiben"),
        ("Ausgabe-Tokens", "ausgabe"),
    ):
        ma, mb = statistics.mean(x[feld] for x in a), statistics.mean(x[feld] for x in b)
        md.append(f"| {name} (Mittel) | {ma:.0f} | {mb:.0f} | {mb - ma:+.0f} |")
    md += [
        "",
        "## 3. Wiederverwendung (P-6)",
        "",
        f"- Erwarteter Vorratstag kommt vor: {treffer} von {len(mit_thema)} Wortwechseln mit Vorratsthema "
        f"({prozent(anteil(treffer, len(mit_thema)))}).",
        f"- Tags aus dem Vorrat an allen gültigen Tags: {aus_vorrat} von {tags_gueltig} "
        f"({prozent(anteil(aus_vorrat, tags_gueltig))}); neue Tags: {tags_gueltig - aus_vorrat}.",
        f"- Wortwechsel ohne Vorratsthema mit mindestens einem neuen Tag: {neu_bei_neuem} von {len(neue_themen)} "
        "(das Modell erfindet dort ein Tag statt einen unpassenden aus dem Vorrat zu nehmen).",
        f"- Normalisierung griff bei {sum(t['normalisiert'] for t in tg)} Tags, verworfen wurden "
        f"{sum(t['verworfen'] for t in tg)}.",
        "",
        "## 4. Zuverlässigkeit und Rückfall",
        "",
        f"- `meta.tags` im Schema gültig: {schema_ok} von {n} ({prozent(anteil(schema_ok, n))}).",
        f"- Lokaler Rückfall ohne Modell griff {len(rueck)}-mal und lieferte {rueck_ok}-mal mindestens einen Tag.",
        f"- Antwort gültig im 1. Versuch (Schema des Produkts, ohne tags/art): A {antworten_ok_a} von {n}, "
        f"B {antworten_ok_b} von {n}. Eine Antwort wird wegen Metadaten nie neu angefordert.",
        "",
        "## 5. Empfehlung (Entscheidung beim PO)",
        "",
    ]
    if alle:
        md.append(
            "**Tags im selben Aufruf (T1)** mit lokalem Rückfall (T4): Alle Kriterien sind erfüllt; die "
            "Zusatzkosten und die Zusatzlatenz sind klein, ein zweiter Aufruf brächte keinen Vorteil."
        )
    else:
        schlecht = "; ".join(k[0] for k in krit if not k[1])
        md.append(
            f"Nicht erfüllt: {schlecht}. Prüfen, ob der Vorrat, die Regel im Prompt oder die Schwelle angepasst "
            "werden muss, bevor T1 gewählt wird; Alternative ist ein getrennter Aufruf (T2/T3)."
        )
    md += [
        "",
        "## 6. Einzelergebnisse",
        "",
        "| Nr | Äußerung | erwartet | A Satz s | B Satz s | A USD | B USD | Tags (roh) | Schema | Rückfall |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for z in zeilen:
        t = z["tags"]
        md.append(
            f"| {z['nr']} | {zelle(z['aeusserung'])} | {zelle(z['erwartet'] or '–')} | "
            f"{f3(z['A']['t_satz'] or math.nan)} | {f3(z['B']['t_satz'] or math.nan)} | {z['A']['kosten']:.6f} | "
            f"{z['B']['kosten']:.6f} | {zelle(t['roh'])} | {'ok' if t['schema_ok'] else zelle(t['grund'])} | "
            f"{zelle(', '.join(t['rueckfall_tags'])) if t['rueckfall'] else '–'} |"
        )
    ERGEBNISSE.mkdir(parents=True, exist_ok=True)
    md_pfad.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nGeschrieben: {md_pfad.relative_to(WURZEL)}, {kasse.pfad.relative_to(WURZEL)}", flush=True)
    for k in krit:
        print(f"  {'ok ' if k[1] else 'NEIN'} {k[0]}: {k[2]}", flush=True)


# ── Ablauf ──────────────────────────────────────────────────────────────────


def baue_umgebung(echt: bool, lauf: str) -> Umgebung:
    with tempfile.TemporaryDirectory() as leer:  # nur Standardkonfiguration, keine Nutzerdateien
        konf = lade(Path(leer))
    schwaerzer = Schwaerzer()
    kosten_pfad = ERGEBNISSE / ("SPIKE-112-kosten.csv" if echt else "SPIKE-112-PROBE-kosten.csv")
    if echt:
        from jarvis.sec.geheimnisse import GeheimnisFehlt, UmgebungsQuelle

        from jarvis.model.anthropic_adapter import SCHLUESSEL, erzeuge

        quelle = UmgebungsQuelle(schwaerzer, (SCHLUESSEL,))
        try:
            inner = erzeuge(quelle, konf.modelle.zeitlimits_s)
        except GeheimnisFehlt:
            raise SystemExit(
                f"{SCHLUESSEL} ist nicht gesetzt – kein Aufruf, keine Kosten. "
                "Start nur über spikes/echt-messen SPIKE-112 messen."
            ) from None
    else:
        kosten_pfad.unlink(missing_ok=True)
        inner = ProbeAdapter()
    kasse = Kasse(kosten_pfad, konf.preise, lauf)
    mess = MessAdapter(inner, kasse)
    filt = TagFilter(mess)
    bauer = PromptBauer(EchtzeitUhr(), saetze_max=konf.antwort.kurz.saetze_max)
    return Umgebung(
        konf,
        bauer,
        Modell(mess, konf.modelle.ebenen, schwaerzer),
        Modell(filt, konf.modelle.ebenen, schwaerzer),
        mess,
        filt,
        kasse,
        echt,
    )


def lauf(echt: bool) -> None:
    u = baue_umgebung(echt, datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))
    modell_id = u.konf.modelle.ebenen[EBENE].id
    print(
        f"SPIKE-112 {'MESSUNG (echt)' if echt else 'PROBE (Fake-Modell, ohne Netz und Kosten)'} · {modell_id} · "
        f"{len(GESPRAECHE)} Wortwechsel × 2 Varianten · bisherige Kosten {u.kasse.vorher:.4f} USD",
        flush=True,
    )
    try:
        zeilen = messe(u)
    except Kostengrenze as abbruch:
        print(f"\n{abbruch}", flush=True)
        raise
    schreibe_bericht(echt, u.kasse, modell_id, zeilen)
    print(f"Kosten dieses Laufs: {u.kasse.summe:.4f} USD in {u.kasse.aufrufe} Aufrufen", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="befehl", required=True)
    sub.add_parser("probe", help="alles mit Fake-Modell, ohne Netz und ohne Kosten")
    sub.add_parser("messen", help="echter Lauf über den Produkt-Adapter (nur über spikes/echt-messen)")
    lauf(ap.parse_args().befehl == "messen")


if __name__ == "__main__":
    main()
