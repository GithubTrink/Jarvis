# DEC-012 – Ring-Puls mit fester Periode statt Kopplung an die Lautstärke

- **Datum:** 2026-12-21
- **Entscheider:** PO-Delegation (2026-12-20: „du machst deine Entscheidungen als richtige Annahmen“) auf Grundlage der PO-Vorgabe vom 2026-12-21 („bis zum Ende der Ausbaustufe nur Abnahme, Einrichtung und Prüfung“)
- **Anlass:** Kritiker F-02 (docs/reviews/REVIEW-2026-12-20-task-148-176.md): SWR-UI-004/ANZ-11 verlangen „im Takt der Lautstärke“, `Kern.qml` pulsiert mit fester Periode (2 × 450 ms, ≤ 3 Wechsel/s, Test TASK-172).
- **Entscheidung:** Für die Abnahme von Stufe 1 gilt die feste Periode. Die Anforderungstexte (ANZ-11, SWR-UI-004, SYS-REQ-UI-001) sind entsprechend angepasst. Die Kopplung an den Pegel der Sprachausgabe bleibt als Zusatzfunktion TASK-178 unter EPIC-181 (nach der letzten Ausbaustufe).
- **Folge:** STORY-008 kann ohne Pegelkopplung abgenommen werden. Der PO kann die Entscheidung bei der Abnahme umkehren; dann wird TASK-178 vorgezogen.
