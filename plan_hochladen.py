#!/usr/bin/env python3
"""Marathon 2027 (Sub-4) -> intervals.icu -> COROS.

Legt alle Workouts aus der Tagesliste per intervals.icu-API an.
intervals.icu schickt sie dann automatisch (jeweils ~7 Tage im Voraus) an COROS.

Aufruf:
  python3 plan_hochladen.py vorschau   # zeigt nur an, sendet nichts
  python3 plan_hochladen.py test       # lädt NUR das Workout vom 09.12. hoch
  python3 plan_hochladen.py alle       # lädt alle Workouts ab 09.12. hoch
  python3 plan_hochladen.py pruefen    # liest die Workouts aus intervals.icu zurück

Der API-Schlüssel steht in intervals_key.txt (gleicher Ordner) und wird nie angezeigt.
Nur Python-Standardbibliothek, keine Installation nötig.
"""
import base64
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ORDNER = Path(__file__).parent
KEY_DATEI = ORDNER / "intervals_key.txt"
API = "https://intervals.icu/api/v1/athlete/0"

# Pulszonen als % der Laktatschwellen-HF (168 bpm) -> gleiche Bereiche wie in COROS
AA = "80-90% LTHR"    # Aerobe Ausdauer 135-151: locker, Ein-/Auslaufen, Trabpausen
MRT = "91-95% LTHR"   # Aerobe Kraft 152-160: Marathon-Renntempo
S = "96-100% LTHR"    # Schwellenwert 161-168
I = "101-105% LTHR"   # Anaerobe Ausdauer 169-176
# Achtung intervals.icu-Syntax: "10m" = 10 MINUTEN. Strecken deshalb immer in km.


def locker(km):
    return f"- {km}km {AA}"


def qualitaet(wdh, belastung, pause, aufw=2, abk=1.5):
    return (f"Warmup\n- {aufw}km {AA}\n\n"
            f"Main Set {wdh}x\n- {belastung}\n- {pause}\n\n"
            f"Cooldown\n- {abk}km {AA}")


def am_stueck(hauptteil, aufw=2, abk=1.5):
    return f"Warmup\n- {aufw}km {AA}\n\n- {hauptteil}\n\nCooldown\n- {abk}km {AA}"


def steigerungen(km, anzahl):
    return f"- {km}km {AA}\n\n{anzahl}x\n- 0.1km\n- 1m {AA}"


def ll_mit_mrt(gesamt, mrt):
    return f"- {gesamt - mrt}km {AA}\n- {mrt}km {MRT}"


PULS = "Puls max. 151 – bei Anstieg langsamer oder kurze Gehpause."

# (Datum, Name, Workout-Text, Hinweis)
PLAN = [
    # Woche 1 – 07.12. steht schon in COROS
    # 2026-12-08: Di 6,9 km gelaufen statt Mo -> Mi-Lauf auf Do verschoben (gleiche ID = verschieben statt neu)
    ("2026-12-10", "L 5 km locker", locker(5), "Wirklich locker! Di lag der Puls bei Ø 161. " + PULS, "2026-12-09"),
    ("2026-12-13", "LL 10 km", locker(10), PULS),
    # Woche 2
    ("2026-12-15", "L 6 km + Steigerungen", steigerungen(5, 6), "6x100 m zügig, dazwischen 1 min gehen/traben."),
    ("2026-12-17", "L 6 km locker", locker(6), PULS),
    ("2026-12-20", "LL 12 km", locker(12), PULS),
    # Woche 3 – 10-km-Test
    ("2026-12-22", "10-km-Test", am_stueck("10km", abk=1), "10 km gleichmäßig so schnell wie möglich. Lieber zu langsam anfangen."),
    ("2026-12-24", "L 4 km locker", locker(4), PULS),
    ("2026-12-27", "LL 10 km", locker(10), "Ruhig – Erholung nach dem Test."),
    # Woche 4
    ("2026-12-29", "I 4x1 km", qualitaet(4, f"1km {I}", f"0.4km {AA}"), "Intervall-Pace ca. 4:25–4:40."),
    ("2026-12-31", "L 5 km locker", locker(5), PULS),
    ("2027-01-02", "L 4 km locker", locker(4), PULS),
    ("2027-01-03", "LL 14 km", locker(14), PULS),
    # Woche 5
    ("2027-01-05", "S 3x10 min", qualitaet(3, f"10m {S}", f"3m {AA}"), "Schwellen-Pace ca. 4:50–5:10."),
    ("2027-01-07", "L 5 km locker", locker(5), PULS),
    ("2027-01-09", "L 4 km locker", locker(4), PULS),
    ("2027-01-10", "LL 18 km", locker(18), PULS),
    # Woche 6
    ("2027-01-12", "I 5x1 km", qualitaet(5, f"1km {I}", f"0.4km {AA}"), "Intervall-Pace ca. 4:25–4:40."),
    ("2027-01-14", "L 5 km locker", locker(5), PULS),
    ("2027-01-16", "L 5 km locker", locker(5), PULS),
    ("2027-01-17", "LL 20 km", locker(20), PULS),
    # Woche 7 – Entlastung
    ("2027-01-19", "L 7 km locker", locker(7), "Entlastungswoche. " + PULS),
    ("2027-01-21", "L 5 km locker", locker(5), PULS),
    ("2027-01-23", "L 5 km locker", locker(5), PULS),
    ("2027-01-24", "LL 15 km", locker(15), PULS),
    # Woche 8
    ("2027-01-26", "S 2x15 min", qualitaet(2, f"15m {S}", f"3m {AA}"), "Schwellen-Pace ca. 4:50–5:10."),
    ("2027-01-28", "L 5 km locker", locker(5), PULS),
    ("2027-01-30", "L 5 km locker", locker(5), PULS),
    ("2027-01-31", "LL 22 km", locker(22), "Erstes Gel testen (alle 30–40 min). " + PULS),
    # Woche 9
    ("2027-02-02", "I 6x1 km", qualitaet(6, f"1km {I}", f"0.4km {AA}"), "Intervall-Pace ca. 4:25–4:40."),
    ("2027-02-04", "L 7 km locker", locker(7), PULS),
    ("2027-02-06", "L 6 km locker", locker(6), PULS),
    ("2027-02-07", "LL 20 km (5 MRT)", ll_mit_mrt(20, 5), "Letzte 5 km im Marathon-Renntempo 5:30–5:35."),
    # Woche 10
    ("2027-02-09", "S 3x12 min", qualitaet(3, f"12m {S}", f"3m {AA}"), "Schwellen-Pace ca. 4:50–5:10."),
    ("2027-02-11", "L 6 km locker", locker(6), PULS),
    ("2027-02-13", "L 5 km locker", locker(5), PULS),
    ("2027-02-14", "LL 24 km", locker(24), PULS),
    # Woche 11 – Entlastung
    ("2027-02-16", "L 8 km locker", locker(8), "Entlastungswoche. " + PULS),
    ("2027-02-18", "L 6 km locker", locker(6), PULS),
    ("2027-02-20", "L 6 km locker", locker(6), PULS),
    ("2027-02-21", "LL 16 km", locker(16), PULS),
    # Woche 12
    ("2027-02-23", "MRT 10 km", am_stueck(f"10km {MRT}"), "Marathon-Renntempo 5:30–5:35."),
    ("2027-02-25", "L 4 km locker", locker(4), PULS),
    ("2027-02-27", "L 4 km locker", locker(4), PULS),
    ("2027-02-28", "LL 26 km", locker(26), "Rennschuh einlaufen. " + PULS),
    # Woche 13
    ("2027-03-02", "S 2x20 min", qualitaet(2, f"20m {S}", f"4m {AA}"), "Schwellen-Pace ca. 4:50–5:10."),
    ("2027-03-04", "L 7 km locker", locker(7), PULS),
    ("2027-03-06", "L 7 km locker", locker(7), PULS),
    ("2027-03-07", "LL 24 km (8 MRT)", ll_mit_mrt(24, 8), "Letzte 8 km im Marathon-Renntempo 5:30–5:35."),
    # Woche 14 – Halbmarathon-Test
    ("2027-03-09", "I 3x1 km", qualitaet(3, f"1km {I}", f"0.4km {AA}"), "Kurz und knackig vor dem HM-Test."),
    ("2027-03-11", "L 6 km locker", locker(6), PULS),
    ("2027-03-13", "L 4 km locker", locker(4), "Vortag – sehr ruhig."),
    ("2027-03-14", "HM-Test", am_stueck("21.1km", abk=1), "Ziel ≤ 1:52 h (≈ 5:18/km). ≤ 1:52 → Sub-4 passt."),
    # Woche 15
    ("2027-03-16", "L 6 km locker", locker(6), "Erholung nach dem HM. " + PULS),
    ("2027-03-18", "L 6 km locker", locker(6), PULS),
    ("2027-03-20", "L 6 km locker", locker(6), PULS),
    ("2027-03-21", "LL 28 km", locker(28), PULS),
    # Woche 16
    ("2027-03-23", "MRT 12 km", am_stueck(f"12km {MRT}"), "Marathon-Renntempo 5:30–5:35."),
    ("2027-03-25", "L 6 km locker", locker(6), PULS),
    ("2027-03-28", "LL 30 km", locker(30), "Gels wie im Rennen. " + PULS),
    # Woche 17 – höchster Umfang
    ("2027-03-30", "S 3x15 min", qualitaet(3, f"15m {S}", f"3m {AA}"), "Schwellen-Pace ca. 4:50–5:10."),
    ("2027-04-01", "L 5 km locker", locker(5), PULS),
    ("2027-04-03", "L 5 km locker", locker(5), PULS),
    ("2027-04-04", "LL 32 km (10 MRT)", ll_mit_mrt(32, 10), "Letzte 10 km im Renntempo. Renn-Verpflegung komplett üben. Max. 3 h."),
    # Woche 18
    ("2027-04-06", "MRT 14 km", am_stueck(f"14km {MRT}", aufw=1.5, abk=1), "Marathon-Renntempo 5:30–5:35."),
    ("2027-04-08", "L 4 km locker", locker(4), PULS),
    ("2027-04-11", "LL 28 km", locker(28), PULS),
    # Woche 19 – Tapering
    ("2027-04-13", "MRT 8 km", am_stueck(f"8km {MRT}", abk=1), "Tapering."),
    ("2027-04-15", "L 6 km locker", locker(6), PULS),
    ("2027-04-18", "LL 18 km", locker(18), PULS),
    # Woche 20 – Rennwoche
    ("2027-04-20", "MRT 5 km", am_stueck(f"5km {MRT}", abk=1), "Rennwoche – locker bleiben."),
    ("2027-04-22", "L 6 km locker", locker(6), PULS),
    ("2027-04-24", "L 3 km + Steigerungen", steigerungen(3, 4), "Vortag: 4x100 m zügig."),
    ("2027-04-25", "MARATHON", "- 5km 88-93% LTHR\n- 30km 91-95% LTHR\n- 7.2km",
     "Haspa Marathon! km 1–5: 5:40 · km 5–35: 5:30–5:35 · ab km 35: was geht."),
]


def events():
    return [{
        "category": "WORKOUT",
        "type": "Run",
        "start_date_local": f"{datum}T00:00:00",
        "name": name,
        "description": f"{hinweis}\n\n{text}",
        "external_id": f"marathon2027-{rest[0] if rest else datum}",
    } for datum, name, text, hinweis, *rest in PLAN]


def anfrage(methode, pfad, daten=None):
    key = KEY_DATEI.read_text().strip()
    auth = base64.b64encode(f"API_KEY:{key}".encode()).decode()
    req = urllib.request.Request(
        API + pfad, method=methode,
        data=json.dumps(daten).encode() if daten is not None else None,
        # Eigener User-Agent: Den Standard "Python-urllib" blockt Cloudflare (Fehler 1010)
        headers={"Authorization": f"Basic {auth}", "Content-Type": "application/json",
                 "User-Agent": "marathon-plan-uploader/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or "null")
    except urllib.error.HTTPError as e:
        sys.exit(f"Fehler {e.code} von intervals.icu: {e.read().decode()[:300]}")


def pruefen():
    liste = anfrage("GET", "/events?oldest=2026-12-07&newest=2027-04-30&category=WORKOUT")
    eigene = [e for e in liste if str(e.get("external_id", "")).startswith("marathon2027")]
    print(f"{len(eigene)} Marathon-Workouts in intervals.icu:")
    for e in eigene:
        schritte = len((e.get("workout_doc") or {}).get("steps") or [])
        print(f"  {e['start_date_local'][:10]}  {e['name']:<24} Schritte: {schritte}")


def auswertung(von=None, bis=None):
    """Plan vs. Ist für eine Woche (Standard: letzte abgeschlossene Mo–So-Woche)."""
    import datetime as dt
    heute = dt.date.today()
    if von is None:
        montag = heute - dt.timedelta(days=heute.weekday() + 7)
        von, bis = montag.isoformat(), (montag + dt.timedelta(days=6)).isoformat()
    geplant = {d: (n, t) for d, n, t, *_ in PLAN if von <= d <= bis}
    if von <= "2026-12-07" <= bis:
        geplant["2026-12-07"] = ("L 5 km locker", locker(5))
    akt = [a for a in anfrage("GET", f"/activities?oldest={von}&newest={bis}")
           if a.get("type") in ("Run", "VirtualRun", "TrailRun")]
    print(f"Auswertung {von} bis {bis}")
    soll_km = ist_km = 0.0
    for d in sorted(set(geplant) | {a["start_date_local"][:10] for a in akt}):
        if d in geplant:
            name, text = geplant[d]
            km = sum(float(x.split("km")[0].split()[-1]) for x in text.split("\n")
                     if x.startswith("- ") and "km" in x.split()[1]) if "x\n" not in text else None
            soll_km += km or 0
            print(f"  {d} SOLL: {name}")
        for a in [a for a in akt if a["start_date_local"][:10] == d]:
            km = (a.get("distance") or 0) / 1000
            zeit = a.get("moving_time") or 0
            pace = f"{int(zeit / km // 60)}:{int(zeit / km % 60):02d}/km" if km else "-"
            ist_km += km
            print(f"  {d} IST:  {km:.2f} km · {zeit // 60} min · {pace} · Ø HF {a.get('average_heartrate')}"
                  f" · max HF {a.get('max_heartrate')} · Load {a.get('icu_training_load')}")
    print(f"Summe IST: {ist_km:.1f} km (SOLL lt. Plan siehe Tagesliste/Trainingsplan; "
          f"lockere Einheiten ohne Wdh.-Blöcke ≈ {soll_km:.0f} km)")


def main():
    modus = sys.argv[1] if len(sys.argv) > 1 else "vorschau"
    if modus == "auswertung":
        auswertung(*(sys.argv[2:4] if len(sys.argv) >= 4 else []))
        return
    if modus == "vorschau":
        for e in events():
            print(f"=== {e['start_date_local'][:10]}  {e['name']}\n{e['description']}\n")
        print(f"{len(PLAN)} Workouts.")
        return
    if not KEY_DATEI.exists() or not KEY_DATEI.read_text().strip():
        sys.exit(f"Bitte zuerst den API-Schlüssel in {KEY_DATEI.name} eintragen.")
    if modus == "test":
        antwort = anfrage("POST", "/events/bulk?upsert=true", events()[:1])
        print(f"Test-Workout hochgeladen ({len(antwort)}).")
        pruefen()
    elif modus == "alle":
        antwort = anfrage("POST", "/events/bulk?upsert=true", events())
        print(f"{len(antwort)} Workouts hochgeladen/aktualisiert.")
        pruefen()
    elif modus == "pruefen":
        pruefen()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
