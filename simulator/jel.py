"""Szimulált rezgésérzékelő és peremfeldolgozás.

A ventilátor rezgését 1 kHz-es mintavétellel állítja elő, majd 1 másodpercnyi
mintából három jellemzőt számol (RMS, spektrális csúcs frekvenciája és amplitúdója).
"""
import numpy as np

FS = 1000          # mintavételi frekvencia [Hz]
F_FORGAS = 25      # névleges forgási frekvencia [Hz] (1500 1/perc)
ZAJ_SZORAS = 0.3   # mérési zaj szórása [m/s²]
TELITES = 19.6     # érzékelő méréshatára [m/s²] (±2 g)


def egy_masodperc(t_kezdet, kiegyensulyozatlansag, fordulat_arany=1.0):
    """Egy másodpercnyi rezgésjel.

    fordulat_arany: a pillanatnyi fordulatszám a névleges arányában (1.0 = teljes sebesség).
    A kiegyensúlyozatlanságból eredő erő a szögsebesség négyzetével arányos,
    ezért a rezgés amplitúdója fordulat_arany**2 szerint csökken.
    """
    t = t_kezdet + np.arange(FS) / FS
    f = F_FORGAS * fordulat_arany
    a = fordulat_arany ** 2
    jel = a * kiegyensulyozatlansag * np.sin(2 * np.pi * f * t)
    jel = jel + a * 0.3 * np.sin(2 * np.pi * 2 * f * t)   # 2. harmonikus
    jel = jel + a * 0.1 * np.sin(2 * np.pi * 3 * f * t)   # 3. harmonikus
    jel = jel + np.random.normal(0, ZAJ_SZORAS, FS)        # mérési zaj
    jel = np.clip(jel, -TELITES, TELITES)                  # érzékelő méréshatára
    return t, jel


def jellemzok(jel):
    """Peremfeldolgozás: 1000 mintából 3 szám."""
    rms = float(np.sqrt(np.mean(jel ** 2)))
    ampl = np.abs(np.fft.rfft(jel)) * 2 / FS
    frekv = np.fft.rfftfreq(FS, 1 / FS)
    i = int(np.argmax(ampl[1:])) + 1   # a 0 Hz-et kihagyjuk
    return rms, float(frekv[i]), float(ampl[i])
