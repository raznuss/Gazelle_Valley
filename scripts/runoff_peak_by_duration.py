"""
Peak runoff coefficient by rain duration (rational method): C(D) = Qpeak / (i_D * A)
  Qpeak = peak flow of the event, i_D = strongest rain intensity of duration D inside the event (Givat Ram),
  A = catchment area. This is the "design" runoff coefficient, so it can be compared with values used for
  urban catchments (residential 0.3-0.6, commercial 0.7-0.95).
Events with a volume coefficient above 100 % (2024-01-02, not rain-driven) are left out.
Output: reports/runoff_peak_by_duration.png
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from bidi.algorithm import get_display
from matplotlib.lines import Line2D
from gazelle_valley import config as cfg

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
BLUE, INK, GREY, HOT = "#1f77b4", "#1b2a3a", "#7b8794", "#e8710a"
A = cfg.CATCHMENT_AREA_KM2 * 1e6
DUR = {10: 46, 20: 52, 30: 56, 60: 60, 120: 48, 240: 54}        # minutes -> column of Givat Ram max intensity (mm/h)

e = pd.read_csv(cfg.FLOW_RAIN_CSV).iloc[2:]
d = pd.DataFrame({"t": pd.to_datetime(e["discharge.3"]), "q": pd.to_numeric(e.iloc[:, 2]),
                  "c": pd.to_numeric(e.iloc[:, 67]), "tot": pd.to_numeric(e.iloc[:, 45])})
for n, i in DUR.items(): d[n] = d.q / (pd.to_numeric(e.iloc[:, i]) / 3.6e6 * A)
d = d[d.c <= 1].dropna().sort_values("t").reset_index(drop=True)
big = d[d.tot > 20]; last = d.iloc[-1]
x = np.arange(len(DUR)); cols = list(DUR)
for n in cols: print(f"{n:4d} min: median all {d[n].median():.2f}, events >20 mm {big[n].median():.2f}, latest {last[n]:.2f}")


def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
    ax.tick_params(colors=INK, labelsize=12)
    ax.grid(color="#d5dbe1", lw=0.8, zorder=0); ax.set_axisbelow(True)


fig, ax = plt.subplots(figsize=(10, 7))
fig.subplots_adjust(top=0.84, left=0.1, right=0.97, bottom=0.12)
fig.suptitle(H("מקדם הנגר לפי משך הגשם"), fontsize=22, fontweight="bold", color=INK, y=0.97)
fig.text(0.5, 0.895, H("שיא הספיקה חלקי (עוצמת הגשם × שטח האגן) | נתוני גשם: גבעת רם"), ha="center", fontsize=12, color=GREY)
style(ax)
ax.axhspan(0.3, 0.6, color="#cfe3f3", alpha=0.6, zorder=1)
ax.text(-0.35, 0.56, H("ערכי תכנון לשכונת מגורים (0.3 עד 0.6)"), ha="left", va="center", fontsize=12, color="#3a6a94")
for _, r in d.iterrows(): ax.plot(x, r[cols].values.astype(float), color=BLUE, alpha=0.18, lw=1, zorder=2)
ax.plot(x, [big[n].median() for n in cols], color=INK, lw=3, marker="o", ms=8, zorder=4)
ax.plot(x, [last[n] for n in cols], color=HOT, lw=3, marker="D", ms=8, zorder=5)
ax.set_xticks(x); ax.set_xticklabels([H(f"{n} דק׳" if n < 60 else f"{n // 60} שע׳") for n in cols], fontsize=12)
ax.set_xlabel(H("משך הגשם (העוצמה החזקה ביותר באירוע)"), fontsize=13, color=INK)
ax.set_ylabel(H("מקדם נגר לפי שיא הספיקה"), fontsize=13, color=INK)
ax.set_ylim(0, 1)
ax.legend(handles=[Line2D([], [], color=BLUE, alpha=0.4, lw=1.5, label=H(f"כל אירוע ({len(d)})")),
                   Line2D([], [], color=INK, lw=3, marker="o", label=H(f"חציון, אירועים מעל 20 מ\"מ ({len(big)})")),
                   Line2D([], [], color=HOT, lw=3, marker="D", label=H("האירוע האחרון"))],
          loc="upper left", frameon=False, fontsize=12)
fig.savefig("reports/runoff_peak_by_duration.png", dpi=150)
plt.close(fig)
print("saved reports/runoff_peak_by_duration.png")
