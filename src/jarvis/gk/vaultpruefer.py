"""Obsidian-Prüfer (TASK-131, MEM-16, SIC-22, Konzept §16): prüft den Vault ``brain/`` **nur lesend**.

Geprüft werden Kopfdaten (nur einfache Typen, Datum ``JJJJ-MM-TT``, Verweise in Anführungszeichen), Wikilinks (Ziel
vorhanden, Dateiname im Vault eindeutig, keine Markdown-Verweise auf Pfade), Tags (Normalform aus TASK-114), Blockanker
(nur Buchstaben, Ziffern, Bindestrich) und dass keine ``.canvas``-Dateien entstehen. Ergebnis: Befunde mit Datei und
Regel, **nie** mit Textinhalt. ``.obsidian/``, ``.gk/`` und andere Punktordner werden übersprungen.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from jarvis.core.tags import normalisiere_tag

DATUMSFELDER = ("erstellt", "aktualisiert", "datum")
_DATUM = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
_WIKILINK = re.compile(r"\[\[([^\]\n]*)\]\]")
_MD_VERWEIS = re.compile(r"\]\(\s*<?([^)\s>]*)")
_BLOCKANKER = re.compile(r"(?:^|\s)\^(\S+)\s*$")
_ANKER_OK = re.compile(r"[A-Za-z0-9-]+")
_TAGZEILE = re.compile(r"^\s*Tags:\s*(.*)$")
_EXTERN = ("http://", "https://", "mailto:", "#")


@dataclass(frozen=True)
class Befund:
    datei: str  # relativ zum Vault
    regel: str

    def zeile(self) -> str:
        return f"{self.datei}: {self.regel}"


def _kopf_zeilen(text: str) -> tuple[list[str] | None, str]:
    """(Kopfzeilen, Rest); ``None``, wenn die Datei keinen Kopf hat. Ein nicht geschlossener Kopf: ``[]``-Marke."""
    zeilen = text.split("\n")
    if not zeilen or zeilen[0].strip() != "---":
        return None, text
    for i, zeile in enumerate(zeilen[1:], start=1):
        if zeile.strip() == "---":
            return zeilen[1:i], "\n".join(zeilen[i + 1:])
    return ["\x00offen"], ""


def _pruefe_kopf(zeilen: list[str]) -> set[str]:
    regeln: set[str] = set()
    tags: list[str] = []
    schluessel = ""
    for zeile in zeilen:
        if zeile == "\x00offen":
            regeln.add("kopf-typ")
            continue
        if not zeile.strip():
            continue
        if zeile[0] in " \t" or zeile.startswith("- "):
            eintrag = zeile.strip()
            if not eintrag.startswith("- "):
                regeln.add("kopf-typ")  # eingerückter Schlüssel: verschachtelte Struktur
                continue
            wert = eintrag[2:].strip()
            if wert.startswith("[[") or wert.startswith("[") and "[[" in wert:
                regeln.add("kopf-verweis-ohne-anfuehrung")
            elif re.match(r"^[^\"']*:\s", wert) or wert.startswith("{"):
                regeln.add("kopf-typ")
            if schluessel == "tags":
                tags.append(wert.strip("\"'"))
            continue
        if ":" not in zeile:
            regeln.add("kopf-typ")
            continue
        schluessel, wert = (s.strip() for s in zeile.split(":", 1))
        if wert.startswith("[[") or ("[[" in wert and not wert.startswith(('"', "'"))):
            regeln.add("kopf-verweis-ohne-anfuehrung")
        elif wert.startswith("{") or wert.startswith(("|", ">", "&", "*", "!")) or (
                wert.startswith("[") and wert != "[]" and schluessel != "tags"):
            regeln.add("kopf-typ")
        if schluessel == "tags" and wert.startswith("[") and wert != "[]":
            tags += [t.strip().strip("\"'") for t in wert.strip("[]").split(",") if t.strip()]
        if schluessel in DATUMSFELDER and not _datum_ok(wert.strip("\"'")):
            regeln.add("kopf-datum")
    if any(normalisiere_tag(t) != [t] for t in tags):
        regeln.add("tag-normalform")
    return regeln


def _datum_ok(wert: str) -> bool:
    treffer = _DATUM.fullmatch(wert)
    if treffer is None:
        return False
    try:
        date(int(treffer.group(1)), int(treffer.group(2)), int(treffer.group(3)))
    except ValueError:
        return False
    return True


def _pruefe_text(text: str, stems: Counter[str]) -> set[str]:
    regeln: set[str] = set()
    for roh in _WIKILINK.findall(text):
        ziel = re.split(r"[|#^]", roh, maxsplit=1)[0].strip()
        if not ziel:
            continue  # ``[[#Überschrift]]``: Verweis innerhalb der Datei
        stamm = ziel.rsplit("/", 1)[-1].removesuffix(".md")
        if stems[stamm] == 0:
            regeln.add("wikilink-ziel-fehlt")
    for ziel in _MD_VERWEIS.findall(text):
        if ziel and not ziel.lower().startswith(_EXTERN):
            regeln.add("markdown-verweis")
    for zeile in text.split("\n"):
        anker = _BLOCKANKER.search(zeile)
        if anker is not None and _ANKER_OK.fullmatch(anker.group(1)) is None:
            regeln.add("blockanker")
        tagzeile = _TAGZEILE.match(zeile)
        if tagzeile is not None:
            for wort in tagzeile.group(1).split():
                if wort.startswith("#") and normalisiere_tag(wort[1:]) != [wort[1:]]:
                    regeln.add("tag-normalform")
    return regeln


def pruefe_vault(vault: Path) -> list[Befund]:
    """Prüft alle Markdown-Dateien unter ``vault`` (nur lesend); leere Liste = in Ordnung."""
    vault = Path(vault)
    dateien: list[Path] = []
    befunde: list[Befund] = []
    for pfad in sorted(vault.rglob("*")) if vault.is_dir() else ():
        rel = pfad.relative_to(vault)
        if any(teil.startswith(".") for teil in rel.parts) or pfad.is_symlink() or not pfad.is_file():
            continue
        if pfad.suffix == ".canvas":
            befunde.append(Befund(rel.as_posix(), "canvas"))
        elif pfad.suffix == ".md":
            dateien.append(pfad)
    stems = Counter(p.stem for p in dateien)
    for pfad in dateien:
        rel = pfad.relative_to(vault).as_posix()
        try:
            text = pfad.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            befunde.append(Befund(rel, "nicht-lesbar"))
            continue
        regeln: set[str] = set()
        if stems[pfad.stem] > 1:
            regeln.add("dateiname-mehrdeutig")
        kopf, _ = _kopf_zeilen(text)
        if kopf is not None:
            regeln |= _pruefe_kopf(kopf)
        regeln |= _pruefe_text(text, stems)
        befunde += [Befund(rel, regel) for regel in sorted(regeln)]
    return sorted(befunde, key=lambda b: (b.datei, b.regel))
