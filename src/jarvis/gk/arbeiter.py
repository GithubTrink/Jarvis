"""Der Arbeiter (TASK-119): nimmt Aufträge aus dem Auftragsordner, plant mit dem Modell und führt den Plan über den
Schreiber aus. In diesem Ticket gibt es nur ein Fake-Modell; Netzzugriff und Schlüssel kommen mit TASK-120.

Er schreibt nur unter ``<wurzel>/gk/`` und über den Schreiber (ARCH-054) in den Vault.
"""

from __future__ import annotations

import logging
import re
import threading
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from jarvis.config.schema import KiAufbewahrung
from jarvis.core.aufbewahrung import Aufbewahrung
from jarvis.core.gedaechtnis import schreibe_verlauf, uebernehme
from jarvis.core.gedaechtnis_schreiber import Lauf, Schreiber, SchreiberFehler, slug
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.notbremse import Notbremse
from jarvis.core.tags import TagRegister
from jarvis.core.themen import Themenverzeichnis, schreibe_hub
from jarvis.core.uhr import Uhr
from jarvis.gk.datenklassen import Freigabe
from jarvis.gk.pflegehinweise import bindung_aus_hinweisen
from jarvis.gk.sperre import Instanzsperre
from jarvis.gk.statistik import SCHWELLE, Tagstatistik
from jarvis.gk.tagpflege import ART as TAGPFLEGE
from jarvis.gk.tagpflege import ERLAUBTE_OPERATIONEN as TAGPFLEGE_OPERATIONEN
from jarvis.gk.tagpflege import Tagpflege
from jarvis.gk.themenpflege import ART as THEMENPFLEGE
from jarvis.gk.themenpflege import ERLAUBTE_OPERATIONEN, Themenpflege
from jarvis.gk.zaehler import naechster_tag_utc
from jarvis.sec.schwaerzung import Schwaerzer

log = logging.getLogger("jarvis.gk")

HERZSCHLAG_S = 30.0
# Operationen, die ein Plan zu einem Abschnitt ausführen darf (TASK-145, SEC-F-12); alles andere weist der Schreiber
# einzeln ab und vermerkt es im Journal. Für die Themenpflege gilt ``ERLAUBTE_OPERATIONEN``.
ABSCHNITT_OPERATIONEN = ("thema_anlegen", "fakt_hinzufuegen", "profil_ergaenzen")
FAKT_SCHWELLE = 10  # Vorgabe: mehr Fakt-Operationen je Lauf lösen eine Meldung aus (TASK-164, SEC-F-71)
FAKT_OPERATIONEN = ("fakt_veraltet", "fakt_verschieben")
_OFFEN = object()  # „Plan noch nicht erstellt“ (``None`` heißt: kein Modell verfügbar)
Planer = Callable[[dict], "dict | None"]  # Auftrag → Plan {"operationen": [...]}; ``None`` = kein Modell verfügbar


def fake_planer(auftrag: dict) -> dict:
    """Test-Plan ohne Modell: ein Thema aus der Zusammenfassung und je ein Fakt je Merkpunkt."""
    if auftrag.get("art") in (THEMENPFLEGE, TAGPFLEGE):
        return {"operationen": []}
    zusammen = " ".join(str(auftrag.get("zusammenfassung", "")).split())
    titel = re.split(r"(?<=[.!?])\s", zusammen, maxsplit=1)[0].rstrip(".!?")[:60].strip() or "Gespräch"
    if not slug(titel):
        titel = "Gespräch"
    quelle = f"a-{auftrag['id']}"
    operationen = [{"op": "thema_anlegen", "ref": "t1", "titel": titel, "tags": [], "kurz": zusammen[:300] or titel}]
    operationen += [{"op": "fakt_hinzufuegen", "thema": "t1", "text": " ".join(str(m).split())[:300], "quelle": quelle}
                    for m in auftrag.get("merken", []) if str(m).strip()]
    return {"operationen": operationen}


class Arbeiter:
    def __init__(self, wurzel: Path, uhr: Uhr, planer: Planer, *, name: str = "arbeiter", modell: str = "fake",
                 nutzer: str = "stefan", schwaerzer: Schwaerzer | None = None, schwelle: float = SCHWELLE,
                 freigabe: Freigabe | None = None, betriebsart: str = "auto",
                 fakt_schwelle: int = FAKT_SCHWELLE, aufbewahrung: KiAufbewahrung | None = None) -> None:
        self._wurzel = Path(wurzel)
        self._fakt_schwelle = fakt_schwelle
        self._uhr = uhr
        self._planer = planer
        self.name = name
        self._nutzer = nutzer
        self._schreiber = Schreiber(self._wurzel, uhr, schwaerzer or Schwaerzer(), modell=modell, nutzer=nutzer,
                                    betriebsart=betriebsart, fristen=aufbewahrung)
        self._auftraege = Auftragsordner(self._wurzel / "gk", uhr)
        self._notbremse = Notbremse(self._wurzel / "gk", uhr)
        self._letzter_herzschlag: datetime | None = None
        self.statistik = Tagstatistik(self._wurzel, uhr, schwelle=schwelle,
                                     wortlaut_tage=(aufbewahrung or KiAufbewahrung()).wortlaut_tage)
        self.themenpflege = Themenpflege(self._wurzel, uhr, self._schreiber, self._auftraege, self.statistik,
                                         freigabe or Freigabe())
        self.tagpflege = Tagpflege(self._wurzel, uhr, self._schreiber, self._auftraege)
        self.aufbewahrung = Aufbewahrung(self._wurzel, uhr, schreiber=self._schreiber,
                                         melde=self._auftraege.hinweis_schreiben,
                                         gleiche_ab=(self.statistik.aktualisiere,))

    def herzschlag(self) -> None:
        self._auftraege.herzschlag_schreiben()
        self._letzter_herzschlag = self._uhr.jetzt()

    def nimm_naechsten(self) -> dict | None:
        return self._auftraege.nimm()

    def liefere(self, auftrag: dict, ergebnis: dict) -> bool:
        return self._auftraege.liefere(str(auftrag["id"]), ergebnis)

    def bearbeite(self, auftrag: dict, plan: dict | None | object = _OFFEN) -> None:
        if plan is _OFFEN:
            plan = self._planer(auftrag)
        if plan is None:
            self.liefere(auftrag, {"status": "kein_modell"})
            return
        tag, nr = str(auftrag["tag"]), int(auftrag["nr"])
        jetzt = datetime.fromisoformat(str(auftrag["ts"]))
        with self._schreiber.lauf() as lauf:
            # Unter der Sperre prüfen: Hat der Kern den Auftrag nach der Frist zurückgeholt, schreibt nur er (SEC-F-04).
            if not self._auftraege.haelt(str(auftrag["id"])):
                log.warning("Auftrag nicht mehr gehalten, nichts geschrieben")
                return
            schreibe_verlauf(lauf, self._wurzel, tag, jetzt, str(auftrag["zusammenfassung"]), nr)
            uebernehme(lauf, self._nutzer, tag, jetzt, [str(m) for m in auftrag.get("merken", [])], "arbeiter",
                       str(auftrag["id"]))
            ergebnisse = lauf.fuehre_aus(list(plan.get("operationen", [])), {f"a-{auftrag['id']}"},
                                         erlaubt=ABSCHNITT_OPERATIONEN)
            themen = Themenverzeichnis(self._wurzel).alle()
            schreibe_hub(lauf, themen, jetzt.date().isoformat())  # Themenliste (TASK-122)
            bestanden = self._pruefe_nach_schreiben(lauf)
        if not bestanden:  # ganzer Lauf zurückgenommen: der Kern übernimmt nach dem bisherigen Verfahren
            self.liefere(auftrag, {"status": "kein_modell"})
            return
        self.liefere(auftrag, {"status": "ok", "operationen": [{"op": e.op, "status": e.status} for e in ergebnisse]})

    def _pruefe_nach_schreiben(self, lauf: Lauf) -> bool:
        """Prüflauf (TASK-130): jede geschriebene Datei neu lesen und prüfen; bei einem Fehler den ganzen Lauf
        zurücknehmen und die Anzeige informieren. ``True``, wenn alles bestanden ist."""
        fehler = lauf.pruefe_geschriebene()
        if not fehler:
            return True
        try:
            ergebnis = lauf.zuruecknehmen(lauf.id)
        except SchreiberFehler as exc:
            log.error("Rücknahme nach fehlgeschlagener Prüfung nicht möglich: %s", type(exc).__name__)
            self._auftraege.hinweis_schreiben("Gedächtnis: Die Prüfung nach dem Schreiben ist fehlgeschlagen, der Lauf "
                                              "konnte nicht zurückgenommen werden. Es gilt das bisherige Verfahren; "
                                              "der Mensch sollte die Dateien prüfen.")
            return False
        teil = (f" {len(ergebnis.konflikte)} von Hand geänderte Datei(en) blieben unangetastet."
                if ergebnis.konflikte else "")
        self._auftraege.hinweis_schreiben("Gedächtnis: Die Prüfung nach dem Schreiben ist fehlgeschlagen, der Lauf "
                                          f"wurde zurückgenommen.{teil} Es gilt das bisherige Verfahren.")
        return False

    def _bremse(self) -> bool:
        """Notbremse (TASK-130): heute abgeschaltet? Die Meldung an die Anzeige kommt genau einmal."""
        if not self._notbremse.aktiv():
            return False
        if self._notbremse.melde_einmal():
            self._auftraege.hinweis_schreiben("Gedächtnis-KI: Notbremse ausgelöst (mehr als zwei Rücknahmen heute). "
                                              "Der Arbeiter ist bis morgen abgeschaltet, es gilt das bisherige "
                                              "Verfahren.")
        return True

    def lauf_einmal(self) -> int:
        """Ein Durchgang: Herzschlag, dann alle offenen Aufträge; Anzahl der bearbeiteten Aufträge."""
        self.herzschlag()
        self._pflege_anstossen(self.aufbewahrung.taeglich)  # ohne Modell: gilt auch bei Notbremse
        if self._bremse():  # Aufträge bleiben liegen und gehen über die Frist in den Rückfall
            return 0
        anzahl = 0
        self._auftraege.hole_zurueckgestellte()
        self._pflege_anstossen(self.themenpflege.nachts)
        self._pflege_anstossen(self.tagpflege.taeglich)
        while not self._bremse() and (auftrag := self.nimm_naechsten()) is not None:
            self.herzschlag()  # je Auftrag: ein langsames Modell darf den Herzschlag nicht verstreichen lassen
            if auftrag.get("art") in (THEMENPFLEGE, TAGPFLEGE):
                self._bearbeite_themenpflege(auftrag)
                anzahl += 1
                continue
            gruppe = [auftrag, *self._auftraege.nimm_tag(str(auftrag.get("tag")))]
            plaene = self._plane(gruppe)
            for a in gruppe:
                self.herzschlag()
                if self._bremse():  # Notbremse mitten in der Gruppe: der Rest bleibt liegen (Rückfall über die Frist)
                    break
                try:
                    self.bearbeite(a, plaene.get(str(a["id"])))
                except Exception as exc:  # ein kaputter Auftrag stoppt den Arbeiter nicht; der Kern holt ihn zurück
                    log.error("Auftrag fehlgeschlagen: %s", type(exc).__name__)
                anzahl += 1
            self._pflege_anstossen(self.themenpflege.nach_abschnitt)
        return anzahl

    def _pflege_anstossen(self, erzeuge: Callable[[], bool]) -> None:
        try:
            erzeuge()
        except Exception as exc:  # die Pflege ist nachrangig: sie darf den Arbeiter nie stoppen
            log.error("Pflege nicht angestoßen: %s", type(exc).__name__)

    def _bearbeite_themenpflege(self, auftrag: dict) -> None:
        """Plan des Modells für die Themenpflege; nur die vier erlaubten Operationen werden ausgeführt.

        Ohne Plan (Tageszähler erreicht, kein Modell) wird der Auftrag bis zum nächsten UTC-Tag zurückgestellt."""
        try:
            plan = self._planer(auftrag)
        except Exception as exc:
            log.error("Planung der Themenpflege fehlgeschlagen: %s", type(exc).__name__)
            self.liefere(auftrag, {"status": "fehler"})
            return
        if plan is None:
            self._auftraege.stelle_zurueck(auftrag, naechster_tag_utc(self._uhr.jetzt()))
            return
        operationen = [o for o in plan.get("operationen", []) if isinstance(o, dict)]
        with self._schreiber.lauf() as lauf:
            if not self._auftraege.haelt(str(auftrag["id"])):
                return
            if auftrag.get("art") == TAGPFLEGE:  # Tag-Pflege (TASK-126): nur Register; ``Tags.md`` folgt daraus
                register = TagRegister(self._wurzel / "brain", self._uhr)
                lauf.uebernimm_tag_handaenderungen(register)  # ``fest`` des Menschen gilt vor dem Plan (SEC-F-53)
                ergebnisse = lauf.fuehre_aus(operationen, set(), erlaubt=TAGPFLEGE_OPERATIONEN)
                lauf.schreibe_tags_uebersicht(register)
            else:
                bindung = bindung_aus_hinweisen(auftrag.get("hinweise"), Themenverzeichnis(self._wurzel).alle())
                ergebnisse = lauf.fuehre_aus(operationen, set(), erlaubt=ERLAUBTE_OPERATIONEN, bindung=bindung)
                schreibe_hub(lauf, Themenverzeichnis(self._wurzel).alle(), self._uhr.jetzt().date().isoformat())
            bestanden = self._pruefe_nach_schreiben(lauf)
            fakten = sum(1 for e in ergebnisse if e.op in FAKT_OPERATIONEN and e.status == "ok")
            melden = bestanden and fakten > self._fakt_schwelle
            if melden:
                lauf.vermerke("meldung", "viele_faktoperationen")
        if not bestanden:
            self.liefere(auftrag, {"status": "fehler"})
            return
        if melden:  # Meldung statt Bindung: der Mensch erfährt es, die Operationen sind gelaufen (PO 2026-12-20)
            self._auftraege.hinweis_schreiben(
                f"Gedächtnis-KI: Ein Lauf hat {fakten} Fakten als veraltet markiert oder verschoben "
                f"(Schwelle {self._fakt_schwelle}). Bitte die Themen prüfen; der Lauf lässt sich zurücknehmen.")
        self.liefere(auftrag, {"status": "ok", "operationen": [{"op": e.op, "status": e.status} for e in ergebnisse]})

    def _plane(self, gruppe: list[dict]) -> dict[str, dict | None]:
        """Pläne für die Aufträge eines Tages; mehrere gehen in einen Aufruf, wenn der Planer bündeln kann."""
        buendeln = getattr(self._planer, "plane_mehrere", None)
        try:
            if buendeln is not None and len(gruppe) > 1:
                return buendeln(gruppe)
            return {str(a["id"]): self._planer(a) for a in gruppe}
        except Exception as exc:  # ein Fehler im Planer heißt „kein Plan“: der Kern übernimmt
            log.error("Planung fehlgeschlagen: %s", type(exc).__name__)
            return {}

    def schleife(self, stopp: threading.Event, takt_s: float = 5.0) -> None:
        sperre = Instanzsperre(self._wurzel / "gk")  # SEC-F-19: höchstens ein Arbeiter je Ordner
        if not sperre.halte():
            log.error("Ein anderer Arbeiter läuft bereits für diesen Ordner; diese Instanz beendet sich")
            return
        try:
            self._schleife(stopp, takt_s)
        finally:
            sperre.gib_frei()

    def _schleife(self, stopp: threading.Event, takt_s: float) -> None:
        while not stopp.is_set():
            if (self._letzter_herzschlag is None
                    or (self._uhr.jetzt() - self._letzter_herzschlag).total_seconds() >= HERZSCHLAG_S):
                self.herzschlag()
            self.lauf_einmal()
            stopp.wait(takt_s)
