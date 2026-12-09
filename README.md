# Marathon-Plan → intervals.icu → COROS

Python-Skript, das einen kompletten Marathon-Trainingsplan (Ziel: unter 4 Stunden, Hamburg April 2027)
als strukturierte Workouts in **intervals.icu** anlegt. intervals.icu schickt sie automatisch auf die
**COROS**-Uhr – jede Einheit erscheint dort mit Pulszonen, Intervallen und Hinweisen.

## Was es macht
- Plan als Python-Liste (`PLAN`): Datum, Name, Workout-Text, Hinweis.
- Bausteine für typische Einheiten: lockerer Lauf, Intervalle, Tempodauerlauf, Steigerungen,
  langer Lauf mit Marathon-Renntempo-Anteil.
- Pulszonen als Prozent der Laktatschwellen-Herzfrequenz (LTHR), passend zu den COROS-Zonen.
- Spricht die **intervals.icu-REST-API** an (HTTP Basic Auth), nur mit der Python-Standardbibliothek.
- Modi:
  ```bash
  python3 plan_hochladen.py vorschau   # zeigt nur an, sendet nichts
  python3 plan_hochladen.py test       # lädt ein einzelnes Workout hoch
  python3 plan_hochladen.py alle       # lädt alle Workouts hoch
  python3 plan_hochladen.py pruefen    # liest die angelegten Workouts aus intervals.icu zurück
  python3 plan_hochladen.py auswertung 2026-12-07 2026-12-13   # gelaufene Einheiten: km, Zeit, Pace, Puls, Load
  ```

## Einrichtung
1. In intervals.icu unter *Settings → Developer* einen API-Schlüssel erzeugen.
2. Ihn in eine Datei `intervals_key.txt` im selben Ordner schreiben.
   Die Datei steht in `.gitignore` und wird **nie** hochgeladen.

## Entstehung
Gebaut von Benjamin Heinz zusammen mit Claude Code (Anthropic), Dezember 2026.
Der Plan wird wöchentlich anhand der gelaufenen Einheiten automatisch angepasst.

## Lizenz
[MIT](LICENSE)
