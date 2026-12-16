# SPIKE-003 – Echo-Test

Mikrofon `alsa_input.usb-CMEDIA_USB_PnP_Audio_Device-00.mono-fallback` · Lautsprecher `alsa_output.pci-0000_00_1f.3.hdmi-stereo` · aufgenommen 2026-12-16T17:43:51

Fehlauslösung = Sprache erkannt (Silero VAD), während nur Jarvis spricht – führt im Betrieb zur Selbstunterbrechung. Ziel: 0 mit Echo-Unterdrückung, »Stopp« trotzdem erkannt.

| Lauf | Pegel während Rede dBFS | Fehlauslösungen (VAD) | Fehl-Sprache s | Fehlabschnitte s | »Stopp« erkannt | Text im Stopp-Fenster |
|---|---|---|---|---|---|---|
| roh_still | -26.2 | 1 | 14.5 | 0.5–15.0 | – |  |
| roh_stopp | -22.6 | 1 | 13.9 | 1.1–15.0 | nein | eine Stücke sorgende Togen, dann berechnet es Schrittfisch. |
| aec_still | -48.2 | 1 | 1.4 | 0.7–2.1 | – |  |
| aec_stopp | -30.2 | 0 | 0.0 | – | ja | Stopp! |