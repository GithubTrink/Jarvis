"""Dateiausgabe (TASK-118, ARCH-051, SIC-13/-14): die Langfassung einer Antwort als Datei im Ausgabeordner.

Das Modell liefert höchstens Titel und Format; Pfad, Dateiname und Inhalt bestimmt allein der Kern. Regeln:
- Die Wurzel (``ausgabe.ordner``) wird nie angelegt, nur der Monatsordner ``JJJJ-MM``; Verknüpfungen als Wurzel oder
  Monatsordner werden abgelehnt. Beide werden als Verzeichnis ohne Verknüpfung geöffnet (``O_DIRECTORY|O_NOFOLLOW``);
  alle weiteren Schritte laufen relativ zu diesem Deskriptor (``dir_fd``), ein späterer Austausch lenkt nicht um
  (TASK-144). Nach dem Umbenennen wird das Verzeichnis mit ``fsync`` gesichert.
- Der Dateiname entsteht aus Datum, Uhrzeit und dem auf ``a-z 0-9 ä ö ü ß -`` reduzierten Titel.
- Nur neue Dateien: der Name wird mit ``O_CREAT|O_EXCL|O_NOFOLLOW`` belegt, bei Treffer folgt ``-2``, ``-3`` …
  Der Inhalt geht über eine temporäre Datei (fsync) per Umbenennen an den Platz.
- Positivliste der Formate; ausführbare und aktive Endungen sind fest gesperrt.
- Der Inhalt läuft durch den Schwärzer; das Journal (``ausgabe/journal.jsonl``) enthält nie Inhalt.
- PDF (TASK-127): Der geschwärzte Text geht an einen kurzlebigen Hilfsprozess (``jarvis.core.pdf``); schlägt er fehl,
  wird vor dem Reservieren des Namens abgebrochen – es bleibt keine Teildatei zurück. Ist ``md`` in der Positivliste,
  legt der Kern stattdessen Markdown ab und meldet es (``Geschrieben.ersatz``, DEC-008, Konzept FF-14).
- CSV: Zellen, die in irgendeiner Lesart (Trennzeichen ``, ; Tab |``) mit ``= + - @`` beginnen, bekommen ein ``'``
  vor das Formelzeichen (Formelschutz, csv-Modul, TASK-148).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import logging
import os
import re
import secrets
import stat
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
ENDUNG = {"md": "md", "pdf": "pdf", "txt": "txt", "csv": "csv", "json": "json", "yaml": "yaml"}
_REINER_TEXT = ("txt", "csv", "json", "yaml")
_FORMEL = "=+-@"
_ZEILENENDE = "\n\r"
# führende „unsichtbare“ Zeichen einer Zelle (SEC-F-79): BOM, NBSP, Nullbreite (U+200B..200D, U+2060), VT, FF, weicher
# Bindestrich, Unicode-Leerraum (U+2000..200A, 202F, 205F, 3000, 1680, 180E, 85, 2028/2029)
_LEER = (" \t\ufeff\u00a0\u200b\u200c\u200d\u2060\u3000\x0b\x0c\u00ad\x85\u2000\u2001\u2002\u2003\u2004\u2005\u2006"
         "\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u1680\u180e")
_ZELLGRENZE = ",;\t|\n\r"
_TRENNER = (",", ";", "\t", "|")
_ZAHL = re.compile(r"[-+]?\d+(?:[.,]\d+)?")
# ``=,1``, ``+,5*2``: Formel mit Dezimalkomma; ``-,5,7`` (Zelle ``-`` vor einer Zahl) bleibt unverändert
_DEZIMALFORMEL = re.compile(r"=,\d|[+\-@],\d+[^\d,;|\s.]")
_VERZ = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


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
    ersatz: bool = False  # PDF ging nicht, abgelegt wurde Markdown (DEC-008)


def dateiname_aus_titel(titel: str) -> str:
    """Reduziert auf ``a-z 0-9 ä ö ü ß -`` (1–60 Zeichen); leer → ``notiz``."""
    klein = str(titel).lower()
    rein = re.sub(r"[^a-z0-9äöüß]+", "-", klein).strip("-")[:NAME_MAX].strip("-")
    return rein or "notiz"


def _zellanfaenge(text: str, kandidaten: list[int], marke: str, zitiert: frozenset[int] = frozenset()) -> set[int]:
    """Welche Kandidaten (Positionen eines Formelzeichens) stehen in irgendeiner Lesart am Anfang einer Zelle?

    Vor jeden Kandidaten kommt ``marke``; das csv-Modul liest den Text mit jedem Trennzeichen, mit und ohne
    ``skipinitialspace``. Beginnt eine gelesene Zelle (nach Leerraum) mit der Marke, ist der Kandidat ein Zellanfang.
    Die Marken bleiben in Lesereihenfolge; so wird die Zelle dem Kandidaten zugeordnet, ohne Positionen zu verfolgen.
    Steht der Kandidat direkt hinter einem Anführungszeichen (``zitiert``), sind Zeilenumbruch, Tab und Trennzeichen
    Zellinhalt: dann wird die ganze Zelle geprüft und nicht an der ersten Zellgrenze abgeschnitten (SEC-F-77).
    """
    gefunden: set[int] = set()
    markiert: list[str] = []
    letzte = 0
    for p in kandidaten:
        markiert.append(text[letzte:p])
        markiert.append(marke)
        letzte = p
    markiert.append(text[letzte:])
    voll = "".join(markiert)
    for trenner in _TRENNER:
        for skip in (False, True):
            nummer = 0  # Zahl der Marken in den bisher gelesenen Zellen = Index des nächsten Kandidaten
            try:
                for zeile in csv.reader(io.StringIO(voll, newline=""), delimiter=trenner, skipinitialspace=skip):
                    for zelle in zeile:
                        anzahl = zelle.count(marke)
                        if anzahl and zelle.lstrip(_LEER).startswith(marke):
                            rest = zelle.replace(marke, "").lstrip(_LEER)
                            if kandidaten[nummer] in zitiert:
                                teil = rest
                            else:
                                # Tab bleibt Zellinhalt: in den Lesarten mit anderem Trenner ist ``=<Tab>x`` eine Formel
                                teil = re.split(r"[,;|\r\n]", rest, maxsplit=1)[0]
                            # ``=,1`` ist mit Dezimalkomma eine Formel (SEC-F-87)
                            if (len(teil) > 1 and not _ZAHL.fullmatch(teil)) or _DEZIMALFORMEL.match(rest):
                                gefunden.add(kandidaten[nummer])
                        nummer += anzahl
            except csv.Error:  # z. B. zu große Zelle: im Zweifel alle Kandidaten schützen
                return set(kandidaten)
    return gefunden


def entschaerfe_csv(text: str) -> str:
    """Stellt Zellen, die wie eine Formel beginnen, ein ``'`` voran (Tabellenkalkulation führt sonst Formeln aus).

    Lesart-unabhängig (TASK-148): Der Text wird mit dem csv-Modul für jedes Trennzeichen (``,`` ``;`` Tab ``|``) mit und
    ohne ``skipinitialspace`` gelesen. Beginnt in irgendeiner Lesart eine Zelle nach Leerraum (Leerzeichen, Tab, BOM,
    NBSP) mit ``= + - @``, steht das ``'`` am Anfang des Leerraums vor diesem
    Zeichen (nach der letzten Zellgrenze, also auch nach einem Tabulator). Reine Zahlen (``-5``) und einzelne Zeichen
    (``-``) sowie alle anderen Zellen bleiben byte-gleich.
    """
    if text.startswith("\ufeff"):  # BOM am Dateianfang: das csv-Modul läse ``\ufeff"`` sonst als unzitiertes Feld
        rest = text.lstrip("\ufeff")
        return text[:len(text) - len(rest)] + entschaerfe_csv(rest)
    kandidaten: list[int] = []
    zitiert: set[int] = set()
    stellen: dict[int, int] = {}  # Kandidat → Einfügestelle (Anfang des führenden Leerraums nach der Zellgrenze)
    for p, c in enumerate(text):
        if c not in _FORMEL:
            continue
        q = p - 1
        while q >= 0 and text[q] in _LEER and text[q] not in _ZELLGRENZE:
            q -= 1
        if q < 0 or text[q] in _ZELLGRENZE or text[q] == '"':
            kandidaten.append(p)
            stellen[p] = q + 1
            z = p - 1
            while z >= 0 and text[z] in _LEER:  # in der zitierten Zelle ist auch ein Tab nur Inhalt
                z -= 1
            if z >= 0 and text[z] == '"':
                zitiert.add(p)
    if not kandidaten:
        return text
    marke = next((chr(c) for c in range(0xE000, 0xF8FF) if chr(c) not in text), None)
    # ohne freie Marke (unrealistisch) werden alle Kandidaten geschützt
    treffer = set(kandidaten) if marke is None else _zellanfaenge(text, kandidaten, marke, frozenset(zitiert))
    aus: list[str] = []
    letzte = 0
    for stelle in sorted(stellen[p] for p in treffer):
        aus.append(text[letzte:stelle])
        aus.append("'")
        letzte = stelle
    aus.append(text[letzte:])
    return "".join(aus)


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
        self._nie = False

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

    def _gespeichert(self) -> dict:
        datei = None if self._daten is None else self._daten / "erlaubnis.json"
        try:
            roh = json.loads(datei.read_text(encoding="utf-8")) if datei is not None else {}
        except (OSError, ValueError):
            return {}
        return roh if isinstance(roh, dict) else {}

    @property
    def erlaubt(self) -> bool:
        if self._konf.immer_erlaubt:
            return True
        if self._nie:
            return False
        return self._immer or self._gespeichert().get("immer") is True and self._gespeichert().get("nie") is not True

    @property
    def nie(self) -> bool:
        """Dauerhaft verboten („nie“); die Dauererlaubnis aus der Konfiguration gilt trotzdem (``erlaubt``)."""
        return self._nie or self._gespeichert().get("nie") is True

    def _speichere(self, werte: dict) -> None:
        if self._daten is None:
            return
        try:
            self._daten.mkdir(parents=True, exist_ok=True)
            (self._daten / "erlaubnis.json").write_text(json.dumps(werte), encoding="utf-8")
        except OSError as exc:
            log.error("Erlaubnis nicht gespeichert: %s", type(exc).__name__)

    def erlaube_immer(self) -> None:
        self._immer = True
        self._nie = False
        self._speichere({"immer": True})

    def verbiete_dauerhaft(self) -> None:
        self._immer = False
        self._nie = True
        self._speichere({"nie": True})

    # ── Schreiben ───────────────────────────────────────────────

    def schreibe(self, titel: str, format: str, markdown: str, quelle: str) -> Geschrieben:  # noqa: A002
        fmt = str(format)
        if not self._erlaubtes_format(fmt):
            raise AusgabeFehler("Dieses Format schreibe ich nicht.")
        jetzt = self._uhr.jetzt()
        zeit = jetzt.isoformat(timespec="seconds")
        ersatz = False
        if fmt == "pdf":
            try:
                daten = self._pdf_daten(titel, markdown, zeit)
            except PdfFehler as exc:
                log.error("PDF nicht erzeugt: %s", exc)
                if not self._erlaubtes_format("md"):
                    raise AusgabeFehler("Das PDF konnte ich nicht erstellen, ich habe nichts gespeichert.") from exc
                fmt, ersatz = "md", True
                daten = self._inhalt(titel, markdown, zeit).encode("utf-8")
        elif fmt in _REINER_TEXT:  # reiner Text ohne Kopfzeilen, nur geschwärzt
            text = self._schwaerzer.schwaerze(markdown.rstrip("\n") + "\n")
            daten = (entschaerfe_csv(text) if fmt == "csv" else text).encode("utf-8")
        else:
            daten = self._inhalt(titel, markdown, zeit).encode("utf-8")
        if self._konf.max_bytes and len(daten) > self._konf.max_bytes:
            raise AusgabeFehler("Die Datei wäre zu groß, ich habe nichts gespeichert.")
        name = f"{jetzt:%Y-%m}"
        wurzel_fd, monat_fd = self._oeffne_monat(name)
        try:
            monat = self.ordner / name
            self._pruefe_grenzen(wurzel_fd, monat_fd, f"{jetzt:%Y-%m-%d}_", len(daten))
            basis = f"{jetzt:%Y-%m-%d}_{jetzt:%H%M}_{dateiname_aus_titel(titel)}"
            datei = self._reserviere(monat_fd, basis, ENDUNG[fmt])
            temp = f".teil-{secrets.token_hex(6)}"
            try:
                self._schreibe_datei(monat_fd, temp, daten)
                os.replace(temp, datei, src_dir_fd=monat_fd, dst_dir_fd=monat_fd)
                os.fsync(monat_fd)  # der Verzeichniseintrag selbst muss auch auf die Platte
            except OSError as exc:
                self._raeume(monat_fd, temp, datei)
                log.error("Datei nicht geschrieben: %s", type(exc).__name__)
                raise AusgabeFehler("Das Speichern hat nicht geklappt, ich habe nichts gespeichert.") from exc
        finally:
            os.close(monat_fd)
            os.close(wurzel_fd)
        ergebnis = Geschrieben(monat / datei, len(daten), hashlib.sha256(daten).hexdigest(), ersatz)
        self._journal(jetzt.isoformat(), ergebnis, fmt, quelle)
        return ergebnis

    def _erlaubtes_format(self, fmt: str) -> bool:
        return fmt in self._konf.formate and fmt in ENDUNG and ENDUNG[fmt] not in GESPERRTE_ENDUNGEN

    def _inhalt(self, titel: str, markdown: str, zeit: str) -> str:
        titelzeile = json.dumps(_kopfzeile(titel), ensure_ascii=False)
        kopf = ["---", "quelle: Jarvis", f"erstellt: {zeit}", f"titel: {titelzeile}", "---", "", ""]
        return self._schwaerzer.schwaerze("\n".join(kopf) + markdown.rstrip("\n") + "\n")

    def _pdf_daten(self, titel: str, markdown: str, zeit: str) -> bytes:
        """Geschwärzter Text → Hilfsprozess → PDF-Bytes (Titel als Überschrift, Zeitangabe am Ende)."""
        text = self._schwaerzer.schwaerze(f"# {_kopfzeile(titel)}\n\n{markdown.strip()}\n\n---\n\n*Jarvis · {zeit}*\n")
        return self._pdf(text)  # ``PdfFehler`` behandelt ``schreibe`` (Ersatz oder Abbruch)

    def _oeffne_monat(self, name: str) -> tuple[int, int]:
        """Öffnet Wurzel und Monatsordner als Verzeichnis ohne Verknüpfung; der Monat entsteht relativ zur Wurzel."""
        nicht_erreichbar = "Der Ausgabeordner ist nicht erreichbar, ich habe nichts gespeichert."
        try:
            wurzel_fd = os.open(self.ordner, _VERZ)
        except OSError as exc:  # fehlt, ist eine Verknüpfung oder keine Verzeichnis
            raise AusgabeFehler(nicht_erreichbar) from exc
        try:
            try:
                monat_fd = os.open(name, _VERZ, dir_fd=wurzel_fd)
            except FileNotFoundError:
                os.mkdir(name, 0o755, dir_fd=wurzel_fd)  # nur diese Ebene, nie die Wurzel
                monat_fd = os.open(name, _VERZ, dir_fd=wurzel_fd)
        except OSError as exc:
            os.close(wurzel_fd)
            try:
                art = os.stat(self.ordner / name, follow_symlinks=False).st_mode
            except OSError:
                art = 0
            if stat.S_ISLNK(art):
                raise AusgabeFehler("Der Monatsordner ist eine Verknüpfung, ich habe nichts gespeichert.") from exc
            if art and not stat.S_ISDIR(art):
                raise AusgabeFehler("Der Monatsordner ist nicht nutzbar, ich habe nichts gespeichert.") from exc
            raise AusgabeFehler(nicht_erreichbar) from exc
        return wurzel_fd, monat_fd

    def _pruefe_grenzen(self, wurzel_fd: int, monat_fd: int, tagespraefix: str, neu: int) -> None:
        """Optionale Grenzen (0 = keine): Dateien je Tag und Gesamtgröße, gezählt über die offenen Verzeichnisse."""
        k = self._konf
        try:
            if k.max_dateien_tag:
                with os.scandir(monat_fd) as eintraege:
                    heute = sum(1 for e in eintraege
                                if e.name.startswith(tagespraefix) and e.is_file(follow_symlinks=False))
                if heute >= k.max_dateien_tag:
                    raise AusgabeFehler("Für heute ist die Grenze an Dateien erreicht, ich habe nichts gespeichert.")
            if k.max_ordner_bytes and self._belegt(wurzel_fd) + neu > k.max_ordner_bytes:
                raise AusgabeFehler("Der Ausgabeordner wäre zu voll, ich habe nichts gespeichert.")
        except OSError as exc:
            raise AusgabeFehler("Der Ausgabeordner ist nicht lesbar, ich habe nichts gespeichert.") from exc

    @classmethod
    def _belegt(cls, verzeichnis_fd: int, tiefe: int = 0) -> int:
        """Summe der Dateigrößen unterhalb eines offenen Verzeichnisses; Verknüpfungen werden nicht verfolgt."""
        summe = 0
        with os.scandir(verzeichnis_fd) as eintraege:
            for e in eintraege:
                if e.is_file(follow_symlinks=False):
                    summe += e.stat(follow_symlinks=False).st_size
                elif e.is_dir(follow_symlinks=False) and tiefe < 8:
                    sub = os.open(e.name, _VERZ, dir_fd=verzeichnis_fd)
                    try:
                        summe += cls._belegt(sub, tiefe + 1)
                    finally:
                        os.close(sub)
        return summe

    @staticmethod
    def _reserviere(monat_fd: int, basis: str, endung: str) -> str:
        """Belegt einen neuen Namen (``O_EXCL``, ohne Verknüpfungen zu folgen); ``-2``, ``-3`` bei Treffer."""
        for n in range(1, 1000):
            name = f"{basis}.{endung}" if n == 1 else f"{basis}-{n}.{endung}"
            try:
                os.close(os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644, dir_fd=monat_fd))
            except FileExistsError:
                continue
            except OSError as exc:
                raise AusgabeFehler("Das Speichern hat nicht geklappt, ich habe nichts gespeichert.") from exc
            return name
        raise AusgabeFehler("Es gibt zu viele gleiche Namen, ich habe nichts gespeichert.")

    @staticmethod
    def _schreibe_datei(monat_fd: int, name: str, daten: bytes) -> None:
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644, dir_fd=monat_fd)
        with os.fdopen(fd, "wb") as datei:
            datei.write(daten)
            datei.flush()
            os.fsync(datei.fileno())

    @staticmethod
    def _raeume(monat_fd: int, temp: str, reserviert: str) -> None:
        for name in (temp, reserviert):
            try:
                art = os.stat(name, dir_fd=monat_fd, follow_symlinks=False)
                if stat.S_ISREG(art.st_mode) and (name == temp or art.st_size == 0):
                    os.unlink(name, dir_fd=monat_fd)
            except OSError:
                pass

    def _journal(self, zeit: str, e: Geschrieben, fmt: str, quelle: str) -> None:
        if self._daten is None:
            return
        eintrag = {"zeit": zeit, "datei": f"{e.pfad.parent.name}/{e.pfad.name}", "format": fmt, "bytes": e.bytes,
                   "sha256": e.sha256, "quelle": quelle}
        if e.ersatz:
            eintrag["ersatz_fuer"] = "pdf"
        try:
            self._daten.mkdir(parents=True, exist_ok=True)
            with (self._daten / "journal.jsonl").open("a", encoding="utf-8") as datei:
                datei.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
        except OSError as exc:
            log.error("Ausgabejournal nicht geschrieben: %s", type(exc).__name__)
