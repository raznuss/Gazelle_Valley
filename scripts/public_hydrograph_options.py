"""
Simple hydrograph pictures for non-hydrologists (Hebrew), latest rain event.
Message: one hour of very intense rain created the flow peak; the rest of the event had weaker rain and low flow.
Units: mm/h (rain intensity), m3/s (flow), m3 (volume). No axis is cut.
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
BLUE, LIGHT, DARK, INK, GREY, BAND, HOT = "#1f77b4", "#6aa7d6", "#2c3e50", "#1b2a3a", "#7b8794", "#f3f6f9", "#e8710a"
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
total_mm = rr.mm.sum()
sec = (q.timestamp - q.timestamp.iloc[0]).dt.total_seconds().values
vol = round(float(np.trapezoid(q.discharge_cms.values, sec)), -2)
ip = q.discharge_cms.idxmax(); peak_t, peak_q = q.loc[ip, "timestamp"], q.loc[ip, "discharge_cms"]
ongoing = rr.date_time.max() >= r.date_time.max() - pd.Timedelta(hours=3)

b0 = hourly.idxmax(); b1 = b0 + pd.Timedelta(hours=1); burst_mm = hourly.max()      # the strongest hour
rest = hourly[(hourly.index < b0) | (hourly.index >= b1)]
rest_max_rain = rest.max()
rest_max_flow = q[(q.timestamp < b0) | (q.timestamp >= b1 + pd.Timedelta(hours=1))].discharge_cms.max()
ratio = peak_q / rest_max_flow
x0, x1 = start.normalize(), end.normalize() + pd.Timedelta(days=1)
dayfmt = lambda t: f"{DAYS[t.weekday()]} {t:%d/%m}"
print(f"strong hour {burst_mm:.1f} mm/h at {b0}; peak {peak_q:.3f} m3/s at {peak_t}; rest: max rain {rest_max_rain:.1f} mm/h, "
      f"max flow {rest_max_flow:.3f}; ratio {ratio:.1f}; total rain {total_mm:.1f} mm; volume {vol:,.0f} m3")


# ---------------------------------------------------------------- helpers
def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
    ax.tick_params(colors=INK, labelsize=12)

def days_axis(ax):
    dl = list(pd.date_range(x0, x1 - pd.Timedelta(days=1)))
    for i, dd in enumerate(dl):
        if i % 2 == 0: ax.axvspan(dd, dd + pd.Timedelta(days=1), color=BAND, zorder=0, lw=0)
    ax.set_xlim(x0, x1)
    ax.set_xticks([dd + pd.Timedelta(hours=12) for dd in dl])
    ax.set_xticklabels([H(dayfmt(dd)) for dd in dl], fontsize=12)
    ax.tick_params(axis="x", length=0)

def headline(fig, y=0.97):
    fig.text(0.5, y, H("גשם חזק של שעה אחת יצר את שיא הזרימה בנחל"), ha="center", fontsize=22, fontweight="bold", color=INK)
    fig.text(0.5, y - 0.042, H(f"{burst_mm:.1f} מ\"מ גשם בשעה אחת הביאו זרימה גבוהה פי {ratio:.1f} מכל שיא אחר באירוע"),
             ha="center", fontsize=14, color=DARK)
    fig.text(0.5, y - 0.075, H("אירוע הגשם האחרון בעמק הצבאים | נתוני גשם: גבעת רם | נתוני זרימה: עמק הצבאים"
                               + (" | האירוע עדיין נמשך" if ongoing else "")), ha="center", fontsize=11, color=GREY)

def two_graphs(rain_ax, flow_ax):
    for a in (rain_ax, flow_ax):
        style(a); days_axis(a)
        a.axvspan(b0, b1, color=HOT, alpha=.22, zorder=1, lw=0)
    # rain intensity
    cols = [HOT if b0 <= t < b1 else LIGHT for t in hourly.index]
    rain_ax.bar(hourly.index + pd.Timedelta(minutes=30), hourly.values, width=pd.Timedelta(minutes=55), color=cols, zorder=3)
    rain_ax.set_ylabel(H("עוצמת הגשם (מ\"מ בשעה)"), fontsize=13, color=INK)
    rain_ax.set_title(H("עוצמת הגשם"), loc="right", fontsize=16, color=INK, fontweight="bold", pad=10)
    rain_ax.tick_params(labelbottom=False)
    rain_ax.annotate(H(f"גשם חזק: {burst_mm:.1f} מ\"מ בשעה") + "\n" + H(f"{dayfmt(b0)}, בין השעות {b0:%H:%M} ל-{b1:%H:%M}"),
                     xy=(b0 + pd.Timedelta(minutes=30), burst_mm), xytext=(b0 + pd.Timedelta(hours=30), burst_mm * 0.8),
                     fontsize=13, color=HOT, fontweight="bold", va="center", arrowprops=dict(arrowstyle="->", color=HOT, lw=1.6))
    rain_ax.text(0.99, 0.50, H(f"בשאר האירוע הגשם חלש יותר: עד {rest_max_rain:.1f} מ\"מ בשעה"), transform=rain_ax.transAxes,
                 ha="right", va="center", fontsize=12, color=DARK)
    # flow
    flow_ax.fill_between(q.timestamp, q.discharge_cms, color=BLUE, alpha=.35, zorder=3)
    flow_ax.plot(q.timestamp, q.discharge_cms, color=BLUE, lw=2, zorder=4)
    flow_ax.set_ylim(0, 2.6); flow_ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}"))
    flow_ax.set_ylabel(H(f"זרימה ({Q})"), fontsize=13, color=INK)
    flow_ax.set_title(H("הזרימה בנחל"), loc="right", fontsize=16, color=INK, fontweight="bold", pad=10)
    flow_ax.annotate(H(f"שיא הזרימה: {peak_q:.2f} {Q}") + "\n" + H(f"{dayfmt(peak_t)}, בשעה {peak_t:%H:%M}"),
                     xy=(peak_t, peak_q), xytext=(peak_t + pd.Timedelta(hours=30), peak_q * 0.85),
                     fontsize=13, color=HOT, fontweight="bold", va="center", arrowprops=dict(arrowstyle="->", color=HOT, lw=1.6))
    flow_ax.text(0.99, 0.30, H(f"בשאר האירוע הזרימה נמוכה: עד {rest_max_flow:.2f} {Q}"), transform=flow_ax.transAxes,
                 ha="right", va="center", fontsize=12, color=DARK)


# ---------------------------------------------------------------- A: two graphs
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 9.5), sharex=True, gridspec_kw={"height_ratios": [1, 1.5], "hspace": 0.28})
fig.subplots_adjust(top=0.82, left=0.1, right=0.96, bottom=0.07)
two_graphs(a1, a2); a2.tick_params(labelbottom=True)
headline(fig)
fig.savefig("reports/public_A_two_graphs.png", dpi=170); plt.close(fig)

# ---------------------------------------------------------------- B: three numbers + the two graphs
fig = plt.figure(figsize=(10, 11.5))
fig.text(0.5, 0.972, H("גשם חזק של שעה אחת יצר את שיא הזרימה בנחל"), ha="center", fontsize=22, fontweight="bold", color=INK)
fig.text(0.5, 0.945, H("אירוע הגשם האחרון בעמק הצבאים" + (" (עדיין נמשך)" if ongoing else "")), ha="center", fontsize=13, color=GREY)
for x, big, small, col in [(0.84, f"{burst_mm:.1f}", "מ\"מ גשם בשעה אחת", HOT),
                           (0.50, f"{peak_q:.2f}", f"{Q} – שיא הזרימה", HOT),
                           (0.16, f"{vol:,.0f}", "מ\"ק מים זרמו בנחל", BLUE)]:
    fig.text(x, 0.875, big, ha="center", fontsize=38, fontweight="bold", color=col)
    fig.text(x, 0.848, H(small), ha="center", fontsize=13, color=INK)
gs = fig.add_gridspec(2, 1, left=0.1, right=0.96, top=0.80, bottom=0.06, height_ratios=[1, 1.5], hspace=0.28)
b_rain = fig.add_subplot(gs[0]); b_flow = fig.add_subplot(gs[1], sharex=b_rain)
two_graphs(b_rain, b_flow); b_flow.tick_params(labelbottom=True)
fig.savefig("reports/public_B_numbers_and_graphs.png", dpi=170); plt.close(fig)

# ---------------------------------------------------------------- C: day-by-day table
days = [dd for dd in pd.date_range(start.normalize(), end.normalize()) if rr[rr.date_time.dt.normalize() == dd].mm.sum() > 0]
rows = [("כמה גשם ירד ביום", "מ\"מ", [rr[rr.date_time.dt.normalize() == dd].mm.sum() for dd in days], "{:.0f}"),
        ("הגשם החזק ביותר", "מ\"מ בשעה", [hourly[hourly.index.normalize() == dd].max() for dd in days], "{:.1f}"),
        ("שיא הזרימה ביום", Q, [q[q.timestamp.dt.normalize() == dd].discharge_cms.max() for dd in days], "{:.2f}")]
hot_i = int(np.argmax(rows[2][2])); wet_i = int(np.argmax(rows[0][2]))
fig = plt.figure(figsize=(10, 7.5)); headline(fig)
n = len(days); left, right = 0.06, 0.76; w = (right - left) / n
ytop = 0.78
for i, dd in enumerate(days):                                   # columns: days, earliest next to the labels
    x = right - w * (i + 0.5)          # right-to-left, like the text
    if i == hot_i: fig.patches.append(plt.Rectangle((x - w / 2, 0.08), w, ytop + 0.035 - 0.08, transform=fig.transFigure, color="#fde6d2", zorder=0))
    fig.text(x, ytop - 0.03, H(DAYS[dd.weekday()]) + f"\n{dd:%d/%m}", ha="center", va="center", fontsize=12,
             color=HOT if i == hot_i else GREY, fontweight="bold")
for k, (label, unit, vals, fmt) in enumerate(rows):
    y = ytop - 0.17 - k * 0.2
    fig.text(0.97, y + 0.03, H(label), ha="right", va="center", fontsize=14, color=INK, fontweight="bold")
    fig.text(0.97, y - 0.02, H(f"({unit})"), ha="right", va="center", fontsize=11, color=GREY)
    for i, v in enumerate(vals):
        fig.text(right - w * (i + 0.5), y, fmt.format(v), ha="center", va="center", fontsize=22, fontweight="bold",
                 color=HOT if i == hot_i else DARK)
note = (f"{dayfmt(days[hot_i])} לא היה היום הגשום ביותר, אבל הגשם בו היה החזק ביותר – והזרימה בו הייתה הגבוהה ביותר"
        if hot_i != wet_i else f"{dayfmt(days[hot_i])} היה היום עם הגשם החזק ביותר והזרימה הגבוהה ביותר")
fig.text(0.5, 0.03, H(note), ha="center", fontsize=12, color=DARK, fontweight="bold")
fig.savefig("reports/public_C_day_table.png", dpi=170); plt.close(fig)
