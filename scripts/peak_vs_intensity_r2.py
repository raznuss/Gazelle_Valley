"""
r^2 between the peak flow of each event and the maximum rain intensity inside the event, for different durations
(Givat Ram, Pearson correlation). x = duration, y = r^2.
Events with a volume coefficient above 100 % (2024-01-02, not rain-driven) are left out.
Output: reports/peak_vs_intensity_r2.png
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from bidi.algorithm import get_display
from gazelle_valley import config as cfg

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
BLUE, INK, GREY = "#1f77b4", "#1b2a3a", "#7b8794"
COLS = {10: 46, 20: 52, 30: 56, 60: 60, 120: 48, 240: 54, 360: 58, 720: 62, 1440: 50}   # minutes -> max intensity column (Givat Ram)

e = pd.read_csv(cfg.FLOW_RAIN_CSV).iloc[2:]
d = pd.DataFrame({"q": pd.to_numeric(e.iloc[:, 2]), "c": pd.to_numeric(e.iloc[:, 67])})
for n, i in COLS.items(): d[n] = pd.to_numeric(e.iloc[:, i])
d = d.dropna(); d = d[d.c <= 1]
r2 = [np.corrcoef(d[n], d.q)[0, 1] ** 2 for n in COLS]
for n, v in zip(COLS, r2): print(f"{n:5d} min: r2 = {v:.2f}")
print(f"{len(d)} events")

fig, ax = plt.subplots(figsize=(10, 6.5))
fig.subplots_adjust(top=0.84, left=0.1, right=0.97, bottom=0.13)
fig.suptitle(H("הקשר בין שיא הספיקה לעוצמת הגשם, לפי משך"), fontsize=21, fontweight="bold", color=INK, y=0.97)
fig.text(0.5, 0.895, H(f"נתוני גשם: גבעת רם | {len(d)} אירועים"), ha="center", fontsize=12, color=GREY)
for s in ("top", "right"): ax.spines[s].set_visible(False)
for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
ax.grid(color="#d5dbe1", lw=0.8, zorder=0); ax.set_axisbelow(True); ax.tick_params(colors=INK, labelsize=12)
x = np.arange(len(COLS))
ax.plot(x, r2, color=BLUE, lw=3, marker="o", ms=9, zorder=3)
for xi, v in zip(x, r2): ax.text(xi, v + 0.03, f"{v:.2f}", ha="center", fontsize=12, color=INK, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels([H(f"{n} דק׳" if n < 60 else f"{n // 60} שע׳") for n in COLS], fontsize=12)
ax.set_ylim(0, 1)
ax.set_xlabel(H("משך הגשם (העוצמה המקסימלית באירוע)"), fontsize=13, color=INK)
ax.set_ylabel("r²", fontsize=15, color=INK)
fig.savefig("reports/peak_vs_intensity_r2.png", dpi=150)
plt.close(fig)
print("saved reports/peak_vs_intensity_r2.png")
