import QtQuick
import QtQuick.Window
import QtQml

// Kernfenster: klein, rahmenlos, immer sichtbar. Oben das Ring-Symbol, darunter Zustand, Modus und Kosten.
// Langfassung, Schrittansicht und Zusatzfenster öffnen sich bei Bedarf in eigenen Fenstern links davon.
Window {
    id: fenster
    objectName: "hauptfenster"
    flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    color: Tok.farbe.bg
    title: "Jarvis"

    readonly property real k: 0.7                      // Größe der Elemente im kleinen Fenster
    readonly property real rand: 20
    readonly property real s: Math.max(0.75, Math.min(2.0, Screen.height / 1080))   // Größe der Inhaltsfenster
    // Platz der Inhaltsfenster: links vom Kernfenster, volle Bildschirmhöhe abzüglich Rand
    readonly property real bildLinks: Screen.virtualX
    readonly property real inhaltBreite: Math.max(480 * s, Math.min(1100 * s, x - bildLinks - 32 * s))
    readonly property real inhaltX: x - 16 * s - inhaltBreite
    readonly property real inhaltY: Screen.virtualY + 40 * s
    readonly property real inhaltHoehe: Math.max(300, Screen.height - 80 * s)

    width: 440
    height: spalte.height + 2 * rand

    onClosing: (close) => { close.accepted = false }

    // Fenster mit der Maus verschieben (rahmenlos: das Fenstersystem übernimmt das Ziehen)
    MouseArea {
        anchors.fill: parent
        onPressed: fenster.startSystemMove()
    }

    // Kreuz oben rechts: beendet Jarvis
    Rectangle {
        id: beendenKreuz
        objectName: "beendenKreuz"
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        width: Tok.groesse.window_close_button
        height: width
        color: "transparent"
        border.width: Tok.border.default
        border.color: beendenMaus.containsMouse ? Tok.farbe.warn : Tok.farbe.line
        z: 10
        Accessible.role: Accessible.Button
        Accessible.name: "Jarvis beenden"
        Accessible.onPressAction: zustand.beenden()
        Text {
            anchors.centerIn: parent
            text: "×"
            textFormat: Text.PlainText
            font.family: Tok.schrift.familie
            font.pixelSize: Tok.schrift.groesse.window_title
            color: Tok.farbe.text
        }
        MouseArea {
            id: beendenMaus
            anchors.fill: parent
            hoverEnabled: true
            onClicked: zustand.beenden()
        }
    }

    Column {
        id: spalte
        x: fenster.rand
        y: fenster.rand
        width: parent.width - 2 * fenster.rand
        spacing: 14

        Kern {
            objectName: "kernSymbol"
            anchors.horizontalCenter: parent.horizontalCenter
            groesse: 240
            art: zustand.symbolFarbe
        }

        Text {
            objectName: "zustandText"
            width: parent.width
            text: zustand.zustandText
            textFormat: Text.PlainText
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
            color: Tok.farbe.text
            font.family: Tok.schrift.familie
            font.pixelSize: 26
            font.bold: true
            Accessible.role: Accessible.StaticText
            Accessible.name: zustand.zustandText + ", Modus " + zustand.modusText + ", heute " + zustand.heuteText
                             + ", Monat " + zustand.monatText + ", Rest " + zustand.restText
        }

        Rectangle {
            width: parent.width
            height: Tok.border.default
            color: Tok.farbe.line
        }

        Column {
            id: angaben
            width: parent.width
            spacing: 10
            readonly property real halb: (width - 10) / 2

            Segment {
                name: "modus"
                etikett: "MODUS"
                wert: zustand.modusText
                wertFarbe: Tok.farbe.accent
                skala: fenster.k
                width: angaben.width
            }
            Row {
                spacing: 10
                Segment {
                    name: "heute"
                    etikett: zustand.heuteLabel
                    etikettFarbe: zustand.geschaetzt ? Tok.farbe.warn : Tok.farbe.text_muted
                    wert: zustand.heuteText
                    mono: true
                    skala: fenster.k
                    width: angaben.halb
                }
                Segment {
                    name: "monat"
                    etikett: zustand.monatLabel
                    etikettFarbe: zustand.geschaetzt ? Tok.farbe.warn : Tok.farbe.text_muted
                    wert: zustand.monatText
                    mono: true
                    skala: fenster.k
                    width: angaben.halb
                }
            }
            Segment {
                name: "rest"
                etikett: zustand.restLabel
                etikettFarbe: zustand.geschaetzt ? Tok.farbe.warn : Tok.farbe.text_muted
                wert: zustand.restText
                wertFarbe: Tok.farbe[zustand.restFarbe]
                mono: true
                skala: fenster.k
                width: angaben.width
            }
            Segment {
                name: "modell"
                visible: zustand.modellText !== ""
                etikett: "MODELL"
                wert: zustand.modellText
                wertFarbe: Tok.farbe[zustand.modellFarbe]
                wertGroesse: Tok.schrift.groesse.status_value_small
                skala: fenster.k
                width: angaben.width
            }
            Segment {
                name: "offline"
                visible: zustand.offline
                etikett: "VERBINDUNG"
                wert: "offline"
                wertFarbe: Tok.farbe.warn
                wertGroesse: Tok.schrift.groesse.status_value_small
                skala: fenster.k
                width: angaben.width
            }
        }

        // Debugzeile: nur bei Debug an
        Rectangle {
            id: debugzeile
            objectName: "debugZeile"
            visible: zustand.debugSichtbar
            width: parent.width
            height: visible ? debugSpalte.height + 16 : 0
            color: Tok.farbe.statusbar
            border.width: Tok.border.default
            border.color: Tok.farbe.line_soft
            Column {
                id: debugSpalte
                x: 10
                y: 8
                width: parent.width - 20
                Row {
                    spacing: 12
                    Text {
                        id: debugEtikett
                        objectName: "debugEtikett"
                        text: "ERKANNT"
                        textFormat: Text.PlainText
                        font.family: Tok.schrift.familie_mono
                        font.pixelSize: 12
                        color: Tok.farbe.warn
                    }
                    Text {
                        id: debugErkenner
                        objectName: "debugErkenner"
                        text: zustand.debugErkenner
                        textFormat: Text.PlainText
                        font.family: Tok.schrift.familie_mono
                        font.pixelSize: 12
                        color: Tok.farbe.text_muted
                    }
                    Text {
                        id: debugZeit
                        objectName: "debugZeit"
                        text: zustand.debugZeit
                        textFormat: Text.PlainText
                        font.family: Tok.schrift.familie_mono
                        font.pixelSize: 12
                        color: Tok.farbe.text_muted
                    }
                }
                Text {
                    id: debugText
                    objectName: "debugText"
                    width: parent.width
                    text: zustand.debugText
                    textFormat: Text.PlainText
                    maximumLineCount: 1
                    elide: Text.ElideRight
                    font.family: Tok.schrift.familie_mono
                    font.pixelSize: 14
                    color: Tok.farbe.text
                }
            }
        }

        BannerStapel {
            id: bannerStapel
            width: parent.width
            skala: fenster.k
        }
    }

    // Langfassung bzw. Schrittansicht: eigenes Fenster, nur wenn es Inhalt gibt
    InhaltFenster {
        id: inhalt
        haupt: fenster
    }

    // Zusatzfenster: ein eigenes Fenster je Eintrag des Stapels
    Instantiator {
        id: zusatz
        model: zustand.fenster
        delegate: ZusatzFenster {
            haupt: fenster
        }
    }

    // „Weiter runter/hoch“: oberstes Zusatzfenster, sonst die Langfassung
    Connections {
        target: zustand
        function onScrollen(richtung) {
            if (zusatz.count > 0)
                zusatz.objectAt(zusatz.count - 1).scrolle(richtung)
            else
                inhalt.scrolle(richtung)
        }
    }
}
