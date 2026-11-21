"""Közös kiértékelési definíciók (elemzes.py és meres.py).

  téves riasztás    olyan riasztási szakasz, amely a meghibásodás ELŐTT magától megszűnik
  előrejelzési idő  a meghibásodás és a végleges (onnantól folyamatos) riasztás kezdete közötti idő
"""

KEZDET = 30            # az első 30 s-ot (a tanulási időt) egyik módszernél sem értékeljük
MEGHIBASODAS = 4.0     # ekkora valódi kiegyensúlyozatlanságnál a gép meghibásodottnak számít


def ertekel(allapotok, hiba_idx, kezdet=KEZDET):
    """allapotok: másodpercenkénti állapotlista, hiba_idx: a meghibásodás másodperce."""
    resz = [a == "RIASZTAS" for a in allapotok[kezdet:hiba_idx]]
    szakaszok, kezd = [], None
    for i, r in enumerate(resz + [False]):
        if r and kezd is None:
            kezd = i
        elif not r and kezd is not None:
            szakaszok.append((kezd, i - 1))
            kezd = None
    vegleges = szakaszok[-1] if szakaszok and szakaszok[-1][1] == len(resz) - 1 else None
    tevesek = szakaszok[:-1] if vegleges else szakaszok
    return {
        "figyelt_s": len(resz),
        "teves_riasztas": len(tevesek),
        "teves_kezdetek": [kezdet + a for a, _ in tevesek],
        "elorejelzes": (len(resz) - vegleges[0]) if vegleges else 0,
    }
