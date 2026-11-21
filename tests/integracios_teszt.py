"""Integrációs teszt: a teljes rendszer egy valódi MQTT-postáson keresztül, 20-szoros sebességgel.

Futtatás a projektmappából (a postásnak futnia kell):
    py tests\\integracios_teszt.py           -> helyi postás
    py tests\\integracios_teszt.py felho     -> felhős postás (test.mosquitto.org)
"""
import csv
import json
import os
import subprocess
import sys
import time

import numpy as np
import paho.mqtt.client as mqtt

FELHO = len(sys.argv) > 1 and sys.argv[1] == "felho"
CONFIG = "config/mqtt_felho.json" if FELHO else "config/mqtt.json"
KIMENET = "experiment/integracios_teszt" + ("_felho" if FELHO else "")
CFG = json.load(open(CONFIG, encoding="utf-8"))
env = dict(os.environ, MQTT_CONFIG=CONFIG, KIMENET_MAPPA=KIMENET,
           GYORSITAS="20", FUTASI_IDO="260", PYTHONIOENCODING="utf-8")
os.makedirs(KIMENET, exist_ok=True)
for regi in os.listdir(KIMENET):   # az előző futás naplói ne zavarjanak be
    os.remove(os.path.join(KIMENET, regi))


def olvas(nev):
    with open(f"{KIMENET}/{nev}", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def javitas_kuldese():
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.connect(CFG["broker"], CFG["port"])
    c.loop_start()
    c.publish(f"{CFG['gep_azonosito']}/parancs", json.dumps({"parancs": "JAVITAS"}), qos=1).wait_for_publish(10)
    c.loop_stop()
    c.disconnect()


print(f"Postás: {CFG['broker']}")
felir = subprocess.Popen([sys.executable, "monitor/subscriber.py", "median", "vezerlo"],
                         env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
time.sleep(2)
pub = subprocess.Popen([sys.executable, "simulator/publisher.py"], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)

# a lassítás után a karbantartó nevében nyugtázzuk a javítást
while pub.poll() is None:
    time.sleep(0.2)
    try:
        if any(s["parancs"] == "LASSITAS" for s in olvas("beavatkozas.csv")):
            time.sleep(0.5)
            javitas_kuldese()
            break
    except FileNotFoundError:
        pass
pub.wait()
time.sleep(2)
felir.terminate()

igazsag, naplo, beav = olvas("igazsag.csv"), olvas("naplo_median_vezerlo.csv"), olvas("beavatkozas.csv")
ts = {int(s["seq"]): float(s["ts"]) for s in naplo}
allapot = {int(s["seq"]): s["allapot"] for s in naplo}
k = np.array([float(s["kesleltetes_ms"]) for s in naplo])
lass = [s for s in beav if s["parancs"] == "LASSITAS"]
jav = [s for s in beav if s["parancs"] == "JAVITAS"]

esetek = []
esetek.append(("TC-I1 adatút: minden üzenet megérkezett", len(naplo) == len(igazsag),
               f"{len(naplo)}/{len(igazsag)}"))
p99 = np.percentile(k, 99)
esetek.append(("TC-I2 K1: késleltetés 99. percentilise <= 500 ms", p99 <= 500,
               f"medián {np.median(k):.2f} ms, 99% {p99:.2f} ms"))
if lass:
    r, v = int(lass[0]["riaszto_seq"]), int(lass[0]["vegrehajtas_seq"])
    esetek.append(("TC-I3 K2: riasztás -> lassítás <= 1 s, egyetlen parancs",
                   ts[v] - ts[r] <= 1.0 and len(lass) == 1, f"{(ts[v] - ts[r]) * 1000:.0f} ms"))
else:
    esetek.append(("TC-I3 K2: riasztás -> lassítás", False, "nem jött LASSITAS"))
if jav:
    j = int(jav[0]["vegrehajtas_seq"])
    utana = {allapot.get(s) for s in range(j + 8, j + 20)}
    esetek.append(("TC-I4 javítás után NORMAL állapot", utana == {"NORMAL"}, f"javítás seq={j}"))
else:
    esetek.append(("TC-I4 javítás", False, "nem érkezett meg"))

for nev, ok, reszlet in esetek:
    print(f"[{'MEGFELELT' if ok else 'HIBA':9s}] {nev}: {reszlet}")
print(f"Összesen: {sum(ok for _, ok, _ in esetek)}/{len(esetek)} megfelelt")
sys.exit(0 if all(ok for _, ok, _ in esetek) else 1)
