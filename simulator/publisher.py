"""Szimulált ventilátor-csomópont: mérés, peremfeldolgozás, MQTT-publikálás és parancsvégrehajtás.

Futtatás a projektmappából:
    py simulator\\publisher.py

Környezeti változókkal hangolható (PowerShellben pl. $env:GYORSITAS="10"):
    MQTT_CONFIG   a postás beállításai (alapértelmezés: config/mqtt.json)
    GYORSITAS     1 = valós idő, 10 = tízszer gyorsabb futás
    FUTASI_IDO    ennyi szimulált másodperc után leáll (alapértelmezés: Ctrl+C-ig fut)
    KIMENET_MAPPA ide kerülnek a naplók (alapértelmezés: experiment)

Parancsok a <gep_azonosito>/parancs topicon (JSON):
    {"parancs": "LASSITAS", "fordulat_arany": 0.6}  -> a fordulatszám csökkentése
    {"parancs": "JAVITAS"}                          -> karbantartás: kiegyensúlyozás, teljes sebesség
"""
import csv
import json
import os
import random
import time

import numpy as np
import paho.mqtt.client as mqtt

from folyamat import Ventilator

CFG = json.load(open(os.environ.get("MQTT_CONFIG", "config/mqtt.json"), encoding="utf-8"))
TOPIC = f"{CFG['gep_azonosito']}/jellemzok"
TOPIC_PARANCS = f"{CFG['gep_azonosito']}/parancs"

GYORSITAS = float(os.environ.get("GYORSITAS", 1))
FUTASI_IDO = int(os.environ["FUTASI_IDO"]) if "FUTASI_IDO" in os.environ else None
KIMENET = os.environ.get("KIMENET_MAPPA", "experiment")

np.random.seed(42)                              # a mérési zaj reprodukálható
ventilator = Ventilator(rng=random.Random(42))  # a zavarok is minden futásnál ugyanott jönnek
seq = 0
beavatkozas_naplo = None


def on_parancs(client, userdata, msg):
    """Aktuátor: a beérkező parancs végrehajtása a következő mérési ciklustól."""
    parancs = json.loads(msg.payload)
    kesleltetes_ms = (time.time() - parancs["ts"]) * 1000 if "ts" in parancs else None

    if parancs.get("parancs") == "LASSITAS":
        ventilator.lassit(parancs.get("fordulat_arany", 0.6))
    elif parancs.get("parancs") == "JAVITAS":
        ventilator.javit()
    else:
        print(f"!!! Ismeretlen parancs: {parancs}")
        return

    szoveg = f"{kesleltetes_ms:.1f} ms" if kesleltetes_ms is not None else "n.a."
    print(f"!!! PARANCS: {parancs['parancs']}  fordulat={ventilator.fordulat_arany:.2f}  "
          f"riasztó üzenet seq={parancs.get('seq')}  végrehajtás seq={seq + 1}  "
          f"parancskésleltetés={szoveg}")
    if beavatkozas_naplo:
        beavatkozas_naplo.writerow([parancs["parancs"], parancs.get("seq", ""), seq + 1,
                                    ventilator.fordulat_arany,
                                    round(kesleltetes_ms, 2) if kesleltetes_ms is not None else ""])


def main():
    global seq, beavatkozas_naplo
    os.makedirs(KIMENET, exist_ok=True)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_message = on_parancs
    client.connect(CFG["broker"], CFG["port"])
    client.subscribe(TOPIC_PARANCS, qos=1)
    client.loop_start()
    print(f"Postás: {CFG['broker']}:{CFG['port']}, topic: {TOPIC}")

    with open(f"{KIMENET}/igazsag.csv", "w", newline="", encoding="utf-8") as igazsag_fajl, \
         open(f"{KIMENET}/beavatkozas.csv", "w", newline="", encoding="utf-8") as beav_fajl:
        igazsag = csv.writer(igazsag_fajl)
        igazsag.writerow(["seq", "kiegyensulyozatlansag", "zavar", "fordulat_arany"])
        beavatkozas_naplo = csv.writer(beav_fajl)
        beavatkozas_naplo.writerow(["parancs", "riaszto_seq", "vegrehajtas_seq",
                                    "fordulat_arany", "kesleltetes_ms"])
        try:
            while FUTASI_IDO is None or ventilator.sim_ido < FUTASI_IDO:
                seq += 1
                m = ventilator.lepes()   # 1 s mérés 1 kHz-en + RMS és spektrális csúcs

                uzenet = {
                    "seq": seq,
                    "ts": time.time(),
                    "rms": round(m["rms"], 4),
                    "csucs_frekv": m["csucs_frekv"],
                    "csucs_ampl": round(m["csucs_ampl"], 4),
                    "unit": "m/s2",
                }
                client.publish(TOPIC, json.dumps(uzenet))

                # Igazságnapló: a felügyelő rendszer nem látja, csak a kiértékeléshez kell
                igazsag.writerow([seq, round(m["kiegyensulyozatlansag"], 3),
                                  round(m["zavar"], 3), m["fordulat_arany"]])
                igazsag_fajl.flush()
                beav_fajl.flush()

                jelzes = f"  ZAVAR +{m['zavar']:.2f}" if m["zavar"] > 0 else ""
                lassitva = f"  [fordulat {m['fordulat_arany']:.0%}]" if m["fordulat_arany"] < 1 else ""
                print(f"t={m['sim_ido']:4d} s  kiegy.={m['kiegyensulyozatlansag']:.2f}  "
                      f"rms={m['rms']:.2f}  csúcs={m['csucs_ampl']:.2f} @ "
                      f"{m['csucs_frekv']:.0f} Hz{jelzes}{lassitva}")

                time.sleep(1 / GYORSITAS)
        except KeyboardInterrupt:
            print("Leállítva.")

    client.loop_stop()
    client.disconnect()


if __name__ == "__main__":
    main()
