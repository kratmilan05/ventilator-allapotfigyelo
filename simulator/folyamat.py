"""A szimulált fizikai folyamat: egy ventilátor, amely idővel kiegyensúlyozatlanná válik.

Ezt használja az élő szimulátor (publisher.py), a mérési szkript (experiment/meres.py)
és az automatikus tesztek is, így mindhárom pontosan ugyanazt a modellt futtatja.
"""
import random

from jel import egy_masodperc, jellemzok


class Ventilator:
    def __init__(self, hiba_kezdete=60, romlas=0.02, zavar_valoszinuseg=0.03,
                 zavar_hossz=3, zavar_min=0.5, zavar_max=2.0, rng=None):
        self.hiba_kezdete = hiba_kezdete        # a romlás kezdete indulás/javítás után [s]
        self.romlas = romlas                    # a kiegyensúlyozatlanság növekedése [1/s]
        self.zavar_valoszinuseg = zavar_valoszinuseg
        self.zavar_hossz = zavar_hossz          # egy átmeneti zavar hossza [s]
        self.zavar_min = zavar_min
        self.zavar_max = zavar_max
        self.rng = rng if rng is not None else random.Random(42)

        self.sim_ido = 0                        # szimulált idő [s]
        self.fordulat_arany = 1.0               # 1.0 = névleges fordulatszám
        self.romlas_kezdete = hiba_kezdete
        self._zavar_hatra = 0
        self._zavar = 0.0

    def kiegyensulyozatlansag(self):
        """A gép valódi állapota (a felügyelő rendszer ezt nem látja)."""
        if self.sim_ido < self.romlas_kezdete:
            return 1.0
        return 1.0 + self.romlas * (self.sim_ido - self.romlas_kezdete)

    def lassit(self, arany):
        """Aktuátor: a fordulatszám csökkentése."""
        self.fordulat_arany = float(arany)

    def javit(self):
        """Karbantartás: kiegyensúlyozás, teljes sebesség, a romlás később újrakezdődik."""
        self.fordulat_arany = 1.0
        self.romlas_kezdete = self.sim_ido + self.hiba_kezdete

    def lepes(self):
        """Egy másodpercnyi működés: valódi állapot, 1 kHz-es mérés és peremfeldolgozás."""
        k = self.kiegyensulyozatlansag()
        if self._zavar_hatra == 0 and self.rng.random() < self.zavar_valoszinuseg:
            self._zavar_hatra = self.zavar_hossz
            self._zavar = self.rng.uniform(self.zavar_min, self.zavar_max)
        zavar = self._zavar if self._zavar_hatra > 0 else 0.0
        if self._zavar_hatra > 0:
            self._zavar_hatra -= 1

        _, jel = egy_masodperc(self.sim_ido, k + zavar, self.fordulat_arany)
        rms, csucs_frekv, csucs_ampl = jellemzok(jel)

        eredmeny = {
            "sim_ido": self.sim_ido,
            "kiegyensulyozatlansag": k,
            "zavar": zavar,
            "fordulat_arany": self.fordulat_arany,
            "rms": rms,
            "csucs_frekv": csucs_frekv,
            "csucs_ampl": csucs_ampl,
        }
        self.sim_ido += 1
        return eredmeny
