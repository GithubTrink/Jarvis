import QtQuick

// Schrittansicht (SWR-UI-005): senkrechte Zeitleiste; erledigt = Haken + grün, aktuell = gefüllter Kreis + Rahmen + Wort
// „AKTUELL“, offen = Rand. Zustand nie nur über Farbe. Der aktuelle Schritt wird in den sichtbaren Bereich gescrollt.
// Ein Klick hebt einen Schritt nur lokal kurz hervor (kein Steuerbefehl an den Kern).
Flickable {
    id: ansicht
    property var schritte: []
    property real skala: 1

    clip: true
    boundsBehavior: Flickable.StopAtBounds
    flickableDirection: Flickable.VerticalFlick
    contentWidth: width
    contentHeight: spalte.height
    activeFocusOnTab: true
    Accessible.role: Accessible.List
    Accessible.name: "Schritte"

    function zeigeAktuellen() {
        for (var i = 0; i < wiederholer.count; i++) {
            var e = wiederholer.itemAt(i)
            if (e && e.status === "aktuell") {
                if (e.y < contentY) contentY = e.y
                else if (e.y + e.height > contentY + height) contentY = Math.min(e.y, e.y + e.height - height)
                return
            }
        }
    }
    onSchritteChanged: contentY = 0
    onContentHeightChanged: zeigeAktuellen()  // Lage steht erst nach dem Layout fest

    Column {
        id: spalte
        width: ansicht.width
        spacing: Tok.space.m * ansicht.skala

        Repeater {
            id: wiederholer
            model: ansicht.schritte
            onItemAdded: Qt.callLater(ansicht.zeigeAktuellen)
            delegate: Rectangle {
                id: schritt
                objectName: "schritt"
                required property var modelData
                readonly property string status: modelData.status
                readonly property string beschreibung: modelData.beschreibung
                property bool hervorgehoben: false
                width: spalte.width
                height: Math.max(kreis.height, schrittText.height) + 2 * Tok.space.m * ansicht.skala
                color: status === "aktuell" || hervorgehoben ? Qt.alpha(Tok.farbe.accent, 0.08) : "transparent"
                border.width: status === "aktuell" || hervorgehoben ? Tok.border.default : 0
                border.color: Tok.farbe.accent
                Accessible.role: Accessible.ListItem
                Accessible.name: beschreibung

                Rectangle {
                    id: kreis
                    objectName: "schrittKreis"
                    x: Tok.space.m * ansicht.skala
                    anchors.verticalCenter: parent.verticalCenter
                    width: Tok.groesse.step_circle * ansicht.skala
                    height: width
                    radius: width / 2
                    color: schritt.status === "aktuell" ? Tok.farbe.accent
                           : (schritt.status === "erledigt" ? Tok.farbe.success_bg : "transparent")
                    border.width: Math.max(3, Tok.border.strong)
                    border.color: schritt.status === "erledigt" ? Tok.farbe.success
                                  : (schritt.status === "aktuell" ? Tok.farbe.accent : Tok.farbe.ring_mid)
                    Text {
                        objectName: "schrittMarke"
                        anchors.centerIn: parent
                        text: schritt.status === "erledigt" ? "✓" : schritt.modelData.nr
                        textFormat: Text.PlainText
                        font.family: Tok.schrift.familie
                        font.bold: true
                        font.pixelSize: Tok.schrift.groesse.step_number * ansicht.skala
                        color: schritt.status === "aktuell" ? Tok.farbe.text_on_accent
                               : (schritt.status === "erledigt" ? Tok.farbe.success : Tok.farbe.text)
                    }
                }

                Column {
                    id: schrittText
                    x: kreis.x + kreis.width + Tok.space.l * ansicht.skala
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width - x - Tok.space.l * ansicht.skala
                    spacing: Tok.space.xxs * ansicht.skala
                    Text {
                        objectName: "schrittAktuellWort"
                        visible: schritt.status === "aktuell"
                        text: "AKTUELL"
                        textFormat: Text.PlainText
                        font.family: Tok.schrift.familie_mono
                        font.pixelSize: Tok.schrift.groesse.status_label * ansicht.skala
                        font.letterSpacing: 0.1 * Tok.schrift.groesse.status_label * ansicht.skala
                        color: Tok.farbe.accent
                    }
                    Text {
                        objectName: "schrittTitel"
                        width: parent.width
                        text: schritt.modelData.titel
                        textFormat: Text.PlainText
                        wrapMode: Text.WrapAtWordBoundaryOrAnywhere
                        font.family: Tok.schrift.familie
                        font.bold: true
                        font.pixelSize: Tok.schrift.groesse.step_title * ansicht.skala
                        color: schritt.status === "erledigt" ? Tok.farbe.success : Tok.farbe.text
                    }
                    Text {
                        objectName: "schrittDetail"
                        visible: schritt.modelData.detail !== ""
                        width: parent.width
                        text: schritt.modelData.detail
                        textFormat: Text.PlainText
                        wrapMode: Text.WrapAtWordBoundaryOrAnywhere
                        font.family: Tok.schrift.familie
                        font.pixelSize: Tok.schrift.groesse.step_detail * ansicht.skala
                        color: schritt.status === "aktuell" ? Tok.farbe.text : Tok.farbe.text_muted
                    }
                }

                MouseArea {
                    anchors.fill: parent
                    onClicked: { schritt.hervorgehoben = true; zurueck.restart() }
                }
                Timer {
                    id: zurueck
                    interval: 800
                    onTriggered: schritt.hervorgehoben = false
                }
            }
        }
    }
}
