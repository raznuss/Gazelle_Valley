"""
Runoff coefficient of all flow events (Givat Ram rain, catchment 1.1 km2), from flow_rain_events.csv.
Left: runoff depth vs rain depth (log-log), lines of constant runoff coefficient.
Right: runoff coefficient of each event in time order (log scale, so nothing is cut).
Output: reports/runoff_all_events.png
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from matplotlib.ticker import FuncFormatter
from bidi.algorithm import get_display
from gazelle_valley import config as cfg

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
BLUE, INK, GREY, HOT = "#1f77b4", "#1b2a3a", "#7b8794", "#e8710a"

e = pd.read_csv(cfg.FLOW_RAIN_CSV).iloc[2:]
ev = pd.DataFrame({"t": pd.to_datetime(e["discharge.3"]),
                   "rain": pd.to_numeric(e.iloc[:, 45]), "runoff": pd.to_numeric(e.iloc[:, 64]),
                   "c": pd.to_numeric(e.iloc[:, 67])}).dropna().sort_values("t").reset_index(drop=True)
last = ev.iloc[-1]; odd = ev.loc[ev.c.idxmax()]; med = ev.c.median()
print(f"{len(ev)} events; median runoff coefficient {med:.3f}; latest {last.c:.3f}; extreme {odd.c:.1f} on {odd.t:%Y-%m-%d}")


def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
    ax.tick_params(colors=INK, labelsize=11)
    ax.grid(color="#d5dbe1", lw=0.8, zorder=0); ax.set_axisbelow(True)

pct = FuncFormatter(lambda v, p: f"{v * 100:g}%")
plain = FuncFormatter(lambda v, p: f"{v:g}")
colors = [HOT if i == len(ev) - 1 else BLUE for i in range(len(ev))]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 6.5), gridspec_kw={"wspace": 0.22})
fig.subplots_adjust(top=0.82, left=0.06, right=0.98, bottom=0.12)
fig.suptitle(H(f"אחוז הנגר בכל אירועי הזרימה ({len(ev)} אירועים)"), fontsize=22, fontweight="bold", color=INK, y=0.97)
fig.text(0.5, 0.895, H("נתוני גשם: גבעת רם | שטח האגן: 1.1 קמ\"ר | האירוע האחרון (עדיין נמשך) בכתום"),
         ha="center", fontsize=12, color=GREY)

# ---- left: runoff depth vs rain depth
style(a1)
x = np.array([0.3, 300])
for c, lab in [(0.01, "1%"), (0.1, "10%"), (1.0, "100%")]:
    a1.plot(x, x * c, color="#9aa5b1", lw=1.2, ls="--", zorder=1)
    a1.text(150, 150 * c * 1.15, lab, color=GREY, fontsize=11, ha="right")
a1.scatter(ev.rain, ev.runoff, c=colors, s=60, zorder=3, edgecolor="white", lw=0.8)
a1.set_xscale("log"); a1.set_yscale("log"); a1.set_xlim(0.3, 300); a1.set_ylim(0.003, 300)
a1.xaxis.set_major_formatter(plain); a1.yaxis.set_major_formatter(plain)
a1.set_xlabel(H("כמה גשם ירד (מ\"מ)"), fontsize=13, color=INK)
a1.set_ylabel(H("כמה נגר נוצר (מ\"מ)"), fontsize=13, color=INK)
a1.set_title(H("כל אירוע: גשם מול נגר"), loc="right", fontsize=15, color=INK, fontweight="bold", pad=10)
a1.annotate(H("אירוע חריג: 02/01/2024"), xy=(odd.rain, odd.runoff), xytext=(odd.rain * 2.2, odd.runoff * 3),
            fontsize=11, color=INK, arrowprops=dict(arrowstyle="->", color=INK, lw=1.2))

# ---- right: coefficient by event, in time order
style(a2)
a2.axhline(med, color=INK, lw=1.4, ls="--", zorder=2)
a2.text(pd.Timestamp("2024-06-01"), med * 1.2, H(f"חציון: {med * 100:.0f}%"), fontsize=12, color=INK, fontweight="bold")
a2.scatter(ev.t, ev.c, c=colors, s=60, zorder=3, edgecolor="white", lw=0.8)
a2.set_yscale("log"); a2.set_ylim(0.001, 30); a2.yaxis.set_major_formatter(pct)
a2.set_ylabel(H("אחוז הנגר"), fontsize=13, color=INK)
a2.set_title(H("אחוז הנגר בכל אירוע, לפי תאריך"), loc="right", fontsize=15, color=INK, fontweight="bold", pad=10)
a2.annotate(H(f"{odd.t:%d/%m/%Y}: {odd.c * 100:,.0f}%"), xy=(odd.t, odd.c), xytext=(odd.t + pd.Timedelta(days=60), odd.c * 0.5),
            fontsize=11, color=INK, arrowprops=dict(arrowstyle="->", color=INK, lw=1.2))
a2.annotate(H(f"האחרון: {last.c * 100:.0f}%"), xy=(last.t, last.c), xytext=(last.t - pd.Timedelta(days=170), last.c * 6),
            fontsize=12, color=HOT, fontweight="bold", arrowprops=dict(arrowstyle="->", color=HOT, lw=1.6))

fig.savefig("reports/runoff_all_events.png", dpi=150)
plt.close(fig)
print("saved reports/runoff_all_events.png")
