"""Antwortmodus der Dialogsteuerung (architecture.md §5.2): kurz, Schritt für Schritt, Gespräch.

Kürzen („kurz“ höchstens ``kurz.saetze_max`` Sätze) und Teilen („Gespräch“ höchstens ``sprechdauer_max_s``,
geschätzt über Wörter ÷ Sprechrate) wirken im Kern, nicht nur im Prompt. Jeder Moduswechsel liefert
eine lokal formulierte Ansage aus ``antwort.yaml``; die Zurufe „kürzer“, „ausführlicher“ und „Schritt für Schritt“
setzen den Modus für die nächste Antwort. Der Dialogzustand selbst (Zuhören, Sprechen …) liegt nicht hier.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from jarvis.config.schema import Antwort

MODI = ("kurz", "schritte", "gespraech")
ZURUFE = {"kuerzer": "kurz", "ausfuehrlicher": "gespraech", "schritt_fuer_schritt": "schritte"}

_KANDIDAT = re.compile(r"[.!?…]+[\"'»«“”)]*(?=\s|$)")
_ABKUERZUNGEN = frozenset({
    "bzw", "usw", "ca", "dr", "nr", "vgl", "ggf", "evtl", "etc", "inkl", "bspw", "sog", "str", "hr", "fr", "prof",
    "mio", "mrd", "min", "max", "z.b", "d.h", "u.a", "o.ä", "u.u", "s.o", "s.u", "uvm", "allg", "jh",
})


def _ist_grenze(text: str, treffer: re.Match[str]) -> bool:
    if treffer.group().startswith("."):
        wort = text[: treffer.start()].rsplit(" ", 1)[-1].lstrip("\"'„»«“(").lower()
        if wort.isdigit() or (len(wort) == 1 and wort.isalpha()) or wort in _ABKUERZUNGEN:
            return False  # Ordinalzahl „3.“, „z. B.“, „bzw.“
    nach = text[treffer.end():].lstrip()
    return not nach or not nach[0].islower()


def saetze(text: str) -> list[str]:
    """Teilt deutschen Text an Satzgrenzen (Abkürzungen und Ordinalzahlen sind keine Grenze)."""
    text = " ".join(text.split())
    aus: list[str] = []
    start = 0
    for treffer in _KANDIDAT.finditer(text):
        if _ist_grenze(text, treffer):
            aus.append(text[start: treffer.end()].strip())
            start = treffer.end()
    rest = text[start:].strip()
    if rest:
        aus.append(rest)
    return aus


def kuerze(text: str, max_saetze: int) -> tuple[str, bool]:
    teile_ = saetze(text)
    if len(teile_) <= max_saetze:
        return text, False
    return " ".join(teile_[:max_saetze]), True


def sprechdauer_s(text: str, woerter_je_minute: float) -> float:
    return len(text.split()) / woerter_je_minute * 60


def teile(text: str, max_s: float, woerter_je_minute: float) -> list[str]:
    """Fasst Sätze zu Beiträgen bis ``max_s`` zusammen; ein einzelner überlanger Satz bleibt ganz."""
    aus: list[str] = []
    aktuell = ""
    for satz in saetze(text):
        kandidat = f"{aktuell} {satz}" if aktuell else satz
        if aktuell and sprechdauer_s(kandidat, woerter_je_minute) > max_s:
            aus.append(aktuell)
            kandidat = satz
        aktuell = kandidat
    if aktuell:
        aus.append(aktuell)
    return aus


@dataclass(frozen=True)
class Ausgabe:
    """Gesprochen wird in dieser Reihenfolge: ``ansage``, je ``beitraege`` ein Beitrag, ``ansage_danach``."""

    beitraege: tuple[str, ...]
    ansage: str | None = None
    ansage_danach: str | None = None
    gekuerzt: bool = False  # Protokollvermerk


class Antwortmodus:
    def __init__(self, konf: Antwort) -> None:
        self._konf = konf
        self._modus = "kurz"
        self._vorgabe: str | None = None
        self._schritte: tuple[str, ...] = ()
        self._anzeigen: tuple[str, ...] = ()
        self._schritt: int | None = None
        self._hinweis_gegeben = False

    @property
    def modus(self) -> str:
        return self._modus

    @property
    def vorgabe(self) -> str | None:
        return self._vorgabe

    @property
    def schritt(self) -> int | None:
        return self._schritt

    @property
    def schritte_gesamt(self) -> int | None:
        return len(self._schritte) or None

    def _wechsel(self, ziel: str) -> str | None:
        if ziel == self._modus:
            return None
        self._modus = ziel
        if ziel != "schritte":
            self._schritte, self._anzeigen, self._schritt = (), (), None
        return getattr(self._konf.ansagen, ziel)

    def zuruf(self, befehl: str) -> str | None:
        """Zuruf der Befehlserkennung; gibt die Ansage zurück, wenn sich der Modus ändert."""
        try:
            ziel = ZURUFE[befehl]
        except KeyError:
            raise ValueError(f"kein Moduszuruf: {befehl!r}") from None
        self._vorgabe = ziel
        return self._wechsel(ziel)

    def _kurz(self, text: str, ansage: str | None = None, langfassung: bool = False) -> Ausgabe:
        text, gekuerzt = kuerze(text, self._konf.kurz.saetze_max)
        # Den Hinweis auf die Langfassung spricht der Kern, nicht das Modell, und nur beim ersten Mal.
        hinweis: tuple[str, ...] = ()
        if langfassung and not self._hinweis_gegeben:
            self._hinweis_gegeben = True
            hinweis = (self._konf.ansagen.langfassung,)
        return Ausgabe((text, *hinweis), ansage, gekuerzt=gekuerzt)

    def verarbeite(self, objekt: dict[str, Any]) -> Ausgabe:
        """Schema-geprüfte Modellantwort → Sprechbeiträge; der Modus folgt Vorgabe, sonst ``meta.modus``."""
        meta = objekt["meta"]
        text = objekt["sprechtext"]
        vorgabe, self._vorgabe = self._vorgabe, None
        if self._modus == "schritte" and self._schritte and vorgabe is None and meta["modus"] != "schritte":
            return self._kurz(text)  # Zwischenfrage: bleibt beim aktuellen Schritt
        ziel = vorgabe or meta["modus"]
        ansage = self._wechsel(ziel)
        if ziel == "schritte":
            schritte = meta.get("schritte") or ()
            if not schritte:
                return self._kurz(text, ansage)
            # Der Kern spricht nur Einleitung + Schritt 1, jeden Schritt höchstens ``saetze_max`` Sätze lang –
            # auch wenn das Modell weitere Schritte in den Sprechtext schreibt (Kritiker).
            grenze = self._konf.kurz.saetze_max
            gekuerzt = [kuerze(s["sprechtext"], grenze) for s in schritte]
            self._schritte = tuple(text_ for text_, _ in gekuerzt)
            self._anzeigen = tuple(s["anzeige"] for s in schritte)
            self._schritt = 1
            erster = saetze(text)[:1]
            einleitung = erster[0].strip() if erster and erster[0].strip() not in self._schritte[0] else ""
            return Ausgabe((f"{einleitung} {self._schritte[0]}".strip(),), ansage, gekuerzt=any(g for _, g in gekuerzt))
        if ziel == "gespraech":
            beitraege = teile(text, self._konf.gespraech.sprechdauer_max_s, self._konf.gespraech.woerter_je_minute)
            danach = self._wechsel("kurz") if meta["thema_abgeschlossen"] else None
            return Ausgabe(tuple(beitraege), ansage, danach)
        return self._kurz(text, ansage, langfassung=bool(objekt["anzeige"].strip()))

    def weiter(self) -> str | None:
        """Nächster Schritt (Befehl „weiter“); ohne Befehl wird nie ein weiterer Schritt gesprochen."""
        if self._schritt is None or self._schritt >= len(self._schritte):
            return None
        self._schritt += 1
        return self._schritte[self._schritt - 1]

    def zurueck(self) -> str | None:
        """Vorheriger Schritt (Befehl „zurück“ im Schrittmodus); vor Schritt 1 ändert sich nichts."""
        if self._schritt is None or self._schritt <= 1:
            return None
        self._schritt -= 1
        return self._schritte[self._schritt - 1]

    def nochmal(self) -> str | None:
        """Aktueller Schritt noch einmal („nochmal“ im Schrittmodus)."""
        return None if self._schritt is None else self._schritte[self._schritt - 1]

    def gehe_zu(self, nr: int) -> str | None:
        """„Schritt n“: springt zu Schritt ``nr`` (1-basiert); gibt es ihn nicht, ändert sich nichts."""
        if self._schritt is None or not 1 <= nr <= len(self._schritte):
            return None
        self._schritt = nr
        return self._schritte[nr - 1]

    def schrittliste(self) -> dict[str, Any] | None:
        """Inhalt der IPC-Nachricht ``schritte`` (Schrittansicht); ``None`` außerhalb des Schrittmodus."""
        if self._schritt is None:
            return None
        eintraege = [{"nr": i, "anzeige": a, "erledigt": i < self._schritt} for i, a in enumerate(self._anzeigen, 1)]
        return {"eintraege": eintraege, "aktuell": self._schritt}

    def fertig(self) -> str | None:
        """„fertig“/„beenden“ im Schrittmodus → zurück zu „kurz“ mit Ansage."""
        if self._modus != "schritte":
            return None
        return self._wechsel("kurz")

    def meldung(self) -> dict[str, Any]:
        """Inhalt der IPC-Nachricht ``modus`` für die Statusleiste (``docs/ipc-api.md``)."""
        return {"typ": "modus", "modus": self._modus, "schritt": self._schritt, "schritte_gesamt": self.schritte_gesamt}
