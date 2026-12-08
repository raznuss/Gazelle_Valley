"""
Plain hydrograph picture (Hebrew labels) of the latest rain event.
Top: rain in 10-minute steps (mm per 10 minutes). Bottom: flow (m3/s). Same time axis, horizontal grid, nothing cut.
Output: reports/public_graph.png
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter
from bidi.algorithm import get_display
from gazelle_valley import config as cfg
from gazelle_valley.discharge import load_discharge

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
BLUE, LIGHT, INK, HOT = "#1f77b4", "#6aa7d6", "#1b2a3a", "#e8710a"
DAYS = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]
Q = "מ³/ש׳"

d = load_discharge(cfg.DISCHARGE_RAW_CSV)
r = pd.read_csv(cfg.RAM_PROC_CSV); r["date_time"] = pd.to_datetime(r["date_time"])
ev = pd.read_csv(cfg.FLOW_RAIN_CSV).iloc[2:]
start = pd.to_datetime(ev.iloc[-1]["rain"])
end = min(r.date_time.max(), d.timestamp.max() + pd.Timedelta(hours=1))
q = d[(d.timestamp >= start) & (d.timestamp <= end)]
rr = r[(r.date_time >= start) & (r.date_time <= end)].copy()
rr["mm"] = rr.rain_intens_10min_mm_hr / 6
ip = q.discharge_cms.idxmax(); peak_t, peak_q = q.loc[ip, "timestamp"], q.loc[ip, "discharge_cms"]
ib = rr.mm.idxmax(); burst_t, burst_mm = rr.loc[ib, "date_time"], rr.loc[ib, "mm"]
x0, x1 = start.normalize(), end.normalize() + pd.Timedelta(days=1)
days = pd.date_range(x0, x1 - pd.Timedelta(days=1))


def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
    ax.tick_params(colors=INK, labelsize=12)
    ax.grid(axis="y", color="#d5dbe1", lw=0.9, zorder=0); ax.set_axisbelow(True)
    ax.set_xlim(x0, x1)
    ax.set_xticks(days + pd.Timedelta(hours=12))
    ax.set_xticklabels([H(f"{DAYS[t.weekday()]} {t:%d/%m}") for t in days], fontsize=12)
    ax.tick_params(axis="x", length=0)

def arrow(ax, xy, text, dx_hours, dy, color=HOT):
    """Orange arrow pointing at xy, with its text at the other end."""
    ax.annotate(H(text), xy=xy, xytext=(xy[0] + pd.Timedelta(hours=dx_hours), xy[1] - dy), fontsize=13, color=color,
                fontweight="bold", va="center", ha="left",
                arrowprops=dict(arrowstyle="->", color=HOT, lw=2.2, shrinkA=4))


fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 9.5), sharex=True, gridspec_kw={"height_ratios": [1, 1.5], "hspace": 0.12})
fig.subplots_adjust(top=0.92, left=0.1, right=0.96, bottom=0.07)
fig.suptitle(H("אירוע הגשם האחרון בעמק הצבאים"), fontsize=21, fontweight="bold", color=INK, y=0.975)
for a in (a1, a2): style(a)

# the 10-minute value is drawn over the 10 minutes that end at its time stamp
a1.bar(rr.date_time - pd.Timedelta(minutes=10), rr.mm, width=pd.Timedelta(minutes=10), align="edge", color=LIGHT, edgecolor=LIGHT, lw=0.6, zorder=3)
a1.set_ylim(0, 10)
a1.set_ylabel(H("גשם (מ\"מ ב-10 דקות)"), fontsize=13, color=INK)
a1.tick_params(labelbottom=False)
arrow(a1, (burst_t, burst_mm), f"הגשם החזק ביותר: {burst_mm:.1f} מ\"מ ב-10 דקות", 20, 1.2)

a2.fill_between(q.timestamp, q.discharge_cms, color=BLUE, alpha=.35, zorder=3)
a2.plot(q.timestamp, q.discharge_cms, color=BLUE, lw=2, zorder=4)
a2.set_ylim(0, 2.6); a2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}"))
a2.set_ylabel(H(f"זרימה ({Q})"), fontsize=13, color=INK)
arrow(a2, (peak_t, peak_q), f"שיא הזרימה: {peak_q:.2f} {Q}", 20, 0.3)

fig.savefig("reports/public_graph.png", dpi=170)
plt.close(fig)
print("saved reports/public_graph.png")
