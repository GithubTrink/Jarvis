"""IPC-Schema und Typ-Allowlist je Richtung (ARCH-005, Auflage A-4).

Führend ist ``docs/schemas/ipc-nachricht.schema.json``; das Paket liefert eine gleichlautende Kopie mit
(ein Test prüft die Gleichheit). ``date-time`` wird mit einer eigenen Prüfung (RFC 3339, Standardbibliothek)
erzwungen, weil der FormatChecker von ``jsonschema`` sie ohne Zusatzpaket stillschweigend überspringt.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from functools import cache
from importlib import resources

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import best_match

#: Nachrichtenarten, die der Kern von der Anzeige annimmt (A-4).
EINGEHEND = frozenset({"hallo", "fenster_geschlossen", "bedienung", "anzeige_fehler"})
#: Nachrichtenarten, die der Kern an die Anzeige sendet.
AUSGEHEND = frozenset(
    {
        "zustand_voll",
        "zustand",
        "modus",
        "kosten",
        "langfassung",
        "zwischenmeldung",
        "schritte",
        "pegel",
        "debug",
        "debug_text",
        "fenster_oeffnen",
        "fenster_schliessen",
        "anzeige_leeren",
        "scrollen",
        "meldung",
    }
)

_RFC3339 = re.compile(r"^\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(\.\d+)?([Zz]|[+-]\d{2}:\d{2})$")
_FORMATE = FormatChecker(formats=())


@_FORMATE.checks("date-time")
def _ist_datum_zeit(wert: object) -> bool:
    if not isinstance(wert, str):
        return True
    if not _RFC3339.match(wert):
        return False
    try:
        datetime.fromisoformat(wert.upper().replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


@cache
def _schema_text() -> str:
    return (resources.files("jarvis.ipc") / "ipc-nachricht.schema.json").read_text(encoding="utf-8")


def lade_schema() -> dict:
    return json.loads(_schema_text())


@cache
def _validator(typ: str) -> Draft202012Validator:
    schema = lade_schema()
    schema["oneOf"] = [{"$ref": f"#/$defs/{typ}"}]
    return Draft202012Validator(schema, format_checker=_FORMATE)


def pruefe(nachricht: object, erlaubt: frozenset[str]) -> str | None:
    """Gibt ``None`` für eine gültige, erlaubte Nachricht zurück, sonst einen Grund ohne Nachrichteninhalt."""
    if not isinstance(nachricht, dict):
        return "kein Objekt"
    typ = nachricht.get("typ")
    if not isinstance(typ, str) or typ not in erlaubt:
        return "Nachrichtenart nicht erlaubt"
    fehler = best_match(_validator(typ).iter_errors(nachricht))
    if fehler is None:
        return None
    pfad = "/".join(str(t) for t in fehler.absolute_path if isinstance(t, int) or str(t).isidentifier())
    return f"Schema verletzt ({fehler.validator} bei /{pfad[:80]})"
