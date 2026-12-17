#!/usr/bin/env python3
"""ci/tools/testauswahl.py – wählt für den schnellen Lauf von ci/local die Tests aus (TASK-069).

Ausgabe (eine Zeile): ``ALLE`` (alle schnellen Tests), ``KEINE`` oder die betroffenen Testdateien, durch Leerzeichen
getrennt. Grundlage sind die Änderungen gegenüber HEAD (inkl. nicht versionierter Dateien).

Regeln (im Zweifel ``ALLE``):
- Python-Datei unter ``src/``: betroffen sind alle Module, die sie – auch über Zwischenmodule – importieren; gewählt
  werden die Tests, die ein betroffenes Modul oder dessen Paket importieren.
- Geänderte ``tests/test_*.py``: genau diese Tests.
- Andere Dateien unter ``src/`` (Konfiguration, Schemas), ``tests/`` (Hilfsdateien, Fixtures), ``ci/``, ``.githooks/``,
  ``docs/schemas/``, ``pyproject.toml``: ``ALLE``.
- Sonstige Dateien (Skripte, Doku): Tests, deren Text den Dateipfad oder -namen nennen; Doku und Tickets lösen keinen
  Test aus.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent.parent
ALLE_BEI = ("pyproject.toml", "tests/", "ci/", ".githooks/", "docs/schemas/")
OHNE_TEST = ("docs/", "tickets/", "reports/", "process/", "PROJECT_CONTEXT.md", "README", "VERSION", "AGENTS.md",
             "CLAUDE.md", ".gitignore")


def _geaendert(wurzel: Path) -> list[str]:
    def git(*args: str) -> list[str]:
        r = subprocess.run(["git", "-C", str(wurzel), *args], capture_output=True, text=True, check=True)
        return [z for z in r.stdout.splitlines() if z]

    return sorted(set(git("diff", "--name-only", "HEAD")) | set(git("ls-files", "--others", "--exclude-standard")))


def _modulname(pfad: Path, wurzel: Path) -> str:
    teile = list(pfad.relative_to(wurzel / "src").with_suffix("").parts)
    if teile[-1] == "__init__":
        teile.pop()
    return ".".join(teile)


def _importe(quelle: str, eigenes: str, ist_paket: bool) -> set[str]:
    """Alle von dieser Quelle importierten absoluten Namen (inkl. ``from a import b`` → ``a`` und ``a.b``)."""
    try:
        baum = ast.parse(quelle)
    except SyntaxError:
        return {"*"}  # unlesbar → konservativ
    namen: set[str] = set()
    basis = eigenes.split(".") if ist_paket else eigenes.split(".")[:-1]
    for knoten in ast.walk(baum):
        if isinstance(knoten, ast.Import):
            namen.update(a.name for a in knoten.names)
        elif isinstance(knoten, ast.ImportFrom):
            if knoten.level:
                ziel = basis[: len(basis) - (knoten.level - 1)] if knoten.level > 1 else list(basis)
                modul = ".".join([*ziel, *([knoten.module] if knoten.module else [])])
            else:
                modul = knoten.module or ""
            if modul:
                namen.add(modul)
                namen.update(f"{modul}.{a.name}" for a in knoten.names)
    return namen


def _passt(importiert: str, betroffen: set[str]) -> bool:
    """Importiert ein betroffenes Modul. Ein Paket zählt nur, wenn sein ``__init__`` betroffen ist (er importiert
    seine Untermodule selbst, dann steht das Paket über den Graphen in ``betroffen``)."""
    return importiert in betroffen


def waehle(wurzel: Path, geaendert: list[str]) -> str:
    if not geaendert:
        return "ALLE"
    tests = sorted((wurzel / "tests").glob("test_*.py"))
    gewaehlt: set[str] = set()
    src_module: set[str] = set()
    for datei in geaendert:
        if datei.startswith("src/") and datei.endswith(".py"):
            src_module.add(_modulname(wurzel / datei, wurzel))
        elif datei.startswith("tests/") and datei.count("/") == 1 and Path(datei).name.startswith("test_") \
                and datei.endswith(".py"):
            if (wurzel / datei).exists():
                gewaehlt.add(datei)
        elif datei.startswith("src/") or datei.startswith(ALLE_BEI) or datei == "pyproject.toml":
            return "ALLE"
        elif datei.startswith(OHNE_TEST):
            continue
        else:  # Skripte u. Ä.: Tests, die die Datei nennen
            name = Path(datei).name
            treffer = [t for t in tests if datei in t.read_text(encoding="utf-8", errors="replace")
                       or name in t.read_text(encoding="utf-8", errors="replace")]
            gewaehlt.update(str(t.relative_to(wurzel)) for t in treffer)
    if src_module:
        graph: dict[str, set[str]] = {}
        for quelle in (wurzel / "src").rglob("*.py"):
            name = _modulname(quelle, wurzel)
            graph[name] = _importe(quelle.read_text(encoding="utf-8"), name, quelle.name == "__init__.py")
        betroffen = set(src_module)
        wachsen = True
        while wachsen:
            wachsen = False
            for name, importe in graph.items():
                if name not in betroffen and any(_passt(i, betroffen) for i in importe):
                    betroffen.add(name)
                    wachsen = True
        for test in tests:
            importe = _importe(test.read_text(encoding="utf-8"), test.stem, False)
            if "*" in importe or any(_passt(i, betroffen) for i in importe):
                gewaehlt.add(str(test.relative_to(wurzel)))
    return " ".join(sorted(gewaehlt)) if gewaehlt else "KEINE"


def main() -> int:
    print(waehle(WURZEL, _geaendert(WURZEL)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
