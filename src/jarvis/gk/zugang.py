"""Freier Modellzugang des Arbeiters (TASK-120, TASK-129, ARCH-053): Katalog → Auswahl → Adapter, mit Schwärzer.

Läuft nur im Arbeiter-Prozess. Vor jedem Aufruf wird das Modell gegen den **aktuellen** Katalogeintrag geprüft
(``nur_freie_modelle``); der Prompt wird geschwärzt; Fehlertexte werden gekürzt und geschwärzt, bevor sie ins Protokoll
gehen. Bei Fehlern gilt das nächste Kandidatenmodell, höchstens drei je Anfrage.

Seit TASK-129: Zustand je Modell (``Zustaende``), harte Zähler (``Zaehler``, **vor** jedem Aufruf geprüft),
Fehlerdeutung nach Konzept §6.5, Eignungstest mit synthetischen Daten, sparsame Probe. Bei jedem Ausfall gibt
``frage`` ``None`` zurück (der Kern greift auf das bisherige Verfahren zurück), ohne Netzaufruf, solange der Zugang
pausiert oder ein Zähler erschöpft ist.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path
from typing import Any

from jarvis.config.schema import GedaechtnisKiKonf
from jarvis.core.uhr import Uhr
from jarvis.gk.auswahl import Auswahl
from jarvis.gk.datenklassen import Freigabe
from jarvis.gk.eignung import SYNTHETISCHER_AUFTRAG, pruefe_plan
from jarvis.gk.katalog import ABRUF_ZEITLIMIT_S, Katalog, http_abruf, ist_frei
from jarvis.gk.planer import ModellPlaner, baue_prompt, lese_plan
from jarvis.gk.protokoll import Anfragenprotokoll
from jarvis.gk.schluessel import lade_schluessel_datei
from jarvis.gk.zaehler import Zaehler, naechster_tag_utc
from jarvis.gk.zustand import Zustaende
from jarvis.model.http import httpx, neuer_client
from jarvis.model.openai_adapter import erzeuge
from jarvis.model.port import (
    Abbruchsignal,
    Abgebrochen,
    Fehler,
    Fertig,
    ModellAnfrage,
    Nachricht,
    Prompt,
    TextTeil,
)
from jarvis.sec.schwaerzung import Schwaerzer

log = logging.getLogger("jarvis.gk")

MAX_MODELLE = 3
MAX_TOKENS = 1500
LOG_TEXT_MAX = 200
KONTEXT_RESERVE_ZEICHEN = 6000  # Systemtext und Antwort
ZEICHEN_JE_TOKEN = 3
STANDARD_KONTEXT_ZEICHEN = 12000
AUTH_HINWEIS = ("Freier Zugang: Der Schlüssel wurde abgelehnt. Die Gedächtnispflege arbeitet bis zum Neustart ohne "
                "freies Modell.")
PROBE_PROMPT = Prompt(fest="Antworte nur mit: ok", nachrichten=(Nachricht("user", "ping"),))


class FreierZugang:
    def __init__(self, konf: GedaechtnisKiKonf, wurzel: Path, uhr: Uhr, schluessel: str, *, schwaerzer: Schwaerzer,
                 transport: Any = None, eignungstest: bool = True, melde: Callable[[str], None] | None = None,
                 schlafe: Callable[[float], None] | None = None, monotonic: Callable[[], float] | None = None) -> None:
        self._schwaerzer = schwaerzer
        schwaerzer.registriere(schluessel)
        self._uhr = uhr
        self._konf = konf
        basis = konf.zugang.basis_url
        ordner = Path(wurzel) / "gk"
        self._katalog_client = neuer_client(httpx.Timeout(ABRUF_ZEITLIMIT_S, connect=10.0), transport)
        self._katalog = Katalog(ordner, uhr, lambda: http_abruf(self._katalog_client, basis),
                                erneuern_h=konf.katalog.erneuern_h)
        self._auswahl = Auswahl(konf)
        self._adapter = erzeuge(basis, schluessel, ohne_training=konf.zugang.ohne_training, transport=transport)
        g = konf.grenzen
        self.zustaende = Zustaende(ordner, uhr)
        self.zaehler = Zaehler(ordner, uhr, je_tag=g.anfragen_je_tag, je_minute=g.anfragen_je_minute,
                               laeufe_je_tag=g.laeufe_je_tag)
        self._protokoll = Anfragenprotokoll(ordner, uhr)
        self._meta: tuple[str, tuple[str, ...]] = ("abschnitt", ())  # Auftragsart und Datenklassen des nächsten Aufrufs
        self._eignungstest = eignungstest
        self._melde = melde
        self._schlafe = schlafe or time.sleep
        self._monotonic = monotonic or time.monotonic
        self._auth = False  # 401: nur im Speicher, gilt bis zum Neustart (Schlüsselwechsel = neuer Prozess)
        self._gemeldet = False
        self._lauf_offen = False  # ein gebuchter Lauf, der noch nicht abgeschlossen ist
        self._lauf_erfolg = False  # mindestens ein Aufruf des Laufs kam zum Erfolg
        self._meiden: set[str] = set()  # in diesem Lauf nach ungültigem Plan nicht mehr benutzt
        self.letztes_modell: str | None = None

    @property
    def auth_gesperrt(self) -> bool:
        return self._auth

    def _schwaerze(self, prompt: Prompt) -> Prompt:
        s = self._schwaerzer.schwaerze
        return Prompt(fest=s(prompt.fest), variabel=s(prompt.variabel),
                      nachrichten=tuple(Nachricht(n.rolle, s(n.text)) for n in prompt.nachrichten))

    # ── Fähigkeiten für den Planer ──────────────────────────────────────────

    def neuer_lauf(self) -> bool:
        """Bucht einen Planungslauf; ``False`` (nichts gebucht), wenn der Zugang ruht oder ``laeufe_je_tag`` erreicht
        ist. Ein Lauf, der nichts erreicht (kein Erfolg), wird mit ``lauf_ende`` wieder zurückgenommen."""
        self._meiden.clear()
        self._lauf_offen = self._lauf_erfolg = False
        if self._auth or self.zustaende.pause_bis() is not None or self.zaehler.tag_erschoepft():
            return False  # der Zugang ruht: ein Lauf würde nur das Kontingent verbrauchen
        self._lauf_offen = self.zaehler.buche_lauf()
        return self._lauf_offen

    def lauf_ende(self) -> None:
        """Ende des Laufs: ohne erfolgreichen Aufruf (offline, Pause, Fehler) zählt er nicht gegen ``laeufe_je_tag``."""
        if self._lauf_offen and not self._lauf_erfolg:
            self.zaehler.storniere_lauf()
        self._lauf_offen = self._lauf_erfolg = False

    def markiere(self, art: str, klassen: tuple[str, ...]) -> None:
        """Auftragsart und Datenklassen des nächsten Aufrufs (nur für das Protokoll, ohne Inhalt)."""
        self._meta = (art, tuple(klassen))

    def plan_ungueltig(self) -> None:
        """Der Plan war auch nach der Wiederholung ungültig: Strike, in diesem Lauf nicht mehr benutzt."""
        kennung = self.letztes_modell
        if kennung is None:
            return
        self._meiden.add(kennung)
        self._auswahl.ausgefallen(kennung)
        self.zustaende.plan_ungueltig(kennung)

    def plan_gueltig(self) -> None:
        if self.letztes_modell is not None:
            self.zustaende.plan_gueltig(self.letztes_modell)

    def kontext_zeichen(self) -> int:
        """Zeichenbudget für gebündelte Aufträge beim aktuell bevorzugten Modell."""
        if self._auth or self.zustaende.pause_bis() is not None or self.zaehler.tag_erschoepft():
            return STANDARD_KONTEXT_ZEICHEN  # ruhender Zugang: kein Netzaufruf für den Katalog
        katalog = self._katalog.laden()
        if katalog:
            erste = self._auswahl.kandidaten(katalog, self.zustaende.erfolge(), self._ausschluss(katalog),
                                             self.zustaende.dauern())
            if erste:
                return max(0, int(erste[0].get("kontext") or 0) * ZEICHEN_JE_TOKEN - KONTEXT_RESERVE_ZEICHEN)
        return STANDARD_KONTEXT_ZEICHEN

    def probe(self, kennung: str) -> bool:
        """Verfügbarkeitsprobe nur, wenn der letzte Erfolg älter als ``probe_gueltig_h`` ist; sonst gilt der echte
        Aufruf als Probe."""
        # „nur frei“ gilt wie bei jedem Aufruf (SEC-F-15): unbekannt oder nicht frei → kein Netzaufruf
        katalog = self._katalog.laden() or []
        eintrag = next((e for e in katalog if e.get("id") == kennung), None)
        if eintrag is None or (self._konf.zugang.nur_freie_modelle and not ist_frei(eintrag)):
            return False
        letzter = self.zustaende.letzter_erfolg(kennung)
        if letzter is not None and self._uhr.jetzt() - letzter < timedelta(hours=self._konf.katalog.probe_gueltig_h):
            return True
        text, _ = self._rufe(kennung, PROBE_PROMPT, art="probe", klassen=("K0",))
        return text is not None

    # ── Anfragen ────────────────────────────────────────────────────────────

    def _ausschluss(self, katalog: list[dict]) -> set[str]:
        return self.zustaende.gesperrt(e["id"] for e in katalog) | self._meiden

    def _darf(self) -> bool:
        """Prüft **vor** dem Netzaufruf: Schlüssel abgelehnt, Zugang pausiert, Tagesgrenze, Minutenfenster."""
        if self._auth or self.zustaende.pause_bis() is not None:
            return False
        if self.zaehler.tag_erschoepft():
            self.zustaende.pausiere_bis(naechster_tag_utc(self._uhr.jetzt()), "tagesgrenze")
            log.warning("Freier Zugang: Tagesgrenze erreicht, Ruhe bis zum nächsten Tag (UTC)")
            return False
        warte = self.zaehler.warte_s()
        if warte > 0:
            self._schlafe(warte)  # die Minutengrenze verzögert, sie verwirft nichts
        return True

    def frage(self, prompt: Prompt) -> str | None:
        """Antworttext des gewählten freien Modells; ``None`` ohne zulässiges Modell, bei Pause oder Fehlschlag."""
        try:
            return self._frage(prompt)
        finally:
            self._meta = ("abschnitt", ())  # die Markierung gilt nur für diese Anfrage

    def _frage(self, prompt: Prompt) -> str | None:
        if self._auth or self.zustaende.pause_bis() is not None:
            return None  # kein Netzaufruf, nicht einmal für den Katalog
        katalog = self._katalog.laden()
        if katalog is None:
            log.warning("Freier Zugang: kein Katalog verfügbar")
            return None
        versucht: set[str] = set()
        for _ in range(MAX_MODELLE):
            eintrag = self._auswahl.waehle(katalog, self.zustaende.erfolge(), versucht | self._ausschluss(katalog),
                                           self.zustaende.dauern())
            if eintrag is None:
                return None
            kennung = eintrag["id"]
            if (self._eignungstest and self.zustaende.braucht_eignungstest(kennung)
                    and not self._pruefe_eignung(kennung)):
                versucht.add(kennung)
                self._auswahl.ausgefallen(kennung)
                katalog = self._katalog.laden() or katalog
                if self._auth or self.zustaende.pause_bis() is not None:
                    return None
                continue
            text, _ = self._rufe(kennung, prompt, echt=True)
            if text is not None:
                return text
            versucht.add(kennung)
            self._auswahl.ausgefallen(kennung)
            if self._auth or self.zustaende.pause_bis() is not None:
                return None
            katalog = self._katalog.laden() or katalog  # nach 404 neu geladen
        return None

    def _pruefe_eignung(self, kennung: str) -> bool:
        """Einmal je Modell: synthetischer Auftrag, gültiger Plan nach Schema; nie echte Daten."""
        text, _ = self._rufe(kennung, baue_prompt([SYNTHETISCHER_AUFTRAG]), art="eignung", klassen=("K0",))
        if text is None:
            return False  # technischer Fehler: schon gedeutet, das Modell bleibt ungeprüft
        if pruefe_plan(lese_plan(text), str(SYNTHETISCHER_AUFTRAG["id"])):
            self.zustaende.eignung_bestanden(kennung)
            return True
        self.zustaende.eignung_durchgefallen(kennung)
        log.warning("Freies Modell %s: Eignungstest nicht bestanden", kennung)
        return False

    def _rufe(self, kennung: str, prompt: Prompt, *, echt: bool = False, art: str | None = None,
              klassen: tuple[str, ...] | None = None) -> tuple[str | None, bool]:
        """Ein Netzaufruf (gezählt, geschwärzt, protokolliert); ``(Text, weiter)``. Fehler: Konzept §6.5."""
        if not self._darf():
            return None, False
        meta_art, meta_klassen = self._meta  # gilt für alle Versuche der Anfrage (Eignungstest, Modellwechsel)
        art, klassen = art or meta_art, meta_klassen if klassen is None else klassen
        prompt = self._schwaerze(prompt)  # vor **jedem** Aufruf an ein freies Modell
        zeichen = len(prompt.fest) + len(prompt.variabel) + sum(len(n.text) for n in prompt.nachrichten)
        self.zaehler.buche_anfrage()
        anfrage = ModellAnfrage(kennung, MAX_TOKENS, prompt, "aus")
        teile: list[str] = []
        start = self._monotonic()
        text, weiter, ergebnis = None, True, "abgebrochen"
        for ereignis in self._adapter.sende(anfrage, Abbruchsignal()):
            if isinstance(ereignis, TextTeil):
                teile.append(ereignis.text)
            elif isinstance(ereignis, Fehler):
                meldung = self._schwaerzer.schwaerze(ereignis.meldung)[:LOG_TEXT_MAX]
                log.warning("Freies Modell %s: %s (Status %s) %s", kennung, ereignis.art, ereignis.status, meldung)
                weiter, ergebnis = self._deute(kennung, ereignis), ereignis.art
                break
            elif isinstance(ereignis, Abgebrochen):
                break
            elif isinstance(ereignis, Fertig):
                self.zustaende.erfolg(kennung, self._monotonic() - start)
                self._lauf_erfolg = True
                if echt:
                    self.letztes_modell = kennung
                text, ergebnis = "".join(teile), "ok"
                break
        self._protokoll.schreibe(art=art, modell=kennung, klassen=klassen, zeichen=zeichen, ergebnis=ergebnis,
                                 dauer_s=self._monotonic() - start)
        return text, weiter

    def _deute(self, kennung: str, f: Fehler) -> bool:
        """Fehlerdeutung nach Konzept §6.5; ``True`` = nächstes Modell darf versucht werden."""
        z = self.zustaende
        if f.art == "auth":
            self._auth = True
            if not self._gemeldet and self._melde is not None:
                self._gemeldet = True
                self._melde(AUTH_HINWEIS)
            return False
        if f.status == 402:
            z.pausiere_bis(naechster_tag_utc(self._uhr.jetzt()), "402")
            return False
        if f.art == "offline":
            z.offline()
            return False
        if f.status == 404:
            z.entfernt(kennung)
            self._katalog.laden(erzwingen=True)
            return True
        if f.art == "ungueltig" and f.status is not None:
            z.ungeeignet(kennung)
            return True
        z.abkuehlen(kennung, f.warte_s)
        if f.status == 429:
            return not z.serie_429()
        return True


def baue_planer(konf: GedaechtnisKiKonf, wurzel: Path, uhr: Uhr, schluessel: str | None, *, schwaerzer: Schwaerzer,
                transport: Any = None, eignungstest: bool = True, melde: Callable[[str], None] | None = None):
    """Planer des Arbeiters; ohne Schlüssel gibt er immer „kein Plan“ zurück (der Kern arbeitet dann wie bisher)."""
    if not schluessel:
        return lambda auftrag: None
    zugang = FreierZugang(konf, wurzel, uhr, schluessel, schwaerzer=schwaerzer, transport=transport,
                          eignungstest=eignungstest, melde=melde)
    return ModellPlaner(zugang, max_operationen=konf.grenzen.operationen_je_lauf,
                        freigabe=Freigabe(konf.datenklassen))


def planer_aus_konfiguration(konf: GedaechtnisKiKonf, wurzel: Path, uhr: Uhr, schwaerzer: Schwaerzer, *,
                             melde: Callable[[str], None] | None = None):
    """Liest den Schlüssel aus der Datei (nur hier, nur im Arbeiter) und baut den Planer."""
    schluessel, hinweise = lade_schluessel_datei(Path(konf.zugang.schluessel_datei), konf.zugang.schluessel_name)
    for hinweis in hinweise:
        log.warning(hinweis)
    return baue_planer(konf, wurzel, uhr, schluessel, schwaerzer=schwaerzer, melde=melde)
