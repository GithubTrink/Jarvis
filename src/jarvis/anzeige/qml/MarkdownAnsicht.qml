import QtQuick
import QtQuick.Layouts

// Aufbereitete Markdown-Blöcke in einer scrollbaren Fläche; wird für die Langfassung und für Zusatzfenster
// benutzt. Die Blöcke kommen fertig aus dem Python-Teil (anzeige/markdown.py): jedes Feld ist Klartext und wird mit
// Text.PlainText gezeigt – kein HTML, keine Links, keine Bilder.
// Scrollen um eine Bildschirmseite: seite("runter" | "hoch"); am Ende bleibt die Position stehen.
Flickable {
    id: ansicht
    property var bloecke: []
    property real skala: 1
    property real textBreite: Tok.groesse.prose_max_width
    property real bodyGroesse: Tok.schrift.groesse.body
    property real tabellenGroesse: Tok.schrift.groesse.table
    readonly property real seitenanteil: 0.8
    readonly property real maxY: Math.max(0, contentHeight - height)

    clip: true
    boundsBehavior: Flickable.StopAtBounds
    flickableDirection: Flickable.VerticalFlick
    contentWidth: width
    contentHeight: spalte.height
    activeFocusOnTab: true
    Accessible.role: Accessible.Document
    Accessible.name: "Inhalt"

    onBloeckeChanged: contentY = 0

    function scrolleUm(dy) {
        contentY = Math.max(0, Math.min(maxY, contentY + dy))
    }
    function seite(richtung) {
        scrolleUm((richtung === "runter" ? 1 : -1) * seitenanteil * height)
    }

    Keys.onPressed: (e) => {
        var zeile = 3 * bodyGroesse * skala
        if (e.key === Qt.Key_Down) scrolleUm(zeile)
        else if (e.key === Qt.Key_Up) scrolleUm(-zeile)
        else if (e.key === Qt.Key_PageDown) seite("runter")
        else if (e.key === Qt.Key_PageUp) seite("hoch")
        else if (e.key === Qt.Key_Home) contentY = 0
        else if (e.key === Qt.Key_End) contentY = maxY
        else return
        e.accepted = true
    }

    Column {
        id: spalte
        width: ansicht.width
        spacing: Tok.space.l * ansicht.skala

        Repeater {
            model: ansicht.bloecke
            delegate: Column {
                id: block
                required property var modelData
                readonly property string art: modelData.art
                width: spalte.width
                spacing: Tok.space.xs * ansicht.skala

                // Überschrift: h2 weiß, h3 Cyan
                Repeater {
                    model: block.art === "h" ? 1 : 0
                    delegate: Text {
                        objectName: "ueberschrift"
                        width: Math.min(parent.width, ansicht.textBreite * ansicht.skala)
                        text: block.art === "h" ? block.modelData.text : ""
                        textFormat: Text.PlainText
                        wrapMode: Text.WrapAtWordBoundaryOrAnywhere
                        font.family: Tok.schrift.familie
                        font.bold: true
                        font.pixelSize: (block.art === "h" && block.modelData.stufe === 3
                                         ? Tok.schrift.groesse.h3 : Tok.schrift.groesse.h2) * ansicht.skala
                        color: block.art === "h" && block.modelData.stufe === 3 ? Tok.farbe.accent : Tok.farbe.text_strong
                        Accessible.role: Accessible.Heading
                        Accessible.name: text
                    }
                }

                // Formel: als Bild gesetzt (image://formel, Mathtext); geht das nicht, steht der Formeltext da
                Repeater {
                    model: block.art === "formel" ? 1 : 0
                    delegate: Item {
                        width: block.width
                        height: Math.max(bild.height, roh.visible ? roh.height : 0)
                        Image {
                            id: bild
                            objectName: "formelBild"
                            source: block.art === "formel" ? "image://formel/" + encodeURIComponent(block.modelData.text) : ""
                            asynchronous: true
                            fillMode: Image.PreserveAspectFit
                            width: Math.min(parent.width, implicitWidth * ansicht.skala)
                            height: status === Image.Ready ? implicitHeight * width / implicitWidth : 0
                            Accessible.role: Accessible.StaticText
                            Accessible.name: block.modelData.text
                        }
                        Text {
                            id: roh
                            objectName: "formelText"
                            visible: bild.status === Image.Error
                            width: Math.min(parent.width, ansicht.textBreite * ansicht.skala)
                            text: block.art === "formel" ? block.modelData.text : ""
                            textFormat: Text.PlainText
                            wrapMode: Text.WrapAtWordBoundaryOrAnywhere
                            font.family: Tok.schrift.familie_mono
                            font.pixelSize: ansicht.bodyGroesse * ansicht.skala
                            color: Tok.farbe.text
                        }
                    }
                }

                // Absatz; der erste Absatz ist der Vorspann mit Linie links
                Repeater {
                    model: block.art === "absatz" ? 1 : 0
                    delegate: Row {
                        spacing: Tok.space.m * ansicht.skala
                        Rectangle {
                            visible: absatz.vorspann
                            width: Tok.groesse.lead_border
                            height: absatz.height
                            color: Tok.farbe.accent
                        }
                        Text {
                            id: absatz
                            objectName: "absatz"
                            property bool vorspann: block.art === "absatz" && block.modelData.vorspann === true
                            width: Math.min(ansicht.width, ansicht.textBreite * ansicht.skala)
                                   - (vorspann ? Tok.groesse.lead_border + Tok.space.m * ansicht.skala : 0)
                            text: block.art === "absatz" ? block.modelData.text : ""
                            textFormat: Text.PlainText
                            wrapMode: Text.WrapAtWordBoundaryOrAnywhere
                            lineHeight: Tok.schrift.zeilenhoehe.body
                            font.family: Tok.schrift.familie
                            font.pixelSize: ansicht.bodyGroesse * ansicht.skala
                            color: vorspann ? Tok.farbe.text_lead : Tok.farbe.text
                        }
                    }
                }

                // Liste (geordnet oder nicht), Einzug 40 px
                Repeater {
                    model: block.art === "liste" ? 1 : 0
                    delegate: Column {
                        spacing: Tok.space.xxs * ansicht.skala * 1.5
                        Repeater {
                            model: block.art === "liste" ? block.modelData.eintraege : []
                            delegate: Row {
                                id: zeile
                                required property int index
                                required property string modelData
                                leftPadding: Tok.space.xxl * ansicht.skala
                                spacing: Tok.space.xs * ansicht.skala
                                Text {
                                    objectName: "listenmarke"
                                    width: ansicht.bodyGroesse * 1.5 * ansicht.skala
                                    horizontalAlignment: Text.AlignRight
                                    text: block.modelData.geordnet ? (zeile.index + 1) + "." : "•"
                                    textFormat: Text.PlainText
                                    font.family: Tok.schrift.familie
                                    font.pixelSize: ansicht.bodyGroesse * ansicht.skala
                                    color: Tok.farbe.accent
                                }
                                Text {
                                    objectName: "listeneintrag"
                                    width: Math.min(ansicht.width, ansicht.textBreite * ansicht.skala)
                                           - zeile.leftPadding - ansicht.bodyGroesse * 1.5 * ansicht.skala - zeile.spacing
                                    text: zeile.modelData
                                    textFormat: Text.PlainText
                                    wrapMode: Text.WrapAtWordBoundaryOrAnywhere
                                    font.family: Tok.schrift.familie
                                    font.pixelSize: ansicht.bodyGroesse * ansicht.skala
                                    color: Tok.farbe.text
                                }
                            }
                        }
                    }
                }

                // Tabelle: höchstens Panelbreite, gleich breite Spalten, Zellen umbrechen
                Repeater {
                    model: block.art === "tabelle" ? 1 : 0
                    delegate: GridLayout {
                        id: tabelle
                        width: parent.width
                        columns: block.art === "tabelle" ? Math.max(1, block.modelData.kopf.length) : 1
                        columnSpacing: 0
                        rowSpacing: 0
                        Repeater {
                            model: block.art === "tabelle"
                                   ? block.modelData.kopf.concat([].concat.apply([], block.modelData.zeilen)) : []
                            delegate: Rectangle {
                                required property int index
                                required property string modelData
                                readonly property bool istKopf: index < tabelle.columns
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                Layout.preferredWidth: 1
                                implicitHeight: zelle.implicitHeight + 2 * 8 * ansicht.skala
                                color: istKopf ? Tok.farbe.code_inline_bg : "transparent"
                                border.width: Tok.border.thin
                                border.color: Tok.farbe.line_table
                                Text {
                                    id: zelle
                                    objectName: "tabellenzelle"
                                    property bool kopf: parent.istKopf
                                    x: 20 * ansicht.skala
                                    y: 8 * ansicht.skala
                                    width: parent.width - 2 * x
                                    text: parent.modelData
                                    textFormat: Text.PlainText
                                    wrapMode: Text.WrapAtWordBoundaryOrAnywhere
                                    font.family: Tok.schrift.familie
                                    font.bold: kopf
                                    font.pixelSize: ansicht.tabellenGroesse * ansicht.skala
                                    color: kopf ? Tok.farbe.accent : Tok.farbe.text
                                }
                            }
                        }
                    }
                }

                // Hinweis, wenn die Tabelle im Modell gekürzt wurde (Grenzen in anzeige/markdown.py)
                Repeater {
                    model: block.art === "tabelle" && block.modelData.gekuerzt === true ? 1 : 0
                    delegate: Text {
                        objectName: "tabellenHinweis"
                        visible: block.art === "tabelle" && block.modelData.gekuerzt === true
                        text: "… Tabelle gekürzt"
                        textFormat: Text.PlainText
                        font.family: Tok.schrift.familie
                        font.italic: true
                        font.pixelSize: ansicht.tabellenGroesse * ansicht.skala
                        color: Tok.farbe.warn
                    }
                }

                // Code-Block: Umbruch an der Breite der Fläche, kein waagerechtes Scrollen
                Repeater {
                    model: block.art === "code" ? 1 : 0
                    delegate: Rectangle {
                        objectName: "codeBlock"
                        width: parent.width
                        height: codeText.implicitHeight + 2 * Tok.space.m * ansicht.skala
                        color: Tok.farbe.code_bg
                        Rectangle {
                            width: Tok.groesse.code_border_left
                            height: parent.height
                            color: Tok.farbe.accent
                        }
                        Text {
                            id: codeText
                            objectName: "codeText"
                            x: Tok.groesse.code_border_left + Tok.space.l * ansicht.skala
                            y: Tok.space.m * ansicht.skala
                            width: parent.width - x - Tok.space.l * ansicht.skala
                            text: block.art === "code" ? block.modelData.text : ""
                            textFormat: Text.PlainText
                            wrapMode: Text.WrapAnywhere
                            font.family: Tok.schrift.familie_mono
                            font.pixelSize: Tok.schrift.groesse.code * ansicht.skala
                            color: Tok.farbe.text
                        }
                    }
                }

            }
        }
    }

    // Lage in der Fläche (keine Bedienung, nur Anzeige)
    Rectangle {
        parent: ansicht
        visible: ansicht.maxY > 0
        x: ansicht.width - width
        y: ansicht.height * ansicht.contentY / ansicht.contentHeight
        width: 6 * ansicht.skala
        height: ansicht.height * ansicht.height / ansicht.contentHeight
        color: Tok.farbe.ring_mid
    }

    // Sichtbarer Fokus
    Rectangle {
        parent: ansicht
        anchors.fill: parent
        visible: ansicht.activeFocus
        color: "transparent"
        border.width: Tok.groesse.focus_ring
        border.color: Tok.farbe.warn
    }
}
