"""Dateiausgabe (TASK-118, ARCH-051, SIC-13/-14): die Langfassung einer Antwort als Datei im Ausgabeordner.

Das Modell liefert höchstens Titel und Format; Pfad, Dateiname und Inhalt bestimmt allein der Kern. Regeln:
- Die Wurzel (``ausgabe.ordner``) wird nie angelegt, nur der Monatsordner ``JJJJ-MM``; Verknüpfungen als Wurzel oder
  Monatsordner werden abgelehnt.
- Der Dateiname entsteht aus Datum, Uhrzeit und dem auf ``a-z 0-9 ä ö ü ß -`` reduzierten Titel.
- Nur neue Dateien: der Name wird mit ``O_CREAT|O_EXCL|O_NOFOLLOW`` belegt, bei Treffer folgt ``-2``, ``-3`` …
  Der Inhalt geht über eine temporäre Datei (fsync) per Umbenennen an den Platz.
- Positivliste der Formate; ausführbare und aktive Endungen sind fest gesperrt.
- Der Inhalt läuft durch den Schwärzer; das Journal (``ausgabe/journal.jsonl``) enthält nie Inhalt.
- PDF (TASK-127): Der geschwärzte Text geht an einen kurzlebigen Hilfsprozess (``jarvis.core.pdf``); schlägt er fehl,
  wird vor dem Reservieren des Namens abgebrochen – es bleibt keine Teildatei zurück.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from jarvis.config.schema import AusgabeKonf
from jarvis.core.pdf import PdfErzeuger, PdfFehler
from jarvis.core.uhr import Uhr
from jarvis.sec.schwaerzung import Schwaerzer

log = logging.getLogger("jarvis.ausgabe")

GESPERRTE_ENDUNGEN = frozenset({
    "sh", "bash", "zsh", "py", "pyw", "desktop", "html", "htm", "xhtml", "js", "mjs", "exe", "bat", "cmd", "com",
    "jar", "svg", "php", "pl", "rb", "ps1", "vbs", "msi", "dll", "so", "appimage", "service", "timer",
})
NAME_MAX = 60
TITEL_MAX = 80
# Format → Endung; erlaubt ist davon, was die Positivliste nennt
ENDUNG = {"md": "md", "pdf": "pdf", "txt": "txt", "csv": "csv"}


class AusgabeFehler(Exception):
    """Es wurde nichts geschrieben; ``meldung`` ist für den Nutzer gesprochen gedacht."""

    def __init__(self, meldung: str) -> None:
        super().__init__(meldung)
        self.meldung = meldung


@dataclass(frozen=True)
class Geschrieben:
    pfad: Path
    bytes: int
    sha256: str


def dateiname_aus_titel(titel: str) -> str:
    """Reduziert auf ``a-z 0-9 ä ö ü ß -`` (1–60 Zeichen); leer → ``notiz``."""
    klein = str(titel).lower()
    rein = re.sub(r"[^a-z0-9äöüß]+", "-", klein).strip("-")[:NAME_MAX].strip("-")
    return rein or "notiz"


def _kopfzeile(text: str) -> str:
    return " ".join(str(text).split())[:TITEL_MAX]


class Ausgabe:
    def __init__(self, konf: AusgabeKonf, wurzel: Path | None, uhr: Uhr, schwaerzer: Schwaerzer | None = None,
                 pdf_erzeuger: Callable[[str], bytes] | None = None) -> None:
        self._konf = konf
        self._pdf = pdf_erzeuger or PdfErzeuger(zeitlimit_s=konf.pdf_zeitlimit_s)
        self._uhr = uhr
        self._schwaerzer = schwaerzer or Schwaerzer()
        self._daten = None if wurzel is None else Path(wurzel) / "ausgabe"
        self._immer = False

    @property
    def ordner(self) -> Path:
        return Path(self._konf.ordner).expanduser()

    @property
    def befehl_woerter(self) -> tuple[str, ...]:
        return self._konf.befehl_woerter

    @property
    def befehl_woerter_pdf(self) -> tuple[str, ...]:
        return self._konf.befehl_woerter_pdf

    # ── Erlaubnis (SIC-08: einmal fragen, dann merken) ──────────

    @property
    def erlaubt(self) -> bool:
        if self._konf.immer_erlaubt or self._immer:
            return True
        datei = None if self._daten is None else self._daten / "erlaubnis.json"
        try:
            return datei is not None and json.loads(datei.read_text(encoding="utf-8")).get("immer") is True
        except (OSError, ValueError, AttributeError):
            return False

    def erlaube_immer(self) -> None:
        self._immer = True
        if self._daten is None:
            return
        try:
            self._daten.mkdir(parents=True, exist_ok=True)
            (self._daten / "erlaubnis.json").write_text(json.dumps({"immer": True}), encoding="utf-8")
        except OSError as exc:
            log.error("Erlaubnis nicht gespeichert: %s", type(exc).__name__)

    # ── Schreiben ───────────────────────────────────────────────

    def schreibe(self, titel: str, format: str, markdown: str, quelle: str) -> Geschrieben:  # noqa: A002
        fmt = str(format)
        if fmt not in self._konf.formate or fmt not in ENDUNG or ENDUNG[fmt] in GESPERRTE_ENDUNGEN:
            raise AusgabeFehler("Dieses Format schreibe ich nicht.")
        jetzt = self._uhr.jetzt()
        zeit = jetzt.isoformat(timespec="seconds")
        if fmt == "pdf":
            daten = self._pdf_daten(titel, markdown, zeit)
        elif fmt in ("txt", "csv"):  # reiner Text ohne Kopfzeilen, nur geschwärzt
            daten = self._schwaerzer.schwaerze(markdown.rstrip("\n") + "\n").encode("utf-8")
        else:
            daten = self._inhalt(titel, markdown, zeit).encode("utf-8")
        if self._konf.max_bytes and len(daten) > self._konf.max_bytes:
            raise AusgabeFehler("Die Datei wäre zu groß, ich habe nichts gespeichert.")
        monat = self._monatsordner(f"{jetzt:%Y-%m}")
        self._pruefe_grenzen(monat, f"{jetzt:%Y-%m-%d}_", len(daten))
        basis = f"{jetzt:%Y-%m-%d}_{jetzt:%H%M}_{dateiname_aus_titel(titel)}"
        pfad = self._reserviere(monat, basis, ENDUNG[fmt])
        temp = monat / f".teil-{secrets.token_hex(6)}"
        try:
            self._schreibe_datei(temp, daten)
            os.replace(temp, pfad)
        except OSError as exc:
            self._raeume(temp, pfad)
            log.error("Datei nicht geschrieben: %s", type(exc).__name__)
            raise AusgabeFehler("Das Speichern hat nicht geklappt, ich habe nichts gespeichert.") from exc
        ergebnis = Geschrieben(pfad, len(daten), hashlib.sha256(daten).hexdigest())
        self._journal(jetzt.isoformat(), ergebnis, fmt, quelle)
        return ergebnis

    def _inhalt(self, titel: str, markdown: str, zeit: str) -> str:
        titelzeile = json.dumps(_kopfzeile(titel), ensure_ascii=False)
        kopf = ["---", "quelle: Jarvis", f"erstellt: {zeit}", f"titel: {titelzeile}", "---", "", ""]
        return self._schwaerzer.schwaerze("\n".join(kopf) + markdown.rstrip("\n") + "\n")

    def _pdf_daten(self, titel: str, markdown: str, zeit: str) -> bytes:
        """Geschwärzter Text → Hilfsprozess → PDF-Bytes (Titel als Überschrift, Zeitangabe am Ende)."""
        text = self._schwaerzer.schwaerze(f"# {_kopfzeile(titel)}\n\n{markdown.strip()}\n\n---\n\n*Jarvis · {zeit}*\n")
        try:
            return self._pdf(text)
        except PdfFehler as exc:
            log.error("PDF nicht erzeugt: %s", exc)
            raise AusgabeFehler("Das PDF konnte ich nicht erstellen, ich habe nichts gespeichert.") from exc

    def _monatsordner(self, name: str) -> Path:
        wurzel = self.ordner
        try:
            if wurzel.is_symlink() or not wurzel.is_dir():
                raise AusgabeFehler("Der Ausgabeordner ist nicht erreichbar, ich habe nichts gespeichert.")
            monat = wurzel / name
            if monat.is_symlink():
                raise AusgabeFehler("Der Monatsordner ist eine Verknüpfung, ich habe nichts gespeichert.")
            if not monat.exists():
                monat.mkdir()  # nur diese Ebene, nie die Wurzel
            elif not monat.is_dir():
                raise AusgabeFehler("Der Monatsordner ist nicht nutzbar, ich habe nichts gespeichert.")
        except OSError as exc:
            raise AusgabeFehler("Der Ausgabeordner ist nicht erreichbar, ich habe nichts gespeichert.") from exc
        return monat

    def _pruefe_grenzen(self, monat: Path, tagespraefix: str, neu: int) -> None:
        """Optionale Grenzen (0 = keine): Dateien je Tag und Gesamtgröße des Ausgabeordners."""
        k = self._konf
        try:
            if k.max_dateien_tag:
                heute = sum(1 for p in monat.iterdir() if p.name.startswith(tagespraefix) and p.is_file())
                if heute >= k.max_dateien_tag:
                    raise AusgabeFehler("Für heute ist die Grenze an Dateien erreicht, ich habe nichts gespeichert.")
            if k.max_ordner_bytes:
                belegt = sum(p.stat().st_size for p in self.ordner.rglob("*") if p.is_file() and not p.is_symlink())
                if belegt + neu > k.max_ordner_bytes:
                    raise AusgabeFehler("Der Ausgabeordner wäre zu voll, ich habe nichts gespeichert.")
        except OSError as exc:
            raise AusgabeFehler("Der Ausgabeordner ist nicht lesbar, ich habe nichts gespeichert.") from exc

    @staticmethod
    def _reserviere(monat: Path, basis: str, endung: str) -> Path:
        """Belegt einen neuen Namen (``O_EXCL``, ohne Verknüpfungen zu folgen); ``-2``, ``-3`` bei Treffer."""
        for n in range(1, 1000):
            pfad = monat / (f"{basis}.{endung}" if n == 1 else f"{basis}-{n}.{endung}")
            try:
                os.close(os.open(pfad, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644))
            except FileExistsError:
                continue
            except OSError as exc:
                raise AusgabeFehler("Das Speichern hat nicht geklappt, ich habe nichts gespeichert.") from exc
            return pfad
        raise AusgabeFehler("Es gibt zu viele gleiche Namen, ich habe nichts gespeichert.")

    @staticmethod
    def _schreibe_datei(pfad: Path, daten: bytes) -> None:
        fd = os.open(pfad, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "wb") as datei:
            datei.write(daten)
            datei.flush()
            os.fsync(datei.fileno())

    @staticmethod
    def _raeume(temp: Path, reserviert: Path) -> None:
        for pfad in (temp, reserviert):
            try:
                if pfad.is_file() and not pfad.is_symlink() and (pfad == temp or pfad.stat().st_size == 0):
                    pfad.unlink()
            except OSError:
                pass

    def _journal(self, zeit: str, e: Geschrieben, fmt: str, quelle: str) -> None:
        if self._daten is None:
            return
        eintrag = {"zeit": zeit, "datei": f"{e.pfad.parent.name}/{e.pfad.name}", "format": fmt, "bytes": e.bytes,
                   "sha256": e.sha256, "quelle": quelle}
        try:
            self._daten.mkdir(parents=True, exist_ok=True)
            with (self._daten / "journal.jsonl").open("a", encoding="utf-8") as datei:
                datei.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
        except OSError as exc:
            log.error("Ausgabejournal nicht geschrieben: %s", type(exc).__name__)
