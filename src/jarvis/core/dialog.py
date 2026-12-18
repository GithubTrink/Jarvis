"""Dialogsteuerung (ARCH-013): Zustandsautomat nach architecture.md §5.1, Unterbrechen (§4.3), Zwischenmeldung.

- Der Automat läuft nur in der asyncio-Ereignisschleife (ARCH-009). Threads (Audioeingang, Uhr-Zeitgeber) melden
  über ``melde_ereignis``/``melde_aeusserung`` bzw. ``loop.call_soon_threadsafe``; Erkennung, Bearbeitung
  (Orchestrator) und Sprachausgabe blockieren und laufen im Thread-Pool.
- Zustände ``startet → zuhoeren → erkennen → arbeiten → sprechen → zuhoeren`` und ``mute``; jeder Wechsel geht als
  ``zustand`` an die Anzeige. Befehle (ARCH-014, TASK-024) wirken lokal ohne Modell.
- Unterbrechen (SWR-VOICE-004): Sprachbeginn während ``sprechen`` stoppt die Ausgabe sofort, der Rest der Antwort
  wird verworfen. Eine laufende Anfrage wird erst abgebrochen, wenn die neue Äußerung nicht leeren Text ergibt
  (kein Abbruch durch Husten); während der User spricht, wartet die Ausgabe. Ein ``stopp``, das vor dem Start von
  ``sprich`` ankommt (TASK-056), wird nachgefasst, solange der Sprechaufruf läuft.
- Zwischenmeldung (SWR-VOICE-007): 3 s nach Satzende ohne ersten Satz ``zwischenmeldung{an:true}`` – nur Anzeige,
  nie gesprochen; mit dem ersten Satz, dem Ende der Antwort oder Mute ``an:false``.
- Messpunkte der Kette (SWR-VOICE-006) mit Uhrzeit im Protokoll, ohne Inhalte.
"""

from __future__ import annotations

import asyncio
import logging
from collections import deque
from collections.abc import Callable, Coroutine, Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol

from jarvis.core.befehle import Befehlssatz, Treffer
from jarvis.core.uhr import Uhr, Zeitgeber
from jarvis.model.port import Abbruchsignal
from jarvis.voice.audio_in import Aeusserung, Ereignis
from jarvis.voice.steuerwort import normalisiere
from jarvis.voice.stt import Erkenner
from jarvis.voice.tts import Sprecher

ZWISCHENMELDUNG_S = 3.0
ZWISCHENMELDUNG_TEXT = "Ich denke …"
STOPP_NACHFASSEN_S = 0.05  # ein Ausgabeblock (tts.BLOCK_S)
MAX_MESSPUNKTE = 200
_WEITER = ["jarvis", "weiter"]

#: Regel für den Systemprompt (SWR-CORE-001); die Prompt-Assembly (ARCH-016, TASK-025) nimmt sie in den festen Teil.
REGEL_NACHFRAGEN = (
    "Ist eine Anfrage mehrdeutig oder fehlt eine Angabe, die du brauchst, stelle eine kurze Rückfrage, "
    "statt eine Annahme zu treffen."
)

log = logging.getLogger("jarvis.dialog")


class Zustand(StrEnum):
    STARTET = "startet"
    ZUHOEREN = "zuhoeren"
    ERKENNEN = "erkennen"
    ARBEITEN = "arbeiten"
    SPRECHEN = "sprechen"
    MUTE = "mute"


@dataclass(frozen=True)
class Anfrage:
    text: str
    unterbrochen: bool = False  # die vorige Antwort wurde durch Sprechen unterbrochen (§4.3)


class Bearbeiter(Protocol):
    """Port zum Orchestrator (ARCH-015): liefert die Sätze des Sprechtexts der Reihe nach; blockiert.

    ``Anfrage.text`` ist ausschließlich Nutzertext (erkannte Sprache): Der Orchestrator sucht darin Befehle und
    Stichworte für ``ebene_3`` (Auflage A-2); Fremdinhalte (Mails, Webseiten, Gedächtnis) gehören nicht hinein.
    ``offline``: der letzte Modellaufruf scheiterte am Netz (SWR-CORE-018), die Statusleiste zeigt es an.
    """

    offline: bool

    def bearbeite(self, anfrage: Anfrage, abbruch: Abbruchsignal) -> Iterable[str]: ...


@dataclass(frozen=True)
class Messpunkt:
    punkt: str
    zeit: datetime


class Dialog:
    def __init__(
        self,
        erkenner: Erkenner,
        bearbeiter: Bearbeiter,
        sprecher: Sprecher,
        anzeige: Callable[[dict], object],
        uhr: Uhr,
        *,
        weiter_erkenner: Erkenner | None = None,
        befehle: Befehlssatz | None = None,
        zwischenmeldung_s: float = ZWISCHENMELDUNG_S,
    ) -> None:
        self._erkenner = erkenner
        self._bearbeiter = bearbeiter
        self._sprecher = sprecher
        self._anzeige = anzeige
        self._uhr = uhr
        self._weiter_erkenner = weiter_erkenner
        self._befehle = befehle
        self._zwischenmeldung_s = zwischenmeldung_s
        self.zustand = Zustand.STARTET
        self.zwischenmeldung = False
        self.messpunkte: deque[Messpunkt] = deque(maxlen=MAX_MESSPUNKTE)
        self._loop: asyncio.AbstractEventLoop | None = None
        self._aufgaben: set[asyncio.Task] = set()
        # laufende Anfrage
        self._nr = 0
        self._abbruch: Abbruchsignal | None = None
        self._text = ""
        self._erster_satz = False
        self._letzte_antwort: list[str] = []  # Sätze der letzten Antwort („Wiederholen“)
        # Ausgabe
        self._saetze: deque[str] = deque()
        self._sprechen: asyncio.Task | None = None
        self._ausgabe: asyncio.Future | None = None
        self._verworfen = False  # Ausgabe der laufenden Antwort wurde unterbrochen
        self._generation = 0  # zählt Verwerfen/Stopp; eingereihte Sprechaufrufe älterer Generation starten nicht
        # Eingang
        self._user_spricht = False
        self._offen = 0  # Äußerungen in der Erkennung
        # Zwischenmeldung
        self._zeitgeber: Zeitgeber | None = None
        self._zeitgeber_nr = 0

    # ── Eingänge ────────────────────────────────────────────────

    def bereit(self) -> None:
        """Modelle geladen, Echo-Unterdrückung eingeschwungen: ``startet → zuhoeren``."""
        self._loop = asyncio.get_running_loop()
        if self.zustand is Zustand.STARTET:
            self._setze(Zustand.ZUHOEREN)

    def melde_ereignis(self, ereignis: Ereignis) -> None:
        """Aus dem Aufnahme-Thread (``Audioeingang.bei_ereignis``)."""
        self._schleife().call_soon_threadsafe(self.ereignis, ereignis)

    def melde_aeusserung(self, aeusserung: Aeusserung) -> None:
        """Aus dem Aufnahme-Thread (``Audioeingang.bei_aeusserung``)."""
        self._schleife().call_soon_threadsafe(self.aeusserung, aeusserung)

    def ereignis(self, ereignis: Ereignis) -> None:
        if self.zustand in (Zustand.STARTET, Zustand.MUTE):
            return
        if ereignis.art == "sprachbeginn":
            self._user_spricht = True
            if self.zustand is Zustand.SPRECHEN:
                self._unterbrechen()
        elif ereignis.art == "sprachende":
            self._user_spricht = False
            # erst nach einer gleichzeitig gemeldeten Äußerung freigeben (die kommt direkt danach in die Schleife)
            self._schleife().call_soon(self._weiter_sprechen)

    def aeusserung(self, aeusserung: Aeusserung) -> None:
        if self.zustand is Zustand.STARTET:
            return
        self._user_spricht = False
        if self.zustand is Zustand.MUTE or aeusserung.im_mute:
            self._starte(self._pruefe_weiter(aeusserung))
            return
        self._messpunkt("satzende")
        self._offen += 1
        if self.zustand is Zustand.SPRECHEN:
            self._unterbrechen()
        self._setze(Zustand.ERKENNEN)
        self._zeitgeber_starten()
        self._starte(self._erkenne(aeusserung))

    def mute(self) -> None:
        """Eintritt in ``mute``: laufende Ausgabe und Anfrage werden abgebrochen (§5.1)."""
        self._anfrage_abbrechen()
        self._ausgabe_verwerfen()
        self._zwischenmeldung_aus()
        self._user_spricht = False
        self._setze(Zustand.MUTE)

    def weiter(self) -> None:
        """„Jarvis weiter“: ``mute → zuhoeren``."""
        if self.zustand is Zustand.MUTE:
            self._setze(Zustand.ZUHOEREN)

    async def stoppen(self) -> None:
        """Für das Herunterfahren: Anfrage und Ausgabe abbrechen, auf alle Aufgaben warten."""
        self._anfrage_abbrechen()
        self._ausgabe_verwerfen()
        self._zeitgeber_stoppen()
        while self._aufgaben:
            # Nur auf offene Aufgaben warten; fertige aussondern – sonst dreht die Schleife endlos, falls der
            # Rückruf zum Entfernen einmal nicht gegriffen hat (Hänger unter Last).
            offen = [a for a in self._aufgaben if not a.done()]
            self._aufgaben.intersection_update(offen)
            if offen:
                await asyncio.gather(*offen, return_exceptions=True)

    # ── Erkennen ────────────────────────────────────────────────

    async def _erkenne(self, aeusserung: Aeusserung) -> None:
        try:
            text = (await asyncio.to_thread(self._erkenner.erkenne, aeusserung.audio)).strip()
        finally:
            self._offen -= 1
        if self.zustand is Zustand.MUTE:
            return
        self._messpunkt("text")
        if not text:
            self._nach_leerem_text()
            return
        if self._befehle is not None and self._befehl(text):
            return
        laeuft = self._abbruch is not None
        if laeuft and not self._verworfen:
            anfrage = Anfrage(f"{self._text} {text}")  # neue Äußerung während „arbeiten“: beide zusammen
        else:
            anfrage = Anfrage(text, unterbrochen=self._verworfen)
        self._anfrage_abbrechen()
        self._starte_anfrage(anfrage)

    def _befehl(self, text: str) -> bool:
        """Befehle (ARCH-014) wirken lokal und ohne Modell; ``True``, wenn der Text damit erledigt ist."""
        assert self._befehle is not None
        treffer = self._befehle.erkenne(text)
        if treffer is None:
            if self._verworfen and self._befehle.verwirft(text):  # „Stopp“/„Halt“/„Moment“ nach Unterbrechung (P-16)
                self._messpunkt("verworfen")
                self._nach_leerem_text()
                return True
            return False
        self._messpunkt("befehl")
        if treffer.name == "stopp":
            self._stopp()
        elif treffer.name == "mute":
            self.mute()
        else:
            self._ausfuehren(treffer)
        return True

    def _stopp(self) -> None:
        """„Jarvis stopp“: Ausgabe beenden, Anfrage abbrechen, Antwort nicht mehr ausgeben (SWR-CORE-009)."""
        self._anfrage_abbrechen()
        self._ausgabe_verwerfen()
        self._zwischenmeldung_aus()
        self._user_spricht = False
        self._nach_leerem_text()

    def _ausfuehren(self, treffer: Treffer) -> None:
        assert self._befehle is not None
        wirkung = self._befehle.fuehre_aus(treffer, tuple(self._letzte_antwort))
        if not wirkung.sprechen:
            self._nach_leerem_text()  # laufende Anfrage und Ausgabe gehen weiter bzw. zurück zum Zuhören
            return
        self._anfrage_abbrechen()
        self._saetze.clear()
        self._saetze.extend(wirkung.sprechen)
        self._verworfen = False
        self._zwischenmeldung_aus()
        self._weiter_sprechen()

    def _nach_leerem_text(self) -> None:
        if self._offen:
            return  # weitere Äußerung noch in der Erkennung
        if (self._abbruch is not None or self._saetze) and not self._verworfen:
            self._setze(Zustand.ARBEITEN)
            self._weiter_sprechen()
        else:
            self._zwischenmeldung_aus()
            self._setze(Zustand.ZUHOEREN)

    async def _pruefe_weiter(self, aeusserung: Aeusserung) -> None:
        if self._weiter_erkenner is None:
            return
        text = await asyncio.to_thread(self._weiter_erkenner.erkenne, aeusserung.audio)
        if normalisiere(text) == _WEITER:
            self.weiter()

    # ── Bearbeiten ──────────────────────────────────────────────

    def _starte_anfrage(self, anfrage: Anfrage) -> None:
        self._nr += 1
        abbruch = Abbruchsignal()
        self._abbruch, self._text = abbruch, anfrage.text
        self._erster_satz = self._verworfen = False
        self._saetze.clear()
        self._letzte_antwort = []
        self._setze(Zustand.ARBEITEN)
        self._starte(self._bearbeite(self._nr, anfrage, abbruch))

    async def _bearbeite(self, nr: int, anfrage: Anfrage, abbruch: Abbruchsignal) -> None:
        schleife = self._schleife()

        def lauf() -> None:
            for satz in self._bearbeiter.bearbeite(anfrage, abbruch):
                if abbruch.abgebrochen:
                    break
                schleife.call_soon_threadsafe(self._satz, nr, satz)

        try:
            await asyncio.to_thread(lauf)
        except Exception as exc:  # Inhalt der Meldung kann Nutzertext enthalten: nur die Art protokollieren
            log.error("Bearbeitung fehlgeschlagen: %s", type(exc).__name__)
        if nr == self._nr:
            self._fertig()

    def _satz(self, nr: int, satz: str) -> None:
        if nr != self._nr or self._verworfen or self.zustand is Zustand.MUTE or not satz.strip():
            return
        if not self._erster_satz:
            self._erster_satz = True
            self._messpunkt("erster_satz")
            self._zwischenmeldung_aus()
        self._saetze.append(satz)
        self._letzte_antwort.append(satz)
        self._weiter_sprechen()

    def _fertig(self) -> None:
        self._abbruch = None
        self._messpunkt("antwort_fertig")
        if self.zustand is not Zustand.ERKENNEN:
            self._zwischenmeldung_aus()
        self._pruefe_ruhe()

    def _anfrage_abbrechen(self) -> None:
        if self._abbruch is not None:
            self._abbruch.abbrechen()
            self._abbruch = None
        self._nr += 1  # Sätze der alten Anfrage gelten nicht mehr

    # ── Sprechen ────────────────────────────────────────────────

    def _weiter_sprechen(self) -> None:
        if (self._sprechen is None and self._saetze and not self._verworfen and not self._user_spricht
                and not self._offen and self.zustand is not Zustand.MUTE):
            self._setze(Zustand.SPRECHEN)
            self._sprechen = self._starte(self._sprich_saetze())

    async def _sprich_saetze(self) -> None:
        try:
            while self._saetze and not self._verworfen:
                satz = self._saetze.popleft()
                self._setze(Zustand.SPRECHEN)
                self._messpunkt("sprechbeginn")
                aufruf = asyncio.to_thread(self._sprich_wenn_gueltig, satz, self._generation)
                self._ausgabe = asyncio.ensure_future(aufruf)
                await self._ausgabe
        except Exception as exc:
            log.error("Sprachausgabe fehlgeschlagen: %s", type(exc).__name__)
            self._saetze.clear()
        finally:
            self._sprechen = self._ausgabe = None
        self._weiter_sprechen()
        self._pruefe_ruhe()

    def _sprich_wenn_gueltig(self, satz: str, generation: int):
        """Läuft im Thread-Pool: ein Stopp zwischen Einreihen und Start verhindert die Ausgabe (TASK-056)."""
        if generation != self._generation:
            return None
        return self._sprecher.sprich(satz)

    def _unterbrechen(self) -> None:
        self._messpunkt("unterbrochen")
        self._ausgabe_verwerfen()
        self._setze(Zustand.ZUHOEREN)

    def _ausgabe_verwerfen(self) -> None:
        self._verworfen = True
        self._generation += 1
        self._saetze.clear()
        self._stoppe(self._ausgabe)

    def _stoppe(self, ausgabe: asyncio.Future | None) -> None:
        """Stoppt die Ausgabe; solange derselbe Sprechaufruf noch läuft, wird nachgefasst (TASK-056)."""
        self._sprecher.stopp()
        self._nachfassen(ausgabe)

    def _nachfassen(self, ausgabe: asyncio.Future | None) -> None:
        if ausgabe is not None and not ausgabe.done():
            self._schleife().call_later(STOPP_NACHFASSEN_S, self._nachgefasst, ausgabe)

    def _nachgefasst(self, ausgabe: asyncio.Future) -> None:
        # Erst prüfen, dann stoppen: eine fertige Ausgabe darf keine direkt folgende treffen (Kritiker F-03).
        if not ausgabe.done():
            self._sprecher.stopp()
            self._nachfassen(ausgabe)

    def _pruefe_ruhe(self) -> None:
        if (self._abbruch is None and self._sprechen is None and not self._saetze
                and self.zustand in (Zustand.ARBEITEN, Zustand.SPRECHEN)):
            self._setze(Zustand.ZUHOEREN)

    # ── Zwischenmeldung ─────────────────────────────────────────

    def _zeitgeber_starten(self) -> None:
        self._zeitgeber_stoppen()
        nr = self._zeitgeber_nr
        schleife = self._schleife()

        def faellig() -> None:  # beliebiger Thread (Echtzeit) bzw. der Thread, der die simulierte Uhr vorspult
            schleife.call_soon_threadsafe(self._zwischenmeldung_faellig, nr, self._uhr.jetzt())

        self._zeitgeber = self._uhr.zeitgeber(self._zwischenmeldung_s, faellig)

    def _zeitgeber_stoppen(self) -> None:
        if self._zeitgeber is not None:
            self._zeitgeber.abbrechen()
            self._zeitgeber = None
        self._zeitgeber_nr += 1

    def _zwischenmeldung_faellig(self, nr: int, zeit: datetime) -> None:
        if nr != self._zeitgeber_nr or self.zwischenmeldung:
            return  # überholt: Zeitgeber wurde abgebrochen oder neu gestartet
        self._zeitgeber = None
        self.zwischenmeldung = True
        self._messpunkt("zwischenmeldung", zeit)
        self._anzeige({"typ": "zwischenmeldung", "an": True, "text": ZWISCHENMELDUNG_TEXT})

    def _zwischenmeldung_aus(self) -> None:
        self._zeitgeber_stoppen()
        if self.zwischenmeldung:
            self.zwischenmeldung = False
            self._anzeige({"typ": "zwischenmeldung", "an": False, "text": ""})

    # ── Hilfen ──────────────────────────────────────────────────

    def _setze(self, zustand: Zustand) -> None:
        if zustand is self.zustand:
            return
        self.zustand = zustand
        self._anzeige({"typ": "zustand", "zustand": zustand.value, "thema": None, "offline": self._bearbeiter.offline})

    def _messpunkt(self, punkt: str, zeit: datetime | None = None) -> None:
        zeit = zeit or self._uhr.jetzt()
        self.messpunkte.append(Messpunkt(punkt, zeit))
        log.info("Messpunkt %s %s", punkt, zeit.isoformat(timespec="milliseconds"))

    def _schleife(self) -> asyncio.AbstractEventLoop:
        if self._loop is None:
            raise RuntimeError("Dialog.bereit() wurde noch nicht aufgerufen")
        return self._loop

    def _starte(self, coro: Coroutine) -> asyncio.Task:
        aufgabe = asyncio.ensure_future(coro)
        self._aufgaben.add(aufgabe)
        aufgabe.add_done_callback(self._aufgaben.discard)
        return aufgabe
