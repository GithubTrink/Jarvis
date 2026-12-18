import QtQuick
import QtQuick.Window
import QtQml

// Hauptfenster (SWR-UI-001): rahmenlos, Vollbild, ohne Menü/Werkzeugleiste, Schließen wird ignoriert.
Window {
    id: fenster
    objectName: "hauptfenster"
    flags: Qt.Window | Qt.FramelessWindowHint
    color: Tok.farbe.bg
    title: "Jarvis"

    readonly property real s: Math.max(0.75, Math.min(2.0, height / 1080))
    // Unterkante von Statusleiste und (falls an) Debugzeile
    readonly property real kopfHoehe: statusleiste.height + (debugzeile.visible ? debugzeile.height : 0)

    onClosing: (close) => { close.accepted = false }

    StatusBar {
        id: statusleiste
        x: 0
        y: 0
        width: parent.width
        skala: fenster.s
    }

    // Debugzeile (SWR-UI-007): zweite Zeile der Statusleiste, nur bei Debug an
    Rectangle {
        id: debugzeile
        objectName: "debugZeile"
        visible: zustand.debugSichtbar
        y: statusleiste.height
        width: parent.width
        height: Tok.groesse.debugbar_height * fenster.s
        color: Tok.farbe.statusbar
        Rectangle {
            anchors.bottom: parent.bottom
            width: parent.width
            height: Tok.border.default
            color: Tok.farbe.line_soft
        }
        Row {
            anchors.verticalCenter: parent.verticalCenter
            x: Tok.groesse.statusbar_padding[1] * fenster.s
            width: parent.width - 2 * x
            spacing: Tok.space.l * fenster.s
            Text {
                id: debugEtikett
                objectName: "debugEtikett"
                anchors.verticalCenter: parent.verticalCenter
                text: "ERKANNT"
                textFormat: Text.PlainText
                font.family: Tok.schrift.familie_mono
                font.pixelSize: Tok.schrift.groesse.status_label * fenster.s
                font.letterSpacing: 0.1 * Tok.schrift.groesse.status_label * fenster.s
                color: Tok.farbe.warn
            }
            Text {
                id: debugText
                objectName: "debugText"
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width - debugEtikett.width - debugErkenner.width - debugZeit.width - 3 * parent.spacing
                text: zustand.debugText
                textFormat: Text.PlainText
                maximumLineCount: 1
                elide: Text.ElideRight
                font.family: Tok.schrift.familie_mono
                font.pixelSize: Tok.schrift.groesse.debug * fenster.s
                color: Tok.farbe.text
            }
            Text {
                id: debugErkenner
                objectName: "debugErkenner"
                anchors.verticalCenter: parent.verticalCenter
                text: zustand.debugErkenner
                textFormat: Text.PlainText
                font.family: Tok.schrift.familie_mono
                font.pixelSize: Tok.schrift.groesse.window_time * fenster.s
                color: Tok.farbe.text_muted
            }
            Text {
                id: debugZeit
                objectName: "debugZeit"
                anchors.verticalCenter: parent.verticalCenter
                text: zustand.debugZeit
                textFormat: Text.PlainText
                font.family: Tok.schrift.familie_mono
                font.pixelSize: Tok.schrift.groesse.window_time * fenster.s
                color: Tok.farbe.text_muted
            }
        }
    }

    BannerStapel {
        id: bannerStapel
        x: Tok.groesse.kern_width * fenster.s
        y: fenster.kopfHoehe + Tok.groesse.window_inset.top * fenster.s
        width: fenster.width - x - Tok.groesse.window_inset.right * fenster.s
        skala: fenster.s
    }

    // Panel für Langfassung (SWR-UI-003) bzw. Schrittansicht (SWR-UI-005); im Leerzustand entfällt es
    Rectangle {
        id: panel
        objectName: "panel"
        visible: zustand.inhaltArt !== "leer"
        x: bannerStapel.x
        y: bannerStapel.y + bannerStapel.height + (bannerStapel.height > 0 ? Tok.space.s * fenster.s : 0)
        width: bannerStapel.width
        height: fenster.height - y - Tok.groesse.panel_margin[2] * fenster.s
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

    // Zusatzfenster (SWR-UI-006): ein eigenes Fenster je Eintrag des Stapels
    Instantiator {
        id: zusatz
        model: zustand.fenster
        delegate: ZusatzFenster {
            haupt: fenster
        }
    }

    // „Weiter runter/hoch“ (SWR-UI-008): oberstes Zusatzfenster, sonst die Langfassung
    Connections {
        target: zustand
        function onScrollen(richtung) {
            if (zusatz.count > 0)
                zusatz.objectAt(zusatz.count - 1).scrolle(richtung)
            else if (langfassung.visible)
                langfassung.seite(richtung)
        }
    }
}
