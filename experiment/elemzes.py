"""Egy élő futás kiértékelése: a feliratkozó naplóját összeveti a szimulátor igazságnaplójával.

Futtatás a projektmappából:
    py experiment\\elemzes.py                                   (alapértelmezés: experiment/meres_windows_lokalis/naplo_fix.csv)
    py experiment\\elemzes.py experiment\\naplo_median.csv        (másik módszer naplója)
Az igazságnaplót (igazsag.csv) a megadott napló mappájából olvassa.
A fogalmak definíciója: experiment/kiertekeles.py
"""
import csv
import os
import sys

import numpy as np

from kiertekeles import KEZDET, MEGHIBASODAS, ertekel

NAPLO = sys.argv[1] if len(sys.argv) > 1 else "experiment/meres_windows_lokalis/naplo_fix.csv"
IGAZSAG = os.path.join(os.path.dirname(NAPLO), "igazsag.csv")   # ugyanabból a futásból


def beolvas(fajl):
    with open(fajl, encoding="utf-8") as f:
        return {int(sor["seq"]): sor for sor in csv.DictReader(f)}


naplo = beolvas(NAPLO)
igazsag = beolvas(IGAZSAG)
seqek = sorted(s for s in naplo if s in igazsag)

# A sorszám 1-től indul, a szimulált idő 0-tól: index = seq - 1
allapotok = [naplo[s]["allapot"] for s in seqek]
hiba_seq = next((s for s in seqek
                 if float(igazsag[s]["kiegyensulyozatlansag"]) >= MEGHIBASODAS), None)

print("Napló:", NAPLO)
if hiba_seq is None:
    print("A mérés nem tartalmaz meghibásodást, az előrejelzés nem értékelhető.")
else:
    e = ertekel(allapotok, seqek.index(hiba_seq))
    print(f"Meghibásodás: seq={hiba_seq}   (értékelt szakasz: {KEZDET}. s-tól, {e['figyelt_s']} s)")
    print(f"Téves riasztás:   {e['teves_riasztas']} db, kezdetük (s): {e['teves_kezdetek']}")
    print(f"Előrejelzési idő: {e['elorejelzes']} s")

k = np.array([float(naplo[s]["kesleltetes_ms"]) for s in seqek])
osszes = sorted(naplo)
hianyzo = (osszes[-1] - osszes[0] + 1) - len(osszes)
print(f"Késleltetés: medián {np.median(k):.2f} ms, 95. percentilis {np.percentile(k, 95):.2f} ms, "
      f"99. percentilis {np.percentile(k, 99):.2f} ms, max {k.max():.2f} ms ({len(k)} üzenet)")
print(f"Üzenetvesztés: {hianyzo} hiányzó sorszám")
