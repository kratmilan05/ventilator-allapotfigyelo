"""A két detektálási módszer összevetése 20 ismételt életcikluson, a riasztási küszöb söprésével.

A döntés a jellemzősorozat determinisztikus függvénye, ezért a mérés hálózat nélkül, ugyanazzal
a folyamatmodellel és detektorral fut, mint az élő rendszer. A hálózat hatását a kesleltetes.py méri.

Futtatás a projektmappából:  py experiment\\meres.py
Kimenet: experiment/eredmenyek/osszevetes.csv, docs/abrak/atvaltas.png
"""
import csv
import os
import random
import sys

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, "simulator")
sys.path.insert(0, "monitor")
from detektor import Detektor  # noqa: E402
from folyamat import Ventilator  # noqa: E402
from kiertekeles import MEGHIBASODAS, ertekel  # noqa: E402

CIKLUSOK = 20                          # független futások (más-más zaj és zavar)
EP_UZEM = 600                          # ép üzem a romlás előtt [s]
TENYEZOK = [2.0, 2.5, 3.0, 3.5]        # riasztási küszöb a névleges érték szorzójaként
NEVEK = {"fix": "Fix küszöb", "median": "Adaptív küszöb + mozgó medián"}


def ciklus(mag):
    np.random.seed(mag)
    v = Ventilator(hiba_kezdete=EP_UZEM, rng=random.Random(mag))
    sor = []
    while not sor or sor[-1]["kiegyensulyozatlansag"] < MEGHIBASODAS:
        sor.append(v.lepes())
    return [m["csucs_ampl"] for m in sor]


csucsok = [ciklus(1000 + i) for i in range(CIKLUSOK)]
eredmenyek = []
for modszer in NEVEK:
    for t in TENYEZOK:
        teves, figyelt, elore = 0, 0, []
        for c in csucsok:
            d = Detektor(modszer, fix_riaszt=t, riaszt_arany=t)
            e = ertekel([d.lep(x)[1] for x in c], len(c) - 1)
            teves += e["teves_riasztas"]
            figyelt += e["figyelt_s"]
            elore.append(e["elorejelzes"])
        eredmenyek.append({"modszer": modszer, "tenyezo": t,
                           "teves_per_ora": round(teves / (figyelt / 3600), 2),
                           "elorejelzes_atlag_s": round(float(np.mean(elore)), 1),
                           "elorejelzes_min_s": int(np.min(elore))})

os.makedirs("experiment/eredmenyek", exist_ok=True)
with open("experiment/eredmenyek/osszevetes.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(eredmenyek[0]))
    w.writeheader()
    w.writerows(eredmenyek)

print(f"{CIKLUSOK} ciklus, módszerenként {figyelt / 3600:.1f} óra figyelt üzem\n")
print(f"{'módszer':8s} {'küszöb':>7s} {'téves/óra':>10s} {'előrejelzés átlag':>18s} {'min':>5s}")
for e in eredmenyek:
    print(f"{e['modszer']:8s} {e['tenyezo']:6.1f}x {e['teves_per_ora']:10.2f} "
          f"{e['elorejelzes_atlag_s']:16.1f} s {e['elorejelzes_min_s']:4d} s")

os.makedirs("docs/abrak", exist_ok=True)
fig, ax = plt.subplots(figsize=(7, 4.2))
for modszer, jel in (("fix", "o-"), ("median", "^-")):
    pont = [e for e in eredmenyek if e["modszer"] == modszer]
    ax.plot([e["teves_per_ora"] for e in pont], [e["elorejelzes_atlag_s"] for e in pont], jel, label=NEVEK[modszer])
    for e in pont:
        ax.annotate(f"{e['tenyezo']}×", (e["teves_per_ora"], e["elorejelzes_atlag_s"]),
                    textcoords="offset points", xytext=(6, 4), fontsize=8)
ax.axhline(60, color="0.4", ls=":", lw=1)
ax.text(30, 61.5, "K3: legalább 60 s előrejelzés", fontsize=8, color="0.3")
ax.set_xlabel("Téves riasztás [1/óra]")
ax.set_ylabel("Átlagos előrejelzési idő [s]")
ax.grid(True, alpha=0.5)
ax.legend()
fig.tight_layout()
fig.savefig("docs/abrak/atvaltas.png", dpi=200)
print("\nÁbra: docs/abrak/atvaltas.png")
