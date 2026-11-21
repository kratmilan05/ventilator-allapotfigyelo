"""A publikálás és a feldolgozás közötti késleltetés eloszlása élő futások naplóiból.

Futtatás a projektmappából:
    py experiment\\kesleltetes.py <napló1.csv> [<napló2.csv> ...]
Pl. helyi és felhőalapú postás összevetése:
    py experiment\\kesleltetes.py experiment\\meres_windows_lokalis\\naplo_fix.csv experiment\\meres_felho\\naplo_median.csv
Kimenet: docs/abrak/kesleltetes.png
"""
import csv
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

fajlok = sys.argv[1:] or ["experiment/meres_windows_lokalis/naplo_fix.csv",
                          "experiment/integracios_teszt/naplo_median_vezerlo.csv",
                          "experiment/integracios_teszt_felho/naplo_median_vezerlo.csv"]
NEVEK = {"meres_windows_lokalis": "helyi Mosquitto, 1. futás",
         "integracios_teszt": "helyi Mosquitto, 2. futás",
         "integracios_teszt_felho": "felhő: test.mosquitto.org",
         "meres_felho": "felhő: test.mosquitto.org"}
os.makedirs("docs/abrak", exist_ok=True)

fig, ax = plt.subplots(figsize=(7.5, 5.0))
for fajl in fajlok:
    with open(fajl, encoding="utf-8") as f:
        k = np.array([float(s["kesleltetes_ms"]) for s in csv.DictReader(f)])
    mappa = os.path.basename(os.path.dirname(fajl))
    nev = NEVEK.get(mappa, mappa or fajl)
    p50, p95, p99 = np.percentile(k, [50, 95, 99])
    print(f"{nev}: n={len(k)}, átlag {k.mean():.2f} ms, szórás {k.std():.2f} ms, medián {p50:.2f} ms, "
          f"95% {p95:.2f} ms, 99% {p99:.2f} ms, min {k.min():.2f} ms, max {k.max():.2f} ms")
    x = np.sort(k)
    ax.step(x, np.arange(1, len(x) + 1) / len(x), where="post",
            label=f"{nev}: medián {p50:.1f} ms, 95%: {p95:.1f} ms (n={len(k)})")
    ax.axvline(p95, ls=":", color=ax.lines[-1].get_color())
ax.axvline(500, color="black", lw=1.2)
ax.text(470, 0.5, "K1 követelmény: 500 ms", rotation=90, ha="right", va="center", fontsize=8)

ax.set_xscale("log")
ax.set_xlabel("Késleltetés: publikálás → feldolgozás [ms] (logaritmikus skála)")
ax.set_ylabel("Kumulatív arány")
ax.set_title("A végpontok közötti késleltetés empirikus eloszlásfüggvénye")
ax.grid(True, which="both", alpha=0.4)
ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1, frameon=False)
fig.tight_layout()
fig.savefig("docs/abrak/kesleltetes.png", dpi=200)
print("Ábra: docs/abrak/kesleltetes.png")
