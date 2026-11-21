# Ventilátor-állapotfigyelő (Ipar 4.0 technológiák házi feladat)

Kiegyensúlyozatlanság korai felismerése rezgésjel alapján, MQTT-alapú publish/subscribe adatúttal,
beavatkozással és karbantartói visszacsatolással.

**Szerző:** Kratochvill Milán (CYAN66) · Széchenyi István Egyetem, GKNB_INTM087, 2026/27/1
**Videó a működésről:** _(link a feltöltés után)_

```
szimulált ventilátor ─► gyorsulásmérő (1 kHz) ─► peremfeldolgozás (RMS, FFT-csúcs, 1 Hz)
   ▲                                                   │ MQTT: …/jellemzok
   │ fordulatszám                                      ▼
aktuátor ◄── MQTT: …/parancs ◄── állapotértelmező ◄── közvetítő (Mosquitto / test.mosquitto.org)
                                     │ …/allapot           │
                                     ▼                     ▼
                                 CSV-naplók          műszerfal ◄─► karbantartó (Javítás gomb)
```

## Telepítés

1. Python 3.10+ és [Eclipse Mosquitto](https://mosquitto.org/download/) (Windowson szolgáltatásként fut, 1883-as port).
2. A projektmappában: `py -m pip install -r requirements.txt`

## Indítás (a projektmappából, külön ablakokban)

| Mit | Parancs |
|---|---|
| Állapotértelmező (`fix` vagy `median`) | `py monitor\subscriber.py median` |
| ugyanez beavatkozással | `py monitor\subscriber.py median vezerlo` |
| Műszerfal | `py dashboard\muszerfal.py` |
| Szimulált ventilátor | `py simulator\publisher.py` |
| Javítás nyugtázása (a műszerfal gombja helyett) | `py monitor\javitas.py` |

A riasztás kb. 133 s után jön; ekkor a ventilátor lelassul, a műszerfal **Javítás kész** gombja állítja vissza.

Beállítások PowerShellben: `$env:MQTT_CONFIG="config\mqtt_felho.json"` (felhős postás),
`$env:GYORSITAS="10"` (tízszeres sebesség), `$env:FUTASI_IDO="300"` (leállás 300 s után).

## Tesztek és mérések

| Mit | Parancs |
|---|---|
| Egységtesztek (TC-U1…U5) | `py -m pytest -v` |
| Integrációs teszt (TC-I1…I4), helyi / felhős postás | `py tests\integracios_teszt.py` / `py tests\integracios_teszt.py felho` |
| Módszerek összevetése, 20 ciklus | `py experiment\meres.py` |
| Egy élő futás kiértékelése | `py experiment\elemzes.py <napló.csv>` |
| Késleltetés-eloszlás ábrája | `py experiment\kesleltetes.py` |

**Főbb eredmények** (riasztási küszöb: a névleges 2,5-szerese, 20 ciklus, 4 óra):

| Módszer | Téves riasztás / óra | Átlagos előrejelzés |
|---|---|---|
| Fix küszöb | 34,5 | 74,5 s |
| Adaptív küszöb + mozgó medián | 0,75 | 71,5 s |

| Postás | Késleltetés medián | 99. percentilis | Üzenetvesztés |
|---|---|---|---|
| Helyi Mosquitto | 0,7–1,0 ms | 1,2–2,1 ms | 0 |
| test.mosquitto.org | 80,0 ms | 199 ms | 0 |

## Mappák

`simulator/` jel- és folyamatmodell, MQTT-csomópont · `monitor/` döntés és feliratkozó ·
`dashboard/` műszerfal · `config/` postásbeállítások · `experiment/` mérések, naplók ·
`tests/` tesztek · `docs/` dolgozat, ábrák, diagramok (Mermaid-forrással), feltételezések
