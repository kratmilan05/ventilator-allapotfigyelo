"""Karbantartói nyugta (emberi komponens): jelzi, hogy a ventilátort kiegyensúlyozták.

Futtatás a projektmappából:  py monitor\\javitas.py
(A műszerfal "Javítás kész" gombja ugyanezt az üzenetet küldi.)
"""
import json
import os
import time

import paho.mqtt.client as mqtt

CFG = json.load(open(os.environ.get("MQTT_CONFIG", "config/mqtt.json"), encoding="utf-8"))

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect(CFG["broker"], CFG["port"])
client.loop_start()
client.publish(f"{CFG['gep_azonosito']}/parancs",
               json.dumps({"parancs": "JAVITAS", "ts": time.time()}), qos=1).wait_for_publish(10)
client.loop_stop()
client.disconnect()
print("JAVITAS parancs elküldve.")
