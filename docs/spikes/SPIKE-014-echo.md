# SPIKE-014 – Echo-Test mit Echo-Unterdrückung

10 Läufe · Mikrofon `alsa_input.usb-CMEDIA_USB_PnP_Audio_Device-00.mono-fallback` · Lautsprecher `alsa_output.pci-0000_00_1f.3.hdmi-stereo`

Fehlauslösung = Sprachaktivität erkannt, während nur Jarvis spricht (nach 2 s Einschwingzeit). Ziel SWR-VOICE-003: keine in ≥ 9 von 10 Läufen.

| Lauf | Pegel dBFS | Fehlauslösungen 300 ms | Fehlauslösungen 500 ms | Fehlauslösungen 700 ms |
|---|---|---|---|---|
| d14_aec_still_01 | -53.6 | 0 | 0 | 0 |
| d14_aec_still_02 | -69.7 | 0 | 0 | 0 |
| d14_aec_still_03 | -70.0 | 0 | 0 | 0 |
| d14_aec_still_04 | -69.2 | 0 | 0 | 0 |
| d14_aec_still_05 | -69.0 | 0 | 0 | 0 |
| d14_aec_still_06 | -27.5 | 0 | 0 | 0 |
| d14_aec_still_07 | -57.3 | 0 | 0 | 0 |
| d14_aec_still_08 | -68.0 | 0 | 0 | 0 |
| d14_aec_still_09 | -66.7 | 0 | 0 | 0 |
| d14_aec_still_10 | -66.0 | 0 | 0 | 0 |

Läufe ohne Fehlauslösung: 300 ms: 10 von 10, 500 ms: 10 von 10, 700 ms: 10 von 10
