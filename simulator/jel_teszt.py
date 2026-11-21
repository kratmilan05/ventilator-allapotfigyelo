import numpy as np
import matplotlib.pyplot as plt
from jel import egy_masodperc, FS


np.random.seed(42)   # mindig ugyanaz a "véletlen" zaj, így az ábra reprodukálható

t, jel_ep = egy_masodperc(0, 1.0)      # ép ventilátor
t, jel_hibas = egy_masodperc(0, 3.0)   # kiegyensúlyozatlan ventilátor

frekv = np.fft.rfftfreq(FS, 1 / FS)
ampl_ep = np.abs(np.fft.rfft(jel_ep)) * 2 / FS
ampl_hibas = np.abs(np.fft.rfft(jel_hibas)) * 2 / FS

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 7))

# Felső grafikon: időtartomány (első 0,2 s)
ax1.plot(t[:200], jel_hibas[:200], label="Kiegyensúlyozatlan (3,0)", color="tab:red")
ax1.plot(t[:200], jel_ep[:200], label="Ép (1,0)", color="tab:blue")
ax1.set_xlabel("Idő [s]")
ax1.set_ylabel("Gyorsulás [m/s²]")
ax1.set_title("Rezgésjel időtartományban")
ax1.legend()
ax1.grid(True)

# Alsó grafikon: spektrum (0–150 Hz)
ax2.plot(frekv, ampl_hibas, label="Kiegyensúlyozatlan (3,0)", color="tab:red")
ax2.plot(frekv, ampl_ep, label="Ép (1,0)", color="tab:blue")
ax2.set_xlim(0, 150)
ax2.set_xlabel("Frekvencia [Hz]")
ax2.set_ylabel("Amplitúdó [m/s²]")
ax2.set_title("Rezgésjel spektruma")
ax2.legend()
ax2.grid(True)

plt.tight_layout()
plt.savefig("docs/jel_ep_vs_hibas.png", dpi=200)
plt.show()