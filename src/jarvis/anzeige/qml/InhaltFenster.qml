import QtQuick
import QtQuick.Window

// Eigenes Fenster für Langfassung bzw. Schrittansicht; es erscheint nur, wenn es Inhalt gibt (links vom Kernfenster).
Window {
    id: fenster
    property var haupt
    readonly property real s: haupt.s

    objectName: "inhaltfenster"
    title: "Jarvis – " + (zustand.inhaltArt === "schritte" ? "Schritt für Schritt" : "Langfassung")
    flags: Qt.Window | Qt.FramelessWindowHint
    transientParent: haupt
    color: Tok.farbe.surface_solid
    visible: zustand.inhaltArt !== "leer"
    x: haupt.inhaltX
    y: haupt.inhaltY
    width: haupt.inhaltBreite
    height: haupt.inhaltHoehe

    onClosing: (close) => { close.accepted = false }

    function scrolle(richtung) {
        if (langfassung.visible)
            langfassung.seite(richtung)
    }

    Rectangle {
        id: panel
        objectName: "panel"
        anchors.fill: parent
        visible: zustand.inhaltArt !== "leer"
        color: Tok.farbe.surface
        border.width: Tok.border.default
        border.color: Tok.farbe.line

        Text {
            id: kopfTyp
            objectName: "kopfTyp"
            x: Tok.groesse.panel_header_padding[1] * fenster.s
            y: Tok.groesse.panel_header_padding[0] * fenster.s
            text: zustand.inhaltArt === "schritte" ? "SCHRITT FÜR SCHRITT" : "LANGFASSUNG"
            textFormat: Text.PlainText
            font.family: Tok.schrift.familie_mono
            font.pixelSize: Tok.schrift.groesse.panel_header * fenster.s
            font.letterSpacing: 0.1 * Tok.schrift.groesse.panel_header * fenster.s
            color: Tok.farbe.text_muted
        }

        MarkdownAnsicht {
            id: langfassung
            objectName: "langfassungAnsicht"
            visible: zustand.inhaltArt === "langfassung"
            x: Tok.groesse.panel_padding[3] * fenster.s
            y: kopfTyp.y + kopfTyp.height + Tok.space.s * fenster.s
            width: parent.width - x - Tok.groesse.panel_padding[1] * fenster.s
            height: parent.height - y - Tok.groesse.panel_padding[2] * fenster.s
            skala: fenster.s
            bloecke: zustand.bloecke
        }

        Schrittansicht {
            objectName: "schrittAnsicht"
            visible: zustand.inhaltArt === "schritte"
            x: langfassung.x
            y: langfassung.y
            width: langfassung.width
            height: langfassung.height
            skala: fenster.s
            schritte: zustand.schrittListe
        }
    }
}
