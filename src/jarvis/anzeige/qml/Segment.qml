import QtQuick

// Ein Segment der Statusleiste: Etikett (Großbuchstaben) über dem Wert.
Rectangle {
    id: segment
    property string name: ""
    property string etikett: ""
    property string wert: ""
    property color etikettFarbe: Tok.farbe.text_muted
    property color wertFarbe: Tok.farbe.text
    property bool mono: false
    property real wertGroesse: Tok.schrift.groesse.status_value
    property real skala: 1
    property real mindestBreite: 0

    color: Tok.farbe.segment
    border.color: Tok.farbe.line
    border.width: 1
    implicitWidth: Math.max(mindestBreite * skala,
                            Math.max(etikettText.implicitWidth, wertText.implicitWidth)
                            + 2 * Tok.groesse.segment_padding[1] * skala)
    implicitHeight: Tok.groesse.statusbar_height * skala - 2 * Tok.groesse.statusbar_padding[0] * skala

    Column {
        anchors.verticalCenter: parent.verticalCenter
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: Tok.groesse.segment_padding[1] * segment.skala
        anchors.rightMargin: anchors.leftMargin
        Text {
            id: etikettText
            objectName: segment.name + "Label"
            width: parent.width
            text: segment.etikett
            textFormat: Text.PlainText
            color: segment.etikettFarbe
            font.family: Tok.schrift.familie_mono
            font.pixelSize: Tok.schrift.groesse.status_label * segment.skala
            font.letterSpacing: 0.1 * Tok.schrift.groesse.status_label * segment.skala
            elide: Text.ElideRight
        }
        Text {
            id: wertText
            objectName: segment.name + "Text"
            width: parent.width
            text: segment.wert
            textFormat: Text.PlainText
            color: segment.wertFarbe
            font.family: segment.mono ? Tok.schrift.familie_mono : Tok.schrift.familie
            font.pixelSize: segment.wertGroesse * segment.skala
            font.bold: !segment.mono
            elide: Text.ElideRight
        }
    }
}
