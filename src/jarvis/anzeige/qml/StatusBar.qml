import QtQuick
import QtQuick.Layouts

// Statusleiste (SWR-UI-002): Zustand mit Thema, Modus, [Modell], [Verbindung], Heute, Monat, Rest.
Rectangle {
    id: leiste
    property real skala: 1
    readonly property real pad: Tok.groesse.statusbar_padding[1] * skala

    height: Tok.groesse.statusbar_height * skala
    color: Tok.farbe.statusbar
    Accessible.role: Accessible.StatusBar
    Accessible.name: zustand.zustandText + ", Modus " + zustand.modusText + ", heute " + zustand.heuteText
                     + ", Monat " + zustand.monatText + ", Rest " + zustand.restText

    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: Tok.border.default * 1
        color: Tok.farbe.line
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: leiste.pad
        anchors.rightMargin: leiste.pad
        anchors.topMargin: Tok.groesse.statusbar_padding[0] * leiste.skala
        anchors.bottomMargin: anchors.topMargin
        spacing: Tok.groesse.statusbar_gap * leiste.skala

        // Zustand (füllt die Restbreite)
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: Tok.farbe.segment
            border.color: Tok.farbe[zustand.rahmenFarbe]
            border.width: zustand.rahmenFarbe === "error" ? 2 : 1

            Rectangle {
                id: symbol
                objectName: "zustandSymbol"
                anchors.left: parent.left
                anchors.leftMargin: Tok.groesse.segment_padding[1] * leiste.skala
                anchors.verticalCenter: parent.verticalCenter
                width: Tok.groesse.state_symbol * leiste.skala
                height: width
                radius: width / 2
                color: "transparent"
                border.width: Math.max(3, 6 * leiste.skala)
                border.color: Tok.farbe[zustand.symbolFarbe]
            }
            Column {
                anchors.left: symbol.right
                anchors.leftMargin: Tok.space.m * leiste.skala
                anchors.right: parent.right
                anchors.rightMargin: Tok.groesse.segment_padding[1] * leiste.skala
                anchors.verticalCenter: parent.verticalCenter
                Text {
                    width: parent.width
                    text: "JARVIS"
                    textFormat: Text.PlainText
                    color: Tok.farbe.text_muted
                    font.family: Tok.schrift.familie_mono
                    font.pixelSize: Tok.schrift.groesse.status_label * leiste.skala
                    font.letterSpacing: 0.1 * Tok.schrift.groesse.status_label * leiste.skala
                }
                Text {
                    objectName: "zustandText"
                    width: parent.width
                    text: zustand.zustandText
                    textFormat: Text.PlainText
                    color: Tok.farbe.text
                    font.family: Tok.schrift.familie
                    font.pixelSize: Tok.schrift.groesse.status_value * leiste.skala
                    font.bold: true
                    elide: Text.ElideRight
                }
            }
        }

        Segment {
            name: "modus"
            etikett: "MODUS"
            wert: zustand.modusText
            wertFarbe: Tok.farbe.accent
            skala: leiste.skala
            Layout.fillHeight: true
        }
        Segment {
            name: "modell"
            visible: zustand.modellText !== ""
            etikett: "MODELL"
            wert: zustand.modellText
            wertFarbe: Tok.farbe[zustand.modellFarbe]
            wertGroesse: Tok.schrift.groesse.status_value_small
            skala: leiste.skala
            Layout.fillHeight: true
        }
        Segment {
            name: "offline"
            visible: zustand.offline
            etikett: "VERBINDUNG"
            wert: "offline"
            wertFarbe: Tok.farbe.warn
            wertGroesse: Tok.schrift.groesse.status_value_small
            skala: leiste.skala
            Layout.fillHeight: true
        }
        Segment {
            name: "heute"
            etikett: zustand.heuteLabel
            etikettFarbe: zustand.geschaetzt ? Tok.farbe.warn : Tok.farbe.text_muted
            wert: zustand.heuteText
            mono: true
            mindestBreite: Tok.groesse.segment_money_min_width
            skala: leiste.skala
            Layout.fillHeight: true
        }
        Segment {
            name: "monat"
            etikett: zustand.monatLabel
            etikettFarbe: zustand.geschaetzt ? Tok.farbe.warn : Tok.farbe.text_muted
            wert: zustand.monatText
            mono: true
            mindestBreite: Tok.groesse.segment_money_min_width
            skala: leiste.skala
            Layout.fillHeight: true
        }
        Segment {
            name: "rest"
            etikett: zustand.restLabel
            etikettFarbe: zustand.geschaetzt ? Tok.farbe.warn : Tok.farbe.text_muted
            wert: zustand.restText
            wertFarbe: Tok.farbe[zustand.restFarbe]
            mono: true
            mindestBreite: Tok.groesse.segment_rest_min_width
            skala: leiste.skala
            Layout.fillHeight: true
        }
    }
}
