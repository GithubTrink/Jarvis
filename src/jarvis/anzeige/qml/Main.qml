import QtQuick
import QtQuick.Window

// Hauptfenster (SWR-UI-001): rahmenlos, Vollbild, ohne Menü/Werkzeugleiste, Schließen wird ignoriert.
Window {
    id: fenster
    objectName: "hauptfenster"
    flags: Qt.Window | Qt.FramelessWindowHint
    color: Tok.farbe.bg
    title: "Jarvis"

    readonly property real s: Math.max(0.75, Math.min(2.0, height / 1080))

    onClosing: (close) => { close.accepted = false }

    StatusBar {
        id: statusleiste
        x: 0
        y: 0
        width: parent.width
        skala: fenster.s
    }

    BannerStapel {
        x: Tok.groesse.kern_width * fenster.s
        y: statusleiste.height + Tok.groesse.window_inset.top * fenster.s
        width: fenster.width - x - Tok.groesse.window_inset.right * fenster.s
        skala: fenster.s
    }
}
