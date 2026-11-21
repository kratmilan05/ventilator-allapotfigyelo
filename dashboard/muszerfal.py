"""Műszerfal: a karbantartó felülete.

Élőben mutatja a 25 Hz-es rezgéscsúcsot a küszöbökkel, a felügyelet állapotát,
és egy gombbal nyugtázható a javítás (JAVITAS parancs).

Futtatás a projektmappából:  py dashboard\\muszerfal.py
"""
import json
import os
import time
from collections import deque

import matplotlib.pyplot as plt
import paho.mqtt.client as mqtt
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button

CFG = json.load(open(os.environ.get("MQTT_CONFIG", "config/mqtt.json"), encoding="utf-8"))
TOPIC_JELLEMZOK = f"{CFG['gep_azonosito']}/jellemzok"
TOPIC_ALLAPOT = f"{CFG['gep_azonosito']}/allapot"
TOPIC_PARANCS = f"{CFG['gep_azonosito']}/parancs"

ABLAK = 180   # ennyi másodpercet mutat visszamenőleg

SZINEK = {"NORMAL": "tab:green", "FIGYELMEZTETES": "tab:orange", "RIASZTAS": "tab:red",
          "LASSITVA": "tab:purple", "TANULAS": "tab:gray"}
FELIRATOK = {"NORMAL": "Normál üzem", "FIGYELMEZTETES": "Figyelmeztetés",
             "RIASZTAS": "RIASZTÁS", "LASSITVA": "Lassított üzem, javításra vár",
             "TANULAS": "Alapvonal tanulása"}

seqek = deque(maxlen=ABLAK)
csucsok = deque(maxlen=ABLAK)
frekvenciak = deque(maxlen=ABLAK)
allapot = {"allapot": "?", "kuszob_figy": None, "kuszob_riaszt": None, "modszer": "?"}
utolso_kesleltetes = [0.0]


def on_message(client, userdata, msg):
    uzenet = json.loads(msg.payload)
    if msg.topic == TOPIC_JELLEMZOK:
        seqek.append(uzenet["seq"])
        csucsok.append(uzenet["csucs_ampl"])
        frekvenciak.append(uzenet["csucs_frekv"])
        utolso_kesleltetes[0] = (time.time() - uzenet["ts"]) * 1000
    elif msg.topic == TOPIC_ALLAPOT:
        allapot.update(uzenet)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_message = on_message
client.connect(CFG["broker"], CFG["port"])
client.subscribe([(TOPIC_JELLEMZOK, 0), (TOPIC_ALLAPOT, 1)])
client.loop_start()

fig, ax = plt.subplots(figsize=(10, 5.5))
fig.subplots_adjust(bottom=0.2, top=0.82)
vonal, = ax.plot([], [], color="tab:blue", label="domináns spektrális csúcs")
figy_vonal = ax.axhline(0, color="tab:orange", linestyle="--", label="figyelmeztetési küszöb")
riaszt_vonal = ax.axhline(0, color="tab:red", linestyle="--", label="riasztási küszöb")
ax.set_xlabel("Sorszám (≈ s)")
ax.set_ylabel("Rezgésamplitúdó [m/s²]")
ax.grid(True)
ax.legend(loc="upper left")
cim = fig.text(0.5, 0.92, "Várakozás adatra...", ha="center", fontsize=16, weight="bold")
info = fig.text(0.5, 0.86, "", ha="center", fontsize=10)


def javitas(_esemeny):
    client.publish(TOPIC_PARANCS, json.dumps({"parancs": "JAVITAS", "ts": time.time()}), qos=1)


gomb_hely = fig.add_axes([0.4, 0.04, 0.2, 0.07])
gomb = Button(gomb_hely, "Javítás kész")
gomb.on_clicked(javitas)


def frissites(_kepkocka):
    if not seqek:
        return
    x, y = list(seqek), list(csucsok)
    vonal.set_data(x, y)
    ax.set_xlim(x[0], max(x[0] + 10, x[-1]))
    felso = max(max(y), allapot["kuszob_riaszt"] or 0) * 1.15
    ax.set_ylim(0, max(felso, 1.0))
    for v, kulcs in ((figy_vonal, "kuszob_figy"), (riaszt_vonal, "kuszob_riaszt")):
        if allapot[kulcs] is not None:
            v.set_ydata([allapot[kulcs], allapot[kulcs]])
    a = allapot["allapot"]
    cim.set_text(FELIRATOK.get(a, a))
    cim.set_color(SZINEK.get(a, "black"))
    info.set_text(f"utolsó csúcs: {y[-1]:.2f} m/s² @ {frekvenciak[-1]:.0f} Hz   |   "
                  f"módszer: {allapot['modszer']}   |   "
                  f"késleltetés: {utolso_kesleltetes[0]:.1f} ms   |   postás: {CFG['broker']}")


animacio = FuncAnimation(fig, frissites, interval=500, cache_frame_data=False)
fig.canvas.manager.set_window_title("Ventilátor állapotfigyelő")
plt.show()
client.loop_stop()
