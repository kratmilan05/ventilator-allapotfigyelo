"""Állapotértelmező: feliratkozik a ventilátor jellemzőire, dönt, publikálja az állapotot,
naplóz, és vezérlő módban riasztáskor beavatkozó parancsot küld.

Futtatás a projektmappából:
    py monitor\\subscriber.py fix                -> kiindulási módszer: fix küszöb
    py monitor\\subscriber.py median             -> tanult (adaptív) küszöbök + mozgó medián
    py monitor\\subscriber.py median vezerlo     -> ugyanez, de riasztáskor lassítást parancsol

A módszerek összevetésénél NE használd a "vezerlo" módot, mert a beavatkozás
megváltoztatja a gép viselkedését. A vezérlő mód a bemutatóhoz való.
Környezeti változók: MQTT_CONFIG, KIMENET_MAPPA (lásd publisher.py).
"""
import csv
import json
import os
import sys
import time

import paho.mqtt.client as mqtt

from detektor import MODSZEREK, Detektor, elveszett_uzenetek

MODSZER = sys.argv[1] if len(sys.argv) > 1 else "fix"
VEZERLO = len(sys.argv) > 2 and sys.argv[2] == "vezerlo"
if MODSZER not in MODSZEREK:
    sys.exit(f"Ismeretlen módszer. Lehetséges: {', '.join(MODSZEREK)}")

CFG = json.load(open(os.environ.get("MQTT_CONFIG", "config/mqtt.json"), encoding="utf-8"))
TOPIC_BE = f"{CFG['gep_azonosito']}/jellemzok"
TOPIC_ALLAPOT = f"{CFG['gep_azonosito']}/allapot"
TOPIC_PARANCS = f"{CFG['gep_azonosito']}/parancs"
KIMENET = os.environ.get("KIMENET_MAPPA", "experiment")

LASSITASI_ARANY = 0.6   # riasztáskor a névleges fordulatszám 60%-ára lassít

detektor = Detektor(MODSZER)
elozo_seq = None
elozo_allapot = None
beavatkozott = False    # reteszelés: egy riasztásra egyszer lassít, a JAVITAS oldja fel

os.makedirs(KIMENET, exist_ok=True)
utotag = "_vezerlo" if VEZERLO else ""
naplo_fajl = open(f"{KIMENET}/naplo_{MODSZER}{utotag}.csv", "w", newline="", encoding="utf-8")
naplo = csv.writer(naplo_fajl)
naplo.writerow(["seq", "ts", "rms", "csucs_ampl", "vizsgalt_ertek", "allapot", "kesleltetes_ms"])


def allapot_kozzetetele(client, seq, allapot):
    client.publish(TOPIC_ALLAPOT, json.dumps({
        "seq": seq, "allapot": allapot, "modszer": MODSZER,
        "kuszob_figy": round(detektor.kuszob_figy, 3),
        "kuszob_riaszt": round(detektor.kuszob_riaszt, 3),
    }), qos=1, retain=True)


def parancs_erkezett(uzenet):
    """A karbantartó (emberi komponens) JAVITAS paranccsal oldja fel a reteszelést."""
    global beavatkozott
    if uzenet.get("parancs") == "JAVITAS":
        beavatkozott = False
        detektor.ablak_torles()
        print(">>> JAVÍTÁS nyugtázva: a reteszelés feloldva, a felügyelet újraindul.")


def jellemzo_erkezett(client, uzenet):
    global elozo_seq, elozo_allapot, beavatkozott
    kesleltetes_ms = (time.time() - uzenet["ts"]) * 1000

    hiany = elveszett_uzenetek(elozo_seq, uzenet["seq"])
    if hiany > 0:
        print(f"Üzenetvesztés! {hiany} üzenet hiányzik (seq {elozo_seq} után {uzenet['seq']}).")
    elif hiany < 0:
        print(f"A forrás újraindult (seq {elozo_seq} -> {uzenet['seq']}).")
    elozo_seq = uzenet["seq"]

    tanult_elotte = detektor.tanul
    ertek, allapot = detektor.lep(uzenet["csucs_ampl"])
    if tanult_elotte and not detektor.tanul:
        print(f"*** Tanulás kész: alapvonal={detektor.alapvonal:.3f}, "
              f"robusztus szórás={detektor.sigma:.3f} m/s2")
        print(f"*** Küszöbök: figyelmeztetés={detektor.kuszob_figy:.3f}, "
              f"riasztás={detektor.kuszob_riaszt:.3f} m/s2")

    # Beavatkozás: az első riasztásnál lassítás, utána reteszelve marad a javításig
    if VEZERLO and allapot == "RIASZTAS" and not beavatkozott:
        parancs = {"parancs": "LASSITAS", "fordulat_arany": LASSITASI_ARANY,
                   "seq": uzenet["seq"], "ts": time.time()}
        client.publish(TOPIC_PARANCS, json.dumps(parancs), qos=1)
        beavatkozott = True
        print(f">>> BEAVATKOZÁS: lassítás {LASSITASI_ARANY:.0%}-ra (seq={uzenet['seq']})")
    elif beavatkozott and allapot != "RIASZTAS":
        allapot = "LASSITVA"   # a gép lassított üzemben fut, javításra vár

    if allapot != elozo_allapot:
        print(f">>> ÁLLAPOTVÁLTÁS: {elozo_allapot} -> {allapot} (seq={uzenet['seq']})")
        allapot_kozzetetele(client, uzenet["seq"], allapot)
        elozo_allapot = allapot

    naplo.writerow([uzenet["seq"], uzenet["ts"], uzenet["rms"], uzenet["csucs_ampl"],
                    round(ertek, 4), allapot, round(kesleltetes_ms, 2)])
    naplo_fajl.flush()
    print(f"seq={uzenet['seq']}  csúcs={uzenet['csucs_ampl']:.2f}  vizsgált={ertek:.2f} m/s2  "
          f"{allapot}  késl.={kesleltetes_ms:.1f} ms")


def on_message(client, userdata, msg):
    uzenet = json.loads(msg.payload)
    if msg.topic == TOPIC_PARANCS:
        parancs_erkezett(uzenet)
    else:
        jellemzo_erkezett(client, uzenet)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_message = on_message
client.connect(CFG["broker"], CFG["port"])
client.subscribe(TOPIC_BE)
client.subscribe(TOPIC_PARANCS, qos=1)
print(f"Postás: {CFG['broker']}:{CFG['port']}. Módszer: {MODSZER}"
      f"{' (VEZÉRLŐ)' if VEZERLO else ''}. Várakozás az üzenetekre...")
try:
    client.loop_forever()
except KeyboardInterrupt:
    print("Leállítva.")
    naplo_fajl.close()
