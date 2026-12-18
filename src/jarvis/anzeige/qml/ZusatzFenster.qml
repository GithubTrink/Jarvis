import QtQuick
import QtQuick.Window

// Zusatzfenster (SWR-UI-006): Verlauf und Hilfe als eigenes rahmenloses Fenster über der rechten Spalte; links bleibt der
// Kern-Streifen frei, der Ring ist sichtbar. Mehrere Fenster stapeln sich mit 24 px Versatz (index = Stapelplatz).
// Esc oder × schließen das Fenster und melden das dem Kern über das Zustandsobjekt (fenster_geschlossen).
Window {
    id: fenster
    required property var modelData
    required property int index
    property var haupt
    readonly property real s: haupt.s
    readonly property real versatz: index * 24 * s
    readonly property var rand: Tok.groesse.window_inset

    objectName: "zusatzfenster_" + modelData.id
    title: "Jarvis – " + modelData.kopf
    flags: Qt.Window | Qt.FramelessWindowHint
    transientParent: haupt
    color: Tok.farbe.surface_solid
    x: haupt.x + rand.left * s + versatz
    y: haupt.y + haupt.kopfHoehe + rand.top * s + versatz
    width: haupt.width - (rand.left + rand.right) * s - versatz
    height: haupt.height - haupt.kopfHoehe - (rand.top + rand.bottom) * s - versatz
    visible: true

    function scrolle(richtung) {
        ansicht.seite(richtung)
    }

    onClosing: (close) => {
        close.accepted = false
        zustand.schliesseFenster(modelData.id, "maus")
    }
    Component.onCompleted: {
        requestActivate()
        ansicht.forceActiveFocus()
    }

    FocusScope {
        anchors.fill: parent
        focus: true
        Accessible.role: Accessible.Dialog
        Accessible.name: fenster.modelData.kopf + " " + fenster.modelData.titel
        Keys.onEscapePressed: zustand.schliesseFenster(fenster.modelData.id, "tastatur")

        Rectangle {
            anchors.fill: parent
            color: "transparent"
            border.width: Tok.border.default
            border.color: Tok.farbe.accent
        }

        Item {
            id: kopf
            x: Tok.space.xl * fenster.s
            y: Tok.space.s * fenster.s
            width: parent.width - 2 * x
            height: Tok.groesse.window_close_button * fenster.s
            Text {
                id: kopfTyp
                objectName: "fensterKopf"
                anchors.verticalCenter: parent.verticalCenter
                text: fenster.modelData.kopf
                textFormat: Text.PlainText
                font.family: Tok.schrift.familie_mono
                font.pixelSize: Tok.schrift.groesse.panel_header * fenster.s
                font.letterSpacing: 0.1 * Tok.schrift.groesse.panel_header * fenster.s
                color: Tok.farbe.text_muted
            }
            Text {
                objectName: "fensterTitel"
                anchors.verticalCenter: parent.verticalCenter
                x: kopfTyp.width + Tok.space.l * fenster.s
                width: parent.width - x - schliessen.width - Tok.space.m * fenster.s
                text: fenster.modelData.titel
                textFormat: Text.PlainText
                maximumLineCount: 1
                elide: Text.ElideRight
                font.family: Tok.schrift.familie
                font.bold: true
                font.pixelSize: Tok.schrift.groesse.window_title * fenster.s
                color: Tok.farbe.text_strong
            }
            Rectangle {
                id: schliessen
                objectName: "schliessenKnopf"
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                width: Tok.groesse.window_close_button * fenster.s
                height: width
                color: "transparent"
                border.width: Tok.border.default
                border.color: schliessenMaus.containsMouse || activeFocus ? Tok.farbe.warn : Tok.farbe.line
                activeFocusOnTab: true
                Accessible.role: Accessible.Button
                Accessible.name: "Fenster schließen"
                Accessible.onPressAction: zustand.schliesseFenster(fenster.modelData.id, "maus")
                Keys.onReturnPressed: zustand.schliesseFenster(fenster.modelData.id, "tastatur")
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
                    onClicked: zustand.schliesseFenster(fenster.modelData.id, "maus")
                }
            }
        }

        Rectangle {
            id: trenner
            x: kopf.x
            y: kopf.y + kopf.height + Tok.space.s * fenster.s
            width: kopf.width
            height: Tok.border.thin
            color: Tok.farbe.line_soft
        }

        MarkdownAnsicht {
            id: ansicht
            objectName: "fensterAnsicht"
            x: kopf.x
            y: trenner.y + Tok.space.m * fenster.s
            width: kopf.width
            height: hinweis.y - Tok.space.m * fenster.s - y
            skala: fenster.s
            bloecke: fenster.modelData.bloecke
            textBreite: 1300
            bodyGroesse: Tok.schrift.groesse.window_body
            tabellenGroesse: Tok.schrift.groesse.window_body
        }

        Text {
            id: hinweis
            x: kopf.x
            y: parent.height - height - Tok.space.m * fenster.s
            width: kopf.width
            text: "Esc oder × schließt das Fenster · „Weiter runter“ und „Weiter hoch“ blättern · „Zurück“ schließt das oberste Fenster"
            textFormat: Text.PlainText
            elide: Text.ElideRight
            font.family: Tok.schrift.familie
            font.pixelSize: Tok.schrift.groesse.window_hint * fenster.s
            color: Tok.farbe.text_muted
        }
    }
}
