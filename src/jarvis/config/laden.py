"""Konfiguration laden: Standardwerte aus dem Paket, Nutzerwerte aus ~/.config/jarvis.

- Nur ``yaml.safe_load`` bzw. dessen Loader ohne Aliase (``_OhneAlias``).
- Nutzerwerte überschreiben Standardwerte schlüsselweise (tief zusammengeführt; Listen werden ersetzt).
- Ungültige Nutzerdatei → ignoriert, Standardwerte gelten, Warnung mit Datei und Schlüssel.
- Unbekannte Schlüssel → ignoriert, Warnung. Geheimnis-Schlüssel (``api_key`` …) → Datei abgelehnt.
"""

from __future__ import annotations

import dataclasses
import math
import os
import re
import types
import typing
from collections.abc import Mapping
from importlib import resources
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from jarvis.config.schema import DATEIEN, Konfiguration
from jarvis.sec.schluesseldatei import standard_pfad

GEHEIM_SCHLUESSEL = {
    "api_key", "apikey", "token", "access_token", "passwort", "password", "secret", "client_secret", "private_key",
}
GEHEIM_ENDUNGEN = ("_api_key", "_secret", "_passwort", "_password", "_key")


class _OhneAlias(yaml.SafeLoader):
    """Wie ``safe_load``, lehnt aber Aliase ab (rekursive Strukturen Alias-Bomben)."""

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise yaml.YAMLError("Aliase sind nicht erlaubt")
        return super().compose_node(parent, index)


class KonfigFehler(Exception):
    """Konfiguration verhindert den Start (Standarddatei kaputt oder Auflage A-6 verletzt)."""

    def __init__(self, datei: str, schluessel: str, grund: str) -> None:
        super().__init__(f"{datei}: {schluessel}: {grund}")
        self.datei = datei
        self.schluessel = schluessel
        self.grund = grund


class _Ungueltig(Exception):
    def __init__(self, schluessel: str, grund: str) -> None:
        super().__init__(f"{schluessel}: {grund}")
        self.schluessel = schluessel
        self.grund = grund


def standard_verzeichnis() -> Path:
    return Path(str(resources.files("jarvis.config") / "default"))


def nutzer_verzeichnis() -> Path:
    basis = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(basis) / "jarvis"


def lade(nutzer_dir: Path | None = None) -> Konfiguration:
    """Lädt alle Konfigurationsdateien einmal; das Ergebnis ist unveränderlich (Wirkung nach Neustart)."""
    nutzer_dir = nutzer_verzeichnis() if nutzer_dir is None else Path(nutzer_dir)
    standard_dir = standard_verzeichnis()
    warnungen: list[str] = []
    werte: dict[str, object] = {}
    for datei, (feld, schema) in DATEIEN.items():
        standard = _lies(standard_dir / datei, datei, pflicht=True)
        try:
            basis = _baue(schema, standard, "", [])
            _pruefe_inhalt(datei, basis)
        except _Ungueltig as fehler:
            raise KonfigFehler(datei, fehler.schluessel, f"Standardwert ungültig: {fehler.grund}") from fehler
        ergebnis = basis
        nutzer_pfad = nutzer_dir / datei
        if nutzer_pfad.is_file():
            ergebnis = _mit_nutzerwerten(schema, standard, nutzer_pfad, datei, warnungen, basis)
        werte[feld] = ergebnis
    return Konfiguration(**werte, warnungen=tuple(warnungen))


def _mit_nutzerwerten(schema, standard, pfad: Path, datei: str, warnungen: list[str], basis):
    try:
        nutzer = _lies(pfad, datei, pflicht=False)
        geheim = _geheimer_schluessel(nutzer, "")
        if geheim:
            raise _Ungueltig(geheim, "Geheimnisse gehören nicht in die Konfiguration")
        hinweise: list[str] = []
        ergebnis = _baue(schema, _zusammenfuehren(standard, nutzer), "", hinweise)
        _pruefe_inhalt(datei, ergebnis)
    except _Ungueltig as fehler:
        warnungen.append(f"{datei}: {fehler.schluessel}: {fehler.grund} – Datei ignoriert, Standardwerte gelten")
        return basis
    warnungen.extend(f"{datei}: {schluessel}: unbekannter Schlüssel, ignoriert" for schluessel in hinweise)
    return ergebnis


def _lies(pfad: Path, datei: str, pflicht: bool) -> dict:
    try:
        text = pfad.read_text(encoding="utf-8")
    except OSError as fehler:
        if pflicht:
            raise KonfigFehler(datei, "", f"Standarddatei fehlt: {fehler}") from fehler
        raise _Ungueltig("", f"nicht lesbar: {fehler}") from fehler
    try:
        daten = yaml.load(text, Loader=_OhneAlias)  # noqa: S506 – SafeLoader-Unterklasse
    except yaml.YAMLError as fehler:
        if pflicht:
            raise KonfigFehler(datei, "", f"kein gültiges YAML: {fehler}") from fehler
        raise _Ungueltig("", f"kein gültiges YAML ({type(fehler).__name__})") from fehler
    if daten is None:
        return {}
    if not isinstance(daten, dict):
        if pflicht:
            raise KonfigFehler(datei, "", "oberste Ebene muss eine Zuordnung sein")
        raise _Ungueltig("", "oberste Ebene muss eine Zuordnung sein")
    return daten


def _zusammenfuehren(basis: object, ueber: object) -> object:
    if isinstance(basis, dict) and isinstance(ueber, dict):
        ergebnis = dict(basis)
        for schluessel, wert in ueber.items():
            ergebnis[schluessel] = _zusammenfuehren(basis.get(schluessel), wert) if schluessel in basis else wert
        return ergebnis
    return ueber


def _geheimer_schluessel(daten: object, pfad: str) -> str | None:
    if isinstance(daten, dict):
        for schluessel, wert in daten.items():
            name = str(schluessel)
            voll = f"{pfad}.{name}" if pfad else name
            klein = name.lower()
            if klein in GEHEIM_SCHLUESSEL or klein.endswith(GEHEIM_ENDUNGEN):
                return voll
            gefunden = _geheimer_schluessel(wert, voll)
            if gefunden:
                return gefunden
    elif isinstance(daten, list):
        for element in daten:
            gefunden = _geheimer_schluessel(element, pfad)
            if gefunden:
                return gefunden
    return None


def _baue(typ: object, wert: object, pfad: str, unbekannt: list[str]) -> object:
    """Prüft ``wert`` gegen ``typ`` und baut den typisierten Wert; unbekannte Schlüssel landen in ``unbekannt``."""
    if dataclasses.is_dataclass(typ):
        if not isinstance(wert, dict):
            raise _Ungueltig(pfad or "(Datei)", "Zuordnung erwartet")
        hinweise = typing.get_type_hints(typ)
        felder = {f.name: f for f in dataclasses.fields(typ)}
        argumente = {}
        for name, feld in felder.items():
            unterpfad = f"{pfad}.{name}" if pfad else name
            if name in wert:
                argumente[name] = _baue(hinweise[name], wert[name], unterpfad, unbekannt)
            elif feld.default is dataclasses.MISSING and feld.default_factory is dataclasses.MISSING:
                raise _Ungueltig(unterpfad, "fehlt")
        unbekannt.extend(f"{pfad}.{k}" if pfad else str(k) for k in wert if k not in felder)
        return typ(**argumente)
    herkunft = typing.get_origin(typ)
    argumente_typ = typing.get_args(typ)
    if herkunft in (types.UnionType, typing.Union):
        if wert is None and type(None) in argumente_typ:
            return None
        rest = [a for a in argumente_typ if a is not type(None)]
        return _baue(rest[0], wert, pfad, unbekannt)
    if herkunft in (Mapping, dict):
        if not isinstance(wert, dict):
            raise _Ungueltig(pfad, "Zuordnung erwartet")
        _, werttyp = argumente_typ
        return types.MappingProxyType(
            {str(k): _baue(werttyp, v, f"{pfad}.{k}", unbekannt) for k, v in wert.items()}
        )
    if herkunft is tuple:
        if not isinstance(wert, list):
            raise _Ungueltig(pfad, "Liste erwartet")
        return tuple(_baue(argumente_typ[0], v, f"{pfad}[{i}]", unbekannt) for i, v in enumerate(wert))
    if typ is bool:
        if not isinstance(wert, bool):
            raise _Ungueltig(pfad, "true oder false erwartet")
        return wert
    if typ is int:
        if isinstance(wert, bool) or not isinstance(wert, int):
            raise _Ungueltig(pfad, "ganze Zahl erwartet")
        return wert
    if typ is float:
        if isinstance(wert, bool) or not isinstance(wert, int | float):
            raise _Ungueltig(pfad, "Zahl erwartet")
        return float(wert)
    if typ is str:
        if not isinstance(wert, str):
            raise _Ungueltig(pfad, "Text erwartet")
        return wert
    raise TypeError(f"Schema-Typ nicht unterstützt: {typ!r}")  # Programmierfehler im Schema


DENKEN = frozenset({"aus", "adaptiv"})
EFFORT = frozenset({"low", "medium", "high", "xhigh", "max"})
ESKALATIONSEBENEN = ("ebene_1", "ebene_2", "ebene_3")  # Stufen des Orchestrators
OHNE_DENKEN_VERBOTEN = frozenset({"xhigh", "max"})  # API lehnt thinking disabled oberhalb von high ab


def _pruefe_inhalt(datei: str, wert) -> None:
    """Wertprüfungen über den Typ hinaus; ``_Ungueltig`` → Standarddatei: Abbruch, Nutzerdatei: Warnung."""
    if datei == "modelle.yaml":
        _pruefe_ebenen(wert)
        _pruefe_verweise(wert)
    elif datei == "preise.yaml":
        for name, preis in wert.modelle.items():
            for feld in dataclasses.fields(preis):
                _pruefe_betrag(f"modelle.{name}.{feld.name}", getattr(preis, feld.name))
    elif datei == "befehle.yaml":
        for name, befehl in wert.befehle.items():
            if not befehl.woerter:
                raise _Ungueltig(f"befehle.{name}.woerter", "mindestens ein Wort nötig")
    elif datei == "ausgabe.yaml":
        if not wert.ordner.strip():
            raise _Ungueltig("ordner", "Ordner nötig")
        for feld in ("max_bytes", "max_dateien_tag", "max_ordner_bytes"):
            if getattr(wert, feld) < 0:
                raise _Ungueltig(feld, "ganze Zahl ≥ 0 erwartet")
        if not math.isfinite(wert.pdf_zeitlimit_s) or wert.pdf_zeitlimit_s <= 0:
            raise _Ungueltig("pdf_zeitlimit_s", "Zahl > 0 erwartet")
    elif datei == "gedaechtnis_ki.yaml":
        for feld in ("frist_s", "herzschlag_ablauf_s"):
            if not math.isfinite(getattr(wert, feld)) or getattr(wert, feld) <= 0:
                raise _Ungueltig(feld, "Zahl > 0 erwartet")
        _pruefe_ki(wert)


AUFBEWAHRUNG_GRENZEN = {"wortlaut_tage": (1, 30), "versionen_tage": (1, 365), "versionen_laeufe": (10, 10000),
                        "papierkorb_tage": (30, 365)}
BETRIEBSARTEN = frozenset({"probe", "auto"})
STARTWEGE = frozenset({"kern", "extern"})
EMPFAENGER = frozenset({"frei_extern", "anthropic", "lokal", "aus"})
_LOKAL = re.compile(r"^http://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?(/|$)")
_SCHLUESSELNAME = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")


def _pruefe_ki(ki) -> None:
    """Wertprüfungen des freien Modellzugangs (TASK-120)."""
    if ki.betriebsart not in BETRIEBSARTEN:
        raise _Ungueltig("betriebsart", f"erlaubt: {', '.join(sorted(BETRIEBSARTEN))}")
    if isinstance(ki.fakt_meldung_schwelle, bool) or not isinstance(ki.fakt_meldung_schwelle, int) \
            or ki.fakt_meldung_schwelle < 1:
        raise _Ungueltig("fakt_meldung_schwelle", "ganze Zahl ≥ 1 erwartet")
    if ki.start not in STARTWEGE:
        raise _Ungueltig("start", f"erlaubt: {', '.join(sorted(STARTWEGE))}")
    url = ki.zugang.basis_url
    if _LOKAL.match(url):
        pass
    elif url.startswith("https://"):
        try:
            teile = urlsplit(url)
            host, userinfo = (teile.hostname or "").lower(), "@" in teile.netloc
        except ValueError:
            host, userinfo = "", True
        erlaubt = {h.lower() for h in ki.zugang.erlaubte_hosts if isinstance(h, str)}
        if userinfo or host not in erlaubt:
            raise _Ungueltig("zugang.basis_url", "Host nicht in zugang.erlaubte_hosts (der Schlüssel geht nur dorthin)")
    else:
        raise _Ungueltig("zugang.basis_url", "nur https:// (oder ein lokaler Dienst über http://localhost) erlaubt")
    if not _SCHLUESSELNAME.match(ki.zugang.schluessel_name):
        raise _Ungueltig("zugang.schluessel_name", "Name einer Variable in Großbuchstaben erwartet")
    if ki.zugang.schluessel_name.startswith("ANTHROPIC"):
        raise _Ungueltig("zugang.schluessel_name", "der Anthropic-Schlüssel darf nie an den freien Zugang gehen")
    if not ki.zugang.schluessel_datei.strip():
        raise _Ungueltig("zugang.schluessel_datei", "Pfad nötig")
    try:  # nur Pfade vergleichen, die Datei wird nie geöffnet
        gleich = Path(ki.zugang.schluessel_datei).expanduser().resolve() == standard_pfad().resolve()
    except (OSError, RuntimeError, ValueError):
        gleich = False
    if gleich:
        raise _Ungueltig("zugang.schluessel_datei", "darf nicht auf die Anthropic-Schlüsseldatei zeigen")
    if ki.modelle.kontext_min < 0:
        raise _Ungueltig("modelle.kontext_min", "ganze Zahl ≥ 0 erwartet")
    for feld in ("erneuern_h", "probe_gueltig_h"):
        if not math.isfinite(getattr(ki.katalog, feld)) or getattr(ki.katalog, feld) <= 0:
            raise _Ungueltig(f"katalog.{feld}", "Zahl > 0 erwartet")
    for feld in ("tags", "zusammenfassung", "wortlaut", "profil_themen"):
        if getattr(ki.datenklassen, feld) not in EMPFAENGER:
            raise _Ungueltig(f"datenklassen.{feld}", f"erlaubt: {', '.join(sorted(EMPFAENGER))}")
    if ki.namensersatz is not False:
        raise _Ungueltig("namensersatz", "nur false zulässig (Namensersatz gehört zu TASK-109)")
    for feld in ("anfragen_je_tag", "anfragen_je_minute", "laeufe_je_tag", "operationen_je_lauf"):
        if getattr(ki.grenzen, feld) < 1:
            raise _Ungueltig(f"grenzen.{feld}", "ganze Zahl ≥ 1 erwartet")
    for feld, (unten, oben) in AUFBEWAHRUNG_GRENZEN.items():  # 0 = nie löschen (TASK-136)
        wert = getattr(ki.aufbewahrung, feld)
        if isinstance(wert, bool) or not isinstance(wert, int) or not (wert == 0 or unten <= wert <= oben):
            raise _Ungueltig(f"aufbewahrung.{feld}", f"0 (nie löschen) oder ganze Zahl von {unten} bis {oben} erwartet")


def _pruefe_betrag(schluessel: str, wert: float | None, maximum: float | None = None) -> None:
    if wert is None:
        return
    if not math.isfinite(wert) or wert < 0 or (maximum is not None and wert > maximum):
        grenze = "" if maximum is None else f" und höchstens {maximum:g}"
        raise _Ungueltig(schluessel, f"endliche Zahl ≥ 0{grenze} erwartet")


def _pruefe_verweise(modelle) -> None:
    fehlend = [e for e in ESKALATIONSEBENEN if e not in modelle.ebenen]
    if fehlend:
        raise _Ungueltig("ebenen", f"{', '.join(fehlend)} fehlt")  # der Orchestrator stuft nach diesen Ebenen
    if modelle.eskalation.modell_wunsch_max not in ESKALATIONSEBENEN:
        raise _Ungueltig("eskalation.modell_wunsch_max", f"erlaubt: {', '.join(ESKALATIONSEBENEN)}")
    if modelle.eskalation.max_stufen_je_anfrage < 0:
        raise _Ungueltig("eskalation.max_stufen_je_anfrage", "ganze Zahl ≥ 0 erwartet")


def _pruefe_ebenen(modelle) -> None:
    for name, ebene in modelle.ebenen.items():
        if ebene.denken not in DENKEN:
            raise _Ungueltig(f"ebenen.{name}.denken", f"erlaubt: {', '.join(sorted(DENKEN))}")
        if ebene.effort is not None and ebene.effort not in EFFORT:
            raise _Ungueltig(f"ebenen.{name}.effort", f"erlaubt: {', '.join(sorted(EFFORT))}")
        if ebene.denken == "aus" and ebene.effort in OHNE_DENKEN_VERBOTEN:
            raise _Ungueltig(f"ebenen.{name}.effort", "denken: aus nur mit effort high oder darunter")

