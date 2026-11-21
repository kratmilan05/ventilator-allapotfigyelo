"""Állapotértelmező logika (döntés), hálózattól függetlenül.

Két módszer:
  fix     - fix küszöbök a pillanatnyi 25 Hz-es csúcsamplitúdóra (kiindulási módszer)
  median  - a gép saját alapvonalából tanult küszöbök, az utolsó 7 s mediánjára alkalmazva
"""
from collections import deque

import numpy as np

MODSZEREK = ("fix", "median")


class Detektor:
    def __init__(self, modszer="fix", fix_figy=1.5, fix_riaszt=2.5, tanulasi_ido=30,
                 k_sigma=6, riaszt_arany=2.5, median_ablak=7):
        if modszer not in MODSZEREK:
            raise ValueError(f"Ismeretlen módszer: {modszer}")
        self.modszer = modszer
        self.tanulasi_ido = tanulasi_ido
        self.k_sigma = k_sigma
        self.riaszt_arany = riaszt_arany
        self.kuszob_figy = fix_figy
        self.kuszob_riaszt = fix_riaszt
        self.alapvonal = None
        self.sigma = None
        self._tanulo = []
        self._ablak = deque(maxlen=median_ablak)

    @property
    def tanul(self):
        return self.modszer == "median" and self.alapvonal is None

    def lep(self, csucs):
        """Egy új csúcsérték feldolgozása. Visszaadja: (vizsgált érték, állapot)."""
        if self.tanul:
            self._tanulo.append(csucs)
            if len(self._tanulo) >= self.tanulasi_ido:
                adatok = np.array(self._tanulo)
                self.alapvonal = float(np.median(adatok))
                # MAD-alapú szórásbecslés: az átmeneti zavarok nem torzítják
                self.sigma = 1.4826 * float(np.median(np.abs(adatok - self.alapvonal)))
                self.kuszob_figy = self.alapvonal + self.k_sigma * self.sigma
                self.kuszob_riaszt = self.riaszt_arany * self.alapvonal
            return csucs, "TANULAS"

        if self.modszer == "median":
            self._ablak.append(csucs)
            ertek = float(np.median(self._ablak))
        else:
            ertek = csucs

        if ertek >= self.kuszob_riaszt:
            return ertek, "RIASZTAS"
        if ertek >= self.kuszob_figy:
            return ertek, "FIGYELMEZTETES"
        return ertek, "NORMAL"

    def ablak_torles(self):
        self._ablak.clear()


def elveszett_uzenetek(elozo_seq, uj_seq):
    """Hány üzenet hiányzik két egymás után érkezett sorszám között (negatív: újraindult a forrás)."""
    if elozo_seq is None:
        return 0
    return uj_seq - elozo_seq - 1
