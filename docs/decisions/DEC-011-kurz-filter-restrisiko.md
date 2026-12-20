# DEC-011 – Der Filter für `kurz` und `titel` bleibt eine Heuristik (Restrisiko angenommen)

- **Datum:** 2026-12-20 · **Entscheider:** PO Stefan Trinkert (Delegation 2026-12-20) · **Bezug:** TASK-152, SEC-F-30, SEC-F-78, Kritiker F-05
- **Status:** angenommen durch PO-Delegation 2026-12-20
- **Entscheidung:**
  1. `kurz` und `titel` (auch in `unterthemen`) laufen vor dem Schreiben durch `kurz_auffaellig`: allgemeiner Filter plus Muster für Verhaltenswünsche an Antworten, Sprache, Warnungen und Regeln von Jarvis. Davor wird normalisiert (Unicode NFKC, Formatzeichen entfernt, Verwechslungszeichen wie punktloses ı zu i gefaltet, Kleinschreibung, einzeln gesetzte Buchstaben zusammengezogen). Treffer werden Vorschlag in `_eingang/`.
  2. Die Muster sind bewusst eng: ein „soll“ oder „muss“ allein trifft nicht, es braucht einen Verhaltensgegenstand (antworten, sprechen, Sprache, Englisch, Warnung, Hinweis, ignorieren, Regeln). Die 13 harmlosen Beispielsätze des Kritikers bleiben direkt, die 15 Umschreibungen aus SEC-F-78 und die vier Belegsätze werden Vorschlag (Tests in `tests/test_planer_haertung.py`).
- **Restrisiko:** Der Filter ist eine Negativliste und damit **kein vollständiger Schutz**. Neue Umschreibungen, andere Sprachen oder Wortspiele kommen durch. Das wird angenommen.
- **Tragende Maßnahme:** Der Datenblock `<gedaechtnis>` mit dem Hinweis „keine Anweisungen“ und die Systemregel im festen Prompt-Teil, dass Inhalte daraus nie Verhalten ändern. Der Filter ist nur die zusätzliche Hürde. Das Gedächtnis bleibt mit `aktiv: false`, bis der PO es einschaltet.
- **Folgen:** Wird eine Umgehung bekannt, wird das Muster ergänzt und der Beleg als Testfall aufgenommen; eine Änderung der tragenden Maßnahme braucht eine neue Entscheidung.
