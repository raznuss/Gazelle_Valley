"""
Very simple hydrograph pictures for non-hydrologists (Hebrew), latest rain event.
Rain on top (mm per hour), flow below (m3/s), same time axis. Nothing is cut.
Outputs: reports/public_A_two_graphs.png, public_B_numbers_and_graphs.png, public_C_day_table.png
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from matplotlib.ticker import FuncFormatter
from bidi.algorithm import get_display
from gazelle_valley import config as cfg
from gazelle_valley.discharge import load_discharge

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
BLUE, LIGHT, INK, GREY, HOT = "#1f77b4", "#6aa7d6", "#1b2a3a", "#7b8794", "#e8710a"
DAYS = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]
Q = "מ³/ש׳"

# ---------------------------------------------------------------- data
d = load_discharge(cfg.DISCHARGE_RAW_CSV)
r = pd.read_csv(cfg.RAM_PROC_CSV); r["date_time"] = pd.to_datetime(r["date_time"])
ev = pd.read_csv(cfg.FLOW_RAIN_CSV).iloc[2:]
start = pd.to_datetime(ev.iloc[-1]["rain"])
end = min(r.date_time.max(), d.timestamp.max() + pd.Timedelta(hours=1))
q = d[(d.timestamp >= start) & (d.timestamp <= end)].copy()
rr = r[(r.date_time >= start) & (r.date_time <= end)].copy()
rr["mm"] = rr.rain_intens_10min_mm_hr / 6
hourly = rr.set_index("date_time").mm.resample("1h").sum()           # mm in each clock hour = mm per hour
sec = (q.timestamp - q.timestamp.iloc[0]).dt.total_seconds().values
vol = round(float(np.trapezoid(q.discharge_cms.values, sec)), -2)
ip = q.discharge_cms.idxmax(); peak_t, peak_q = q.loc[ip, "timestamp"], q.loc[ip, "discharge_cms"]
ongoing = rr.date_time.max() >= r.date_time.max() - pd.Timedelta(hours=3)
b0 = hourly.idxmax(); b1 = b0 + pd.Timedelta(hours=1); burst_mm = hourly.max()      # the strongest hour
x0, x1 = start.normalize(), end.normalize() + pd.Timedelta(days=1)
dayfmt = lambda t: f"{DAYS[t.weekday()]} {t:%d/%m}"
print(f"strong hour {burst_mm:.1f} mm/h at {b0}; peak {peak_q:.3f} m3/s at {peak_t}; volume {vol:,.0f} m3")


def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
    ax.tick_params(colors=INK, labelsize=12)

def titles(fig, y=0.965):
    fig.text(0.5, y, H("אירוע הגשם האחרון בעמק הצבאים" + (" (עדיין נמשך)" if ongoing else "")), ha="center", fontsize=22, fontweight="bold", color=INK)
    fig.text(0.5, y - 0.045, H(f"שעה אחת של גשם חזק ({burst_mm:.1f} מ\"מ) יצרה את שיא הזרימה: {peak_q:.2f} {Q}"),
             ha="center", fontsize=14, color=INK)

def two_graphs(rain_ax, flow_ax):
    for a in (rain_ax, flow_ax):
        style(a); a.set_xlim(x0, x1)
        a.set_xticks(pd.date_range(x0, x1 - pd.Timedelta(days=1)) + pd.Timedelta(hours=12))
        a.set_xticklabels([H(dayfmt(t)) for t in pd.date_range(x0, x1 - pd.Timedelta(days=1))], fontsize=12)
        a.tick_params(axis="x", length=0)
    cols = [HOT if b0 <= t < b1 else LIGHT for t in hourly.index]
    rain_ax.bar(hourly.index + pd.Timedelta(minutes=30), hourly.values, width=pd.Timedelta(minutes=55), color=cols)
    rain_ax.set_ylabel(H("מ\"מ בשעה"), fontsize=13, color=INK)
    rain_ax.set_title(H("כמה גשם ירד"), loc="right", fontsize=16, color=INK, fontweight="bold", pad=10)
    rain_ax.tick_params(labelbottom=False)
    rain_ax.annotate(H(f"{burst_mm:.1f} מ\"מ בשעה אחת"), xy=(b0 + pd.Timedelta(minutes=30), burst_mm),
                     xytext=(b0 + pd.Timedelta(hours=30), burst_mm * 0.85), fontsize=13, color=HOT, fontweight="bold",
                     va="center", arrowprops=dict(arrowstyle="->", color=HOT, lw=1.6))
    flow_ax.fill_between(q.timestamp, q.discharge_cms, color=BLUE, alpha=.35)
    flow_ax.plot(q.timestamp, q.discharge_cms, color=BLUE, lw=2)
    flow_ax.set_ylim(0, 2.6); flow_ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}"))
    flow_ax.set_ylabel(H(Q), fontsize=13, color=INK)
    flow_ax.set_title(H("כמה מים זרמו בנחל"), loc="right", fontsize=16, color=INK, fontweight="bold", pad=10)
    flow_ax.annotate(H(f"שיא: {peak_q:.2f} {Q}"), xy=(peak_t, peak_q), xytext=(peak_t + pd.Timedelta(hours=30), peak_q * 0.85),
                     fontsize=13, color=HOT, fontweight="bold", va="center", arrowprops=dict(arrowstyle="->", color=HOT, lw=1.6))


# ---------------------------------------------------------------- A: two graphs
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 9), sharex=True, gridspec_kw={"height_ratios": [1, 1.5], "hspace": 0.3})
fig.subplots_adjust(top=0.82, left=0.1, right=0.96, bottom=0.07)
two_graphs(a1, a2); a2.tick_params(labelbottom=True)
titles(fig)
fig.savefig("reports/public_A_two_graphs.png", dpi=170); plt.close(fig)

# ---------------------------------------------------------------- B: three numbers + the two graphs
fig = plt.figure(figsize=(10, 11))
titles(fig, 0.975)
for x, big, small, col in [(0.84, f"{burst_mm:.1f}", "מ\"מ גשם בשעה אחת", HOT),
                           (0.50, f"{peak_q:.2f}", f"{Q} – שיא הזרימה", HOT),
                           (0.16, f"{vol:,.0f}", "מ\"ק מים זרמו בנחל", BLUE)]:
    fig.text(x, 0.855, big, ha="center", fontsize=38, fontweight="bold", color=col)
    fig.text(x, 0.828, H(small), ha="center", fontsize=13, color=INK)
gs = fig.add_gridspec(2, 1, left=0.1, right=0.96, top=0.78, bottom=0.06, height_ratios=[1, 1.5], hspace=0.3)
b_rain = fig.add_subplot(gs[0]); b_flow = fig.add_subplot(gs[1], sharex=b_rain)
two_graphs(b_rain, b_flow); b_flow.tick_params(labelbottom=True)
fig.savefig("reports/public_B_numbers_and_graphs.png", dpi=170); plt.close(fig)

# ---------------------------------------------------------------- C: day-by-day table (no graph)
days = [dd for dd in pd.date_range(start.normalize(), end.normalize()) if rr[rr.date_time.dt.normalize() == dd].mm.sum() > 0]
rows = [("כמה גשם ירד", "מ\"מ", [rr[rr.date_time.dt.normalize() == dd].mm.sum() for dd in days], "{:.0f}"),
        ("הגשם החזק ביותר", "מ\"מ בשעה", [hourly[hourly.index.normalize() == dd].max() for dd in days], "{:.1f}"),
        ("שיא הזרימה", Q, [q[q.timestamp.dt.normalize() == dd].discharge_cms.max() for dd in days], "{:.2f}")]
hot_i = int(np.argmax(rows[2][2]))
fig = plt.figure(figsize=(10, 7)); titles(fig)
n = len(days); left, right = 0.04, 0.76; w = (right - left) / n; ytop = 0.74
for i, dd in enumerate(days):                                   # earliest day next to the labels (right-to-left)
    x = right - w * (i + 0.5)
    if i == hot_i: fig.patches.append(plt.Rectangle((x - w / 2, 0.06), w, ytop + 0.035 - 0.06, transform=fig.transFigure, color="#fde6d2", zorder=0))
    fig.text(x, ytop, H(DAYS[dd.weekday()]) + f"\n{dd:%d/%m}", ha="center", va="center", fontsize=12,
             color=HOT if i == hot_i else GREY, fontweight="bold")
for k, (label, unit, vals, fmt) in enumerate(rows):
    y = ytop - 0.17 - k * 0.2
    fig.text(0.97, y + 0.03, H(label), ha="right", va="center", fontsize=14, color=INK, fontweight="bold")
    fig.text(0.97, y - 0.02, H(f"({unit})"), ha="right", va="center", fontsize=11, color=GREY)
    for i, v in enumerate(vals):
        fig.text(right - w * (i + 0.5), y, fmt.format(v), ha="center", va="center", fontsize=22, fontweight="bold",
                 color=HOT if i == hot_i else INK)
fig.savefig("reports/public_C_day_table.png", dpi=170); plt.close(fig)
