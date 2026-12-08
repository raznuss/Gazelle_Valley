"""
Runoff coefficient vs rain intensity at different durations (Givat Ram, max intensity inside each event).
Left : Spearman correlation between the runoff coefficient and the max intensity of each duration
       (all events, and events above 20 mm only, so that rain depth does not drive the result).
Right: runoff coefficient vs max 1-hour intensity, coloured by event rain depth.
Events with a coefficient above 100 % (2024-01-02, not rain-driven) are left out.
Output: reports/runoff_vs_intensity.png
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from bidi.algorithm import get_display
from matplotlib.ticker import FuncFormatter
from gazelle_valley import config as cfg

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
BLUE, INK, GREY, HOT = "#1f77b4", "#1b2a3a", "#7b8794", "#e8710a"

COLS = {10: 46, 20: 52, 30: 56, 60: 60, 120: 48, 240: 54, 360: 58, 720: 62, 1440: 50}   # duration (min) -> column of givat_ram max intensity
e = pd.read_csv(cfg.FLOW_RAIN_CSV).iloc[2:]
d = pd.DataFrame({"c": pd.to_numeric(e.iloc[:, 67]), "tot": pd.to_numeric(e.iloc[:, 45])})
for n, i in COLS.items(): d[n] = pd.to_numeric(e.iloc[:, i])
d = d.dropna(); d = d[d.c <= 1]
big = d[d.tot > 20]
rho_all = [d[n].corr(d.c, method="spearman") for n in COLS]
rho_big = [big[n].corr(big.c, method="spearman") for n in COLS]
print(f"{len(d)} events, {len(big)} above 20 mm; rain depth vs coefficient rho = {d.tot.corr(d.c, method='spearman'):.2f}")
for n, a, b in zip(COLS, rho_all, rho_big): print(f"{n:5d} min: all {a:+.2f}   >20 mm {b:+.2f}")


def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
    ax.tick_params(colors=INK, labelsize=11)
    ax.grid(color="#d5dbe1", lw=0.8, zorder=0); ax.set_axisbelow(True)


fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 6.5), gridspec_kw={"wspace": 0.22})
fig.subplots_adjust(top=0.82, left=0.06, right=0.98, bottom=0.13)
fig.suptitle(H("אחוז הנגר ועוצמת הגשם"), fontsize=22, fontweight="bold", color=INK, y=0.97)
fig.text(0.5, 0.895, H(f"נתוני גשם: גבעת רם | {len(d)} אירועים"), ha="center", fontsize=12, color=GREY)

style(a1)
x = np.arange(len(COLS)); w = 0.38
a1.bar(x - w / 2, rho_all, w, color=BLUE, label=H("כל האירועים"), zorder=3)
a1.bar(x + w / 2, rho_big, w, color=HOT, label=H(f"אירועים מעל 20 מ\"מ ({len(big)})"), zorder=3)
a1.axhline(0, color=INK, lw=1)
a1.set_xticks(x); a1.set_xticklabels([f"{n}" if n < 60 else f"{n // 60}" for n in COLS], fontsize=11)
a1.set_xlabel(H("משך העוצמה (דקות עד 30, אחר כך שעות)"), fontsize=13, color=INK)
a1.set_ylabel(H("מתאם (ספירמן) עם אחוז הנגר"), fontsize=13, color=INK)
a1.set_ylim(-0.6, 0.9)
a1.set_title(H("עד כמה העוצמה מסבירה את אחוז הנגר"), loc="right", fontsize=15, color=INK, fontweight="bold", pad=10)
a1.legend(frameon=False, fontsize=11, loc="upper left")

style(a2)
sc = a2.scatter(d[60], d.c, c=d.tot, cmap="viridis_r", s=70, zorder=3, edgecolor="white", lw=0.8)
cb = fig.colorbar(sc, ax=a2, pad=0.02); cb.set_label(H("כמה גשם ירד באירוע (מ\"מ)"), fontsize=12, color=INK)
a2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v * 100:.0f}%"))
a2.set_ylim(0, None); a2.set_xlim(0, None); a2.yaxis.set_major_locator(plt.MultipleLocator(0.05))
a2.set_xlabel(H("עוצמה מקסימלית בשעה (מ\"מ/שעה)"), fontsize=13, color=INK)
a2.set_ylabel(H("אחוז הנגר"), fontsize=13, color=INK)
a2.set_title(H("אחוז הנגר מול עוצמת שעה"), loc="right", fontsize=15, color=INK, fontweight="bold", pad=10)

fig.savefig("reports/runoff_vs_intensity.png", dpi=150)
plt.close(fig)
print("saved reports/runoff_vs_intensity.png")
