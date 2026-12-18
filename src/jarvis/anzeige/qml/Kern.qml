import QtQuick

// Ring-Symbol von Jarvis: äußerer gestrichelter Ring, mittlerer Ring, Bogen und leuchtender Kern.
// ``art`` ist die Symbolfarbe des Zustands: accent (hört zu), warn (arbeitet), speak (spricht), error (Mute),
// inactive (startet / Kern nicht verbunden).
Item {
    id: kern
    property string art: "accent"
    property real groesse: 240
    readonly property real m: groesse / 2
    readonly property bool aus: art === "inactive" || art === "error"
    property real aussenWinkel: 0
    property real bogenWinkel: 0
    property real puls: 0

    width: groesse
    height: groesse
    opacity: art === "inactive" ? 0.45 : 1.0
    Accessible.role: Accessible.Graphic
    Accessible.name: "Jarvis-Symbol"

    NumberAnimation on aussenWinkel {
        from: 0; to: 360; duration: 60000; loops: Animation.Infinite
        running: kern.art === "accent"
    }
    NumberAnimation on bogenWinkel {
        from: 0; to: 360; duration: 2000; loops: Animation.Infinite
        running: kern.art === "warn"
    }
    SequentialAnimation on puls {
        loops: Animation.Infinite
        running: kern.art === "speak"
        NumberAnimation { from: 0; to: 1; duration: 450; easing.type: Easing.InOutSine }
        NumberAnimation { from: 1; to: 0; duration: 450; easing.type: Easing.InOutSine }
    }

    Canvas {
        id: aussen
        anchors.fill: parent
        rotation: kern.art === "accent" ? kern.aussenWinkel : 0
        property color farbe: kern.aus ? Tok.farbe.inactive : Tok.farbe.accent
        onFarbeChanged: requestPaint()
        onPaint: {
            var c = getContext("2d")
            c.reset()
            c.strokeStyle = farbe
            c.lineWidth = 2
            c.setLineDash([3, 9])
            c.beginPath()
            c.arc(kern.m, kern.m, kern.m * 0.95, 0, 2 * Math.PI)
            c.stroke()
        }
    }
    Rectangle {
        anchors.centerIn: parent
        width: kern.groesse * 0.8
        height: width
        radius: width / 2
        color: "transparent"
        border.width: 2
        border.color: Tok.farbe.ring_mid
    }
    Canvas {
        id: bogen
        anchors.fill: parent
        rotation: kern.art === "warn" ? kern.bogenWinkel : -90
        property color farbe: kern.art === "warn" ? Tok.farbe.warn : (kern.aus ? Tok.farbe.inactive : Tok.farbe.accent)
        onFarbeChanged: requestPaint()
        onPaint: {
            var c = getContext("2d")
            c.reset()
            c.strokeStyle = farbe
            c.globalAlpha = 0.85
            c.lineWidth = 6
            c.lineCap = "round"
            c.beginPath()
            c.arc(kern.m, kern.m, kern.m * 0.7, 0, 1.2)
            c.stroke()
        }
    }
    Canvas {
        id: leuchtkern
        anchors.centerIn: parent
        width: kern.groesse * 0.48
        height: width
        scale: kern.art === "speak" ? 0.94 + kern.puls * 0.16 : 1.0
        property bool aus: kern.aus
        onAusChanged: requestPaint()
        onPaint: {
            var c = getContext("2d")
            c.reset()
            var r = width / 2
            if (aus) {
                c.fillStyle = Tok.farbe.core_off
            } else {
                var g = c.createRadialGradient(r, r, 0, r, r, r)
                g.addColorStop(0.0, "#d9f6ff")
                g.addColorStop(0.35, "#4fd8ff")
                g.addColorStop(1.0, "#0a3550")
                c.fillStyle = g
            }
            c.beginPath()
            c.arc(r, r, r, 0, 2 * Math.PI)
            c.fill()
        }
    }
    // Mute: durchgestrichen
    Rectangle {
        visible: kern.art === "error"
        anchors.centerIn: parent
        width: kern.groesse * 0.8
        height: 8
        radius: 4
        rotation: -45
        color: Tok.farbe.error
    }
}
