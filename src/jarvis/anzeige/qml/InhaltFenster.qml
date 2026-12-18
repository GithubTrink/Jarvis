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
    minimumWidth: 320
    minimumHeight: 240
    readonly property real schriftSkala: s * 0.8     // Schrift und Abstände des Inhalts

    // Startlage links vom Kernfenster; danach bestimmt der Nutzer Lage und Größe (Verschieben, Kanten ziehen)
    function platziere() {
        x = haupt.inhaltX
        y = haupt.inhaltY
        width = haupt.inhaltBreite
        height = haupt.inhaltHoehe
    }
    onVisibleChanged: if (visible) platziere()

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

        // Kopfzeile: ziehen verschiebt das Fenster, Kreuz oder Esc schließen es
        MouseArea {
            x: 0
            y: 0
            width: parent.width
            height: kopfTyp.y + kopfTyp.height + Tok.space.s * fenster.s
            onPressed: fenster.startSystemMove()
        }
        FocusScope {
            anchors.fill: parent
            focus: true
            Keys.onEscapePressed: zustand.schliesseInhalt()
        }
        Rectangle {
            id: schliessen
            objectName: "inhaltSchliessen"
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: Tok.space.s * fenster.s
            width: Tok.groesse.window_close_button * fenster.s
            height: width
            color: "transparent"
            border.width: Tok.border.default
            border.color: schliessenMaus.containsMouse ? Tok.farbe.warn : Tok.farbe.line
            Accessible.role: Accessible.Button
            Accessible.name: "Fenster schließen"
            Accessible.onPressAction: zustand.schliesseInhalt()
            Text {
                anchors.centerIn: parent
                text: "×"
                textFormat: Text.PlainText
                font.family: Tok.schrift.familie
                font.pixelSize: Tok.schrift.groesse.window_title * fenster.s
                color: Tok.farbe.text
            }
            MouseArea {
                id: schliessenMaus
                anchors.fill: parent
                hoverEnabled: true
                onClicked: zustand.schliesseInhalt()
            }
        }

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
            skala: fenster.schriftSkala
            bloecke: zustand.bloecke
        }

        Schrittansicht {
            objectName: "schrittAnsicht"
            visible: zustand.inhaltArt === "schritte"
            x: langfassung.x
            y: langfassung.y
            width: langfassung.width
            height: langfassung.height
            skala: fenster.schriftSkala
            schritte: zustand.schrittListe
        }
    }

    // Größe ändern: Kanten und Ecken ziehen (das Fenstersystem übernimmt das Ändern der Größe)
    Repeater {
        model: [
            { k: Qt.LeftEdge, x: 0, y: 8, w: 6, h: -16, c: Qt.SizeHorCursor },
            { k: Qt.RightEdge, x: -6, y: 8, w: 6, h: -16, c: Qt.SizeHorCursor },
            { k: Qt.TopEdge, x: 8, y: 0, w: -16, h: 6, c: Qt.SizeVerCursor },
            { k: Qt.BottomEdge, x: 8, y: -6, w: -16, h: 6, c: Qt.SizeVerCursor },
            { k: Qt.LeftEdge | Qt.TopEdge, x: 0, y: 0, w: 8, h: 8, c: Qt.SizeFDiagCursor },
            { k: Qt.RightEdge | Qt.BottomEdge, x: -8, y: -8, w: 8, h: 8, c: Qt.SizeFDiagCursor },
            { k: Qt.RightEdge | Qt.TopEdge, x: -8, y: 0, w: 8, h: 8, c: Qt.SizeBDiagCursor },
            { k: Qt.LeftEdge | Qt.BottomEdge, x: 0, y: -8, w: 8, h: 8, c: Qt.SizeBDiagCursor }
        ]
        delegate: MouseArea {
            required property var modelData
            objectName: "groessenGriff"
            x: modelData.x < 0 ? fenster.width + modelData.x : modelData.x
            y: modelData.y < 0 ? fenster.height + modelData.y : modelData.y
            width: modelData.w < 0 ? fenster.width + modelData.w : modelData.w
            height: modelData.h < 0 ? fenster.height + modelData.h : modelData.h
            cursorShape: modelData.c
            z: 20
            onPressed: fenster.startSystemResize(modelData.k)
        }
    }
}
