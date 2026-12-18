import QtQuick

// Banner-Stapel (SWR-UI-009): Meldungen in Worten, nicht wegklickbar; Reihenfolge und Ablauf kommen aus dem Zustandsobjekt.
Column {
    id: stapel
    property real skala: 1
    spacing: Tok.space.s * skala

    Repeater {
        model: zustand.banner
        delegate: Rectangle {
            id: banner
            required property var modelData
            readonly property string stufe: modelData.stufe
            width: stapel.width
            height: zeile.implicitHeight + 2 * Tok.groesse.banner_padding[0] * stapel.skala
            color: stufe === "fehler" ? Tok.farbe.error_bg : (stufe === "warnung" ? Tok.farbe.warn_bg : Tok.farbe.info_bg)
            border.width: 2
            border.color: stufe === "fehler" ? Tok.farbe.error : (stufe === "warnung" ? Tok.farbe.warn : Tok.farbe.accent)
            Accessible.role: stufe === "info" ? Accessible.StaticText : Accessible.AlertMessage
            Accessible.name: modelData.text

            Row {
                id: zeile
                anchors.verticalCenter: parent.verticalCenter
                x: Tok.groesse.banner_padding[1] * stapel.skala
                width: parent.width - 2 * x
                spacing: Tok.space.m * stapel.skala
                Text {
                    // Symbol zusätzlich zur Farbe (nie nur Farbe)
                    text: banner.stufe === "fehler" ? "×" : (banner.stufe === "warnung" ? "!" : "i")
                    textFormat: Text.PlainText
                    font.bold: true
                    font.family: Tok.schrift.familie
                    font.pixelSize: 30 * stapel.skala
                    color: banner.border.color
                }
                Text {
                    objectName: "bannerText"
                    width: parent.width - parent.spacing - 30 * stapel.skala
                    text: banner.modelData.text
                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap
                    font.family: Tok.schrift.familie
                    font.pixelSize: Tok.schrift.groesse.banner * stapel.skala
                    color: banner.stufe === "fehler" ? Tok.farbe.error_text
                           : (banner.stufe === "warnung" ? Tok.farbe.warn_text : Tok.farbe.text)
                }
            }
        }
    }
}
