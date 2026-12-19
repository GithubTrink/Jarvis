"""Hilfsprozess für ``jarvis.core.pdf``: Markdown (stdin) → PDF (stdout). Läuft nur kurz, mit Plattform ``offscreen``.

Markdown → ``QTextDocument`` → ``QPdfWriter``. Es werden weder Bilder noch Verweise ausgegeben; ein Dokument mit
Bildern oder Ankern wird abgelehnt (der Kern bereinigt vorher, das hier ist der zweite Riegel).
"""

from __future__ import annotations

import sys


def _erzeuge(markdown: str) -> bytes:
    from PySide6.QtCore import QBuffer, QIODevice, QMarginsF
    from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextCursor, QTextDocument, QTextFormat
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv[:1])  # noqa: F841 – hält die Qt-Umgebung am Leben
    dok = QTextDocument()
    dok.setDefaultStyleSheet("table { border-collapse: collapse; } td, th { padding: 3px; }")
    dok.setMarkdown(markdown)
    anker = []  # automatisch erkannte Adressen sollen keine Verweise im PDF werden
    block = dok.begin()
    while block.isValid():
        teil = block.begin()
        while not teil.atEnd():
            if teil.fragment().charFormat().isAnchor():
                anker.append((teil.fragment().position(), teil.fragment().length()))
            teil += 1
        block = block.next()
    for pos, laenge in anker:
        cursor = QTextCursor(dok)
        cursor.setPosition(pos)
        cursor.setPosition(pos + laenge, QTextCursor.MoveMode.KeepAnchor)
        fmt = cursor.charFormat()
        for eigenschaft in (QTextFormat.Property.IsAnchor, QTextFormat.Property.AnchorHref,
                            QTextFormat.Property.AnchorName):
            fmt.clearProperty(eigenschaft)
        cursor.setCharFormat(fmt)
    html = dok.toHtml()
    if "<img" in html or "<a " in html or "<script" in html:
        raise SystemExit("aktive Inhalte im Dokument")
    puffer = QBuffer()
    puffer.open(QIODevice.OpenModeFlag.WriteOnly)
    schreiber = QPdfWriter(puffer)
    schreiber.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    schreiber.setPageMargins(QMarginsF(20, 20, 20, 20), QPageLayout.Unit.Millimeter)
    schreiber.setTitle("Jarvis")
    schreiber.setCreator("Jarvis")
    dok.print_(schreiber)
    puffer.close()
    return bytes(puffer.data())


def main() -> int:
    markdown = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    daten = _erzeuge(markdown)
    sys.stdout.buffer.write(daten)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
