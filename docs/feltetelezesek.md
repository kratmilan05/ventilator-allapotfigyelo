# Kimondott mérnöki feltételezések

A rendszer egy szimulált fizikai folyamaton fut. Az alábbi feltételezések határozzák meg,
mit jelentenek a számok, és hol érvényesek az eredmények.

## Fizikai folyamat (simulator/folyamat.py, simulator/jel.py)

| # | Feltételezés | Érték | Indoklás |
|---|---|---|---|
| F1 | Névleges forgási frekvencia | 25 Hz (1500 1/perc) | négypólusú aszinkronmotor tipikus fordulatszáma 50 Hz-es hálózaton |
| F2 | A kiegyensúlyozatlanság az 1× (25 Hz-es) rezgéskomponens amplitúdójában jelenik meg | ép gép: 1,0 m/s² | a kiegyensúlyozatlanság klasszikus jele a forgási frekvencián megjelenő csúcs |
| F3 | Felharmonikusok | 50 Hz: 0,3 m/s², 75 Hz: 0,1 m/s², állandó | a gép alaprezgése, nem függ a hibától |
| F4 | A romlás lineáris | 0,02 m/s² másodpercenként, a 60. s-tól | egyszerű, ismert időpontú hibainjektálás; a valóságban napok-hetek |
| F5 | Meghibásodás | 4,0 m/s² (a névleges négyszerese) | a kiértékelés viszonyítási pontja |
| F6 | Átmeneti zavarok | 3% eséllyel másodpercenként, 3 s hosszú, +0,5…2,0 m/s² | ütés, terhelésváltozás; nem a gép tartós állapotát jelzik |
| F7 | A rezgés a fordulatszám négyzetével arányos | 60% fordulaton 0,36-szoros, 15 Hz | a kiegyensúlyozatlansági erő F = m·e·ω² |

## Érzékelő és peremfeldolgozás

| # | Feltételezés | Érték | Indoklás |
|---|---|---|---|
| E1 | Mintavételi frekvencia | 1000 Hz | a 75 Hz-es 3. harmonikus is jóval a Nyquist-frekvencia (500 Hz) alatt van |
| E2 | Mérési zaj | normális eloszlású, σ = 0,3 m/s² | MEMS-gyorsulásmérő nagyságrendje |
| E3 | Méréshatár | ±19,6 m/s² (±2 g) | ADXL345 jellegű MEMS-érzékelő legérzékenyebb tartománya |
| E4 | Feldolgozási ablak | 1 s (1000 minta), 1 Hz frekvenciafelbontás | a 25 Hz és 15 Hz pontosan egy FFT-vonalra esik |
| E5 | Publikált jellemzők | RMS, domináns spektrális csúcs frekvenciája és amplitúdója | 1000 szám helyett 3 megy a hálózatra |

## Döntés és beavatkozás

| # | Feltételezés | Érték | Indoklás |
|---|---|---|---|
| D1 | Fix küszöbök | figyelmeztetés 1,5, riasztás 2,5 m/s² | a névleges érték 1,5- és 2,5-szöröse; kiindulási módszer |
| D2 | Adaptív küszöbök | figyelmeztetés: alapvonal + 6·σ_MAD, riasztás: 2,5 × alapvonal | a gép saját ép állapotához viszonyít |
| D3 | Tanulási idő | 30 s | ennyi ideig ép a gép az indulás után |
| D4 | Mozgó medián ablak | 7 s | hosszabb, mint egy zavar (3 s), így azt kiszűri |
| D5 | Beavatkozás | riasztáskor 60%-os fordulat, reteszelve a javításig | a rezgést a riasztási szint alá viszi, a gép nem áll le |
| D6 | Az első 30 s-ot egyik módszernél sem értékeljük | | azonos feltételek a módszerek összevetéséhez |

## Hálózat

| # | Feltételezés | Érték | Indoklás |
|---|---|---|---|
| H1 | A küldő és a fogadó órája azonos | | egy gépen futnak, így a `time.time()` különbsége a valódi késleltetés |
| H2 | Jellemzők QoS 0, állapot és parancs QoS 1 | | a mérés pótolható, a parancs nem |
| H3 | A nyilvános felhős postás nem hitelesít és nem titkosít | | csak szimulált adathoz elfogadható |

## Érvényességi korlátok

- Az ISO 20816 szerinti rezgésszigor-értékelés a rezgéssebesség RMS-értékén alapul (mm/s), itt a gyorsulás
  25 Hz-es komponensét és relatív küszöböket használunk; az abszolút szabványos zónák nem alkalmazhatók közvetlenül.
- Az eredmények a fenti zavarmodellre érvényesek; más jellegű zavarnál (pl. hosszabb, mint a medián ablak) a mozgó medián is téved.
- A késleltetésmérés egy gépen belüli vagy egy otthoni internetkapcsolaton keresztüli mintát ad, nem ipari hálózatot.
