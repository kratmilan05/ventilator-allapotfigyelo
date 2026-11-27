# Feltételezések

Szimulált ventilátor, ezért ezeket feltételeztem:

- forgási frekvencia: 25 Hz (1500 fordulat/perc)
- ép gépen a 25 Hz-es rezgés 1,0 m/s², mellette van 50 Hz-en 0,3 és 75 Hz-en 0,1 m/s²
- a 60. másodperctől romlik, másodpercenként 0,02 m/s²-tel
- 4,0 m/s²-nél tönkrement
- zavar: másodpercenként 3% eséllyel, 3 másodpercig tart, +0,5 és 2,0 m/s² között
- érzékelő: 1000 Hz mintavétel, zaj szórása 0,3 m/s², méréshatár ±2 g (19,6 m/s²)
- 1 másodperces ablakokból számolja az RMS-t és az FFT csúcsot
- lassításnál 60% sebesség, a rezgés ilyenkor 0,36-szoros (a fordulatszám négyzetével arányos) és 15 Hz-re kerül
- fix határ: 1,5 (figyelmeztetés) és 2,5 m/s² (riasztás)
- medián módszer: 30 s tanulás, 7 s ablak, figyelmeztetés alapvonal + 6 szórás, riasztás az alapvonal 2,5-szerese
- a küldő és a fogadó ugyanazon a gépen fut, ezért az időbélyegekből számolható a késleltetés
- a test.mosquitto.org nyilvános, nincs titkosítás, csak tesztelésre jó
