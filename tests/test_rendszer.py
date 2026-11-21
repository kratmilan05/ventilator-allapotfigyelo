"""Egységtesztek (hálózat nélkül).   Futtatás a projektmappából:  py -m pytest -v"""
import os
import sys

import numpy as np
import pytest

GYOKER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GYOKER, "simulator"))
sys.path.insert(0, os.path.join(GYOKER, "monitor"))

from detektor import Detektor, elveszett_uzenetek  # noqa: E402
from jel import egy_masodperc, jellemzok  # noqa: E402


def test_u1_csucs_a_forgasi_frekvencian():
    """TC-U1: a spektrális csúcs 25 Hz-en van, amplitúdója a kiegyensúlyozatlanság."""
    np.random.seed(1)
    _, frekv, ampl = jellemzok(egy_masodperc(0, 3.0)[1])
    assert frekv == 25 and ampl == pytest.approx(3.0, abs=0.05)


def test_u2_lassitas_hatasa():
    """TC-U2: 60%-os fordulatnál a csúcs 15 Hz-re kerül, amplitúdója 0,36-szoros."""
    np.random.seed(1)
    _, frekv, ampl = jellemzok(egy_masodperc(0, 3.0, fordulat_arany=0.6)[1])
    assert frekv == 15 and ampl == pytest.approx(3.0 * 0.36, abs=0.05)


def test_u3_fix_kuszob_dontesei():
    """TC-U3: a fix küszöbös döntés a három tartományban."""
    d = Detektor("fix")
    assert [d.lep(x)[1] for x in (1.0, 1.6, 2.6)] == ["NORMAL", "FIGYELMEZTETES", "RIASZTAS"]


def test_u4_median_kiszuri_a_zavart_de_a_tartos_romlast_nem():
    """TC-U4: egy 3 s-os zavar nem okoz riasztást, a tartós emelkedés igen."""
    d = Detektor("median")
    for _ in range(30):
        d.lep(1.0)
    assert "RIASZTAS" not in [d.lep(x)[1] for x in [1.0] * 10 + [3.0] * 3 + [1.0] * 10]
    assert [d.lep(3.0)[1] for _ in range(6)][-1] == "RIASZTAS"


def test_u5_uzenetvesztes_felismerese():
    """TC-U5: a sorszámhézag felismerése."""
    assert elveszett_uzenetek(5, 6) == 0
    assert elveszett_uzenetek(5, 8) == 2
