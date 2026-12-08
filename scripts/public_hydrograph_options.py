"""Plain-language hydrograph designs for non-hydrologists (Hebrew), latest event. Units: mm, m3/s, m3."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
import numpy as np, pandas as pd
from matplotlib.ticker import FuncFormatter
from bidi.algorithm import get_display
from gazelle_valley import config as cfg
from gazelle_valley.discharge import load_discharge

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
BLUE, DARK, INK, GREY, BAND = "#1f77b4", "#2c3e50", "#1b2a3a", "#7b8794", "#f3f6f9"
DAYS = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]
Q_UNIT = "מ³/ש׳"          # m3/s

d = load_discharge(cfg.DISCHARGE_RAW_CSV)
r = pd.read_csv(cfg.RAM_PROC_CSV); r["date_time"] = pd.to_datetime(r["date_time"])
ev = pd.read_csv(cfg.FLOW_RAIN_CSV).iloc[2:]
start = pd.to_datetime(ev.iloc[-1]["rain"])
end = min(r.date_time.max(), d.timestamp.max() + pd.Timedelta(hours=1))
q = d[(d.timestamp >= start) & (d.timestamp <= end)].copy()
rr = r[(r.date_time >= start) & (r.date_time <= end)].copy()
rr["mm"] = rr.rain_intens_10min_mm_hr / 6
hourly = rr.set_index("date_time").mm.resample("1h").sum()
rr["cum"] = rr.mm.cumsum()
total_mm = rr.mm.sum()
sec = (q.timestamp - q.timestamp.iloc[0]).dt.total_seconds().values
vol_r = None
vol = float(np.trapezoid(q.discharge_cms.values, sec))
vol_r = round(vol, -2)
ip = q.discharge_cms.idxmax(); peak_t, peak_q = q.loc[ip, "timestamp"], q.loc[ip, "discharge_cms"]
ongoing = rr.date_time.max() >= r.date_time.max() - pd.Timedelta(hours=3)
dayfmt = lambda t: f"{DAYS[t.weekday()]} {t:%d/%m}"
x0, x1 = start.normalize(), end.normalize() + pd.Timedelta(days=1)
print(f"rain {total_mm:.1f} mm, volume {vol_r:,.0f} m3, peak {peak_q:.3f} m3/s at {peak_t}, window {start} - {end}")


def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
    ax.tick_params(colors=INK, labelsize=12)

def bands(ax):
    """Alternate light bands per day, so days are easy to tell apart."""
    for i, dd in enumerate(pd.date_range(x0, x1 - pd.Timedelta(days=1))):
        if i % 2 == 0: ax.axvspan(dd, dd + pd.Timedelta(days=1), color=BAND, zorder=0, lw=0)
    ax.set_xlim(x0, x1)

def day_axis(ax):
    """Day name centred inside each day (no tick marks)."""
    days = list(pd.date_range(x0, x1 - pd.Timedelta(days=1)))
    ax.set_xticks([dd + pd.Timedelta(hours=12) for dd in days])
    ax.set_xticklabels([H(dayfmt(dd)) for dd in days], fontsize=12)
    ax.tick_params(axis="x", length=0)

def q_axis(ax, top):
    ax.set_ylim(0, top); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}"))

def peak_note(ax, dy=0.0):
    ax.annotate(H(f"שיא: {peak_q:.2f} {Q_UNIT}") + "\n" + H(f"{dayfmt(peak_t)} בשעה {peak_t:%H:%M}"),
                xy=(peak_t, peak_q), xytext=(peak_t + pd.Timedelta(hours=20), peak_q * (0.9 + dy)),
                fontsize=13, color=INK, fontweight="bold", va="center",
                arrowprops=dict(arrowstyle="->", color=INK, lw=1.6))

def zoom_panel(ins, label=True):
    """Flow after the peak on its own scale (small next to the peak)."""
    t0 = peak_t + pd.Timedelta(hours=18)
    z = q[q.timestamp >= t0]
    ins.fill_between(z.timestamp, z.discharge_cms, color=BLUE, alpha=.35, lw=0, zorder=3)
    ins.plot(z.timestamp, z.discharge_cms, color=BLUE, lw=1.8, zorder=4)
    ins.set_ylim(0, np.ceil(z.discharge_cms.max() * 10) / 10 + 0.05); ins.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}"))

def headline(fig, y=0.965):
    fig.text(0.5, y, H(f"{total_mm:.0f} מ\"מ גשם בשבוע – והנחל הגיע לשיא של {peak_q:.1f} {Q_UNIT}"),
             ha="center", fontsize=20, fontweight="bold", color=INK)
    fig.text(0.5, y - 0.045, H("נתוני גשם: גבעת רם | נתוני זרימה: עמק הצבאים" + (" | האירוע עדיין נמשך" if ongoing else "")),
             ha="center", fontsize=12, color=GREY)

def hourly_bars(ax, color):
    ax.bar(hourly.index + pd.Timedelta(minutes=30), hourly.values, width=pd.Timedelta(minutes=55), color=color, zorder=3)

# ---- A: rain, flow, flow zoom
fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(10, 11), sharex=True, gridspec_kw={"height_ratios": [1, 1.3, 1], "hspace": 0.28})
fig.subplots_adjust(top=0.85, left=0.1, right=0.96, bottom=0.06)
for a in (a1, a2, a3): style(a); bands(a)
hourly_bars(a1, "#4a90c2")
a1.set_ylabel(H("גשם בשעה (מ\"מ)"), fontsize=13, color=INK)
a1.set_title(H(f"1. כמה ירד גשם  –  סה\"כ {total_mm:.0f} מ\"מ"), loc="right", fontsize=15, color=INK, fontweight="bold")
a2.fill_between(q.timestamp, q.discharge_cms, color=BLUE, alpha=.35, zorder=3); a2.plot(q.timestamp, q.discharge_cms, color=BLUE, lw=2, zorder=4)
a2.set_ylabel(H(f"זרימה ({Q_UNIT})"), fontsize=13, color=INK)
a2.set_title(H(f"2. כמה מים זרמו בנחל  –  סה\"כ {vol_r:,.0f} מ\"ק"), loc="right", fontsize=15, color=INK, fontweight="bold")
q_axis(a2, 2.6); peak_note(a2)
zoom_panel(a3); a3.set_ylabel(H(f"זרימה ({Q_UNIT})"), fontsize=13, color=INK)
a3.set_title(H("3. אותו גרף בתקריב – בלי השיא, כדי לראות את שאר האירוע"), loc="right", fontsize=15, color=INK, fontweight="bold")
day_axis(a3)
headline(fig); fig.savefig("reports/public_A_three_panels.png", dpi=170); plt.close(fig)

# ---- B: big numbers + one chart, axis cut below the peak
CUT = 0.6
fig = plt.figure(figsize=(10, 7.5))
ax = fig.add_axes([0.1, 0.09, 0.86, 0.60]); style(ax); bands(ax)
ax.fill_between(q.timestamp, q.discharge_cms, color=BLUE, alpha=.4, zorder=3)
ax.plot(q.timestamp, q.discharge_cms, color=BLUE, lw=2.2, zorder=4, clip_on=True)
ax.set_ylim(0, CUT); ax.set_ylabel(H(f"זרימה בנחל ({Q_UNIT})"), fontsize=13, color=INK); day_axis(ax)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}"))
ax.annotate(H(f"השיא: {peak_q:.2f} {Q_UNIT}") + "\n" + H(f"{dayfmt(peak_t)} בשעה {peak_t:%H:%M}") + "\n" + H("(גבוה מהגרף – הציר נחתך)"),
            xy=(peak_t, CUT), xytext=(peak_t + pd.Timedelta(hours=22), CUT * 0.80), fontsize=13, color=INK, fontweight="bold", va="center",
            arrowprops=dict(arrowstyle="-|>", color=INK, lw=2))
axr = ax.twinx(); axr.bar(hourly.index + pd.Timedelta(minutes=30), hourly.values, width=pd.Timedelta(minutes=55), color=DARK, alpha=.6, zorder=2)
axr.set_ylim(hourly.max() * 4.5, 0); axr.set_yticks([]); axr.spines[:].set_visible(False)
fig.text(0.96, 0.725, H("עמודות כהות למעלה: גשם"), fontsize=12, color=DARK, ha="right")
fig.text(0.04, 0.725, H("אזור כחול: מים בנחל"), fontsize=12, color=BLUE, ha="left")
for x, big, small in [(0.84, f"{total_mm:.0f}", "מ\"מ גשם"), (0.5, f"{peak_q:.2f}", f"{Q_UNIT} – שיא הזרימה"), (0.16, f"{vol_r:,.0f}", "מ\"ק מים זרמו בנחל")]:
    fig.text(x, 0.855, big, ha="center", fontsize=36, fontweight="bold", color=BLUE)
    fig.text(x, 0.80, H(small), ha="center", fontsize=14, color=INK)
fig.text(0.5, 0.96, H("אירוע הגשם האחרון בעמק הצבאים" + (" (עדיין נמשך)" if ongoing else "")), ha="center", fontsize=20, fontweight="bold", color=INK)
fig.savefig("reports/public_B_big_numbers.png", dpi=170); plt.close(fig)

# ---- C: cumulative rain vs flow + daily table
fig = plt.figure(figsize=(10, 8.5))
ax = fig.add_axes([0.1, 0.40, 0.78, 0.43]); style(ax); bands(ax)
ax.fill_between(rr.date_time, rr.cum, color=DARK, alpha=.2, step="post", zorder=2)
ax.plot(rr.date_time, rr.cum, color=DARK, lw=2.5, zorder=3)
ax.set_ylabel(H("גשם מצטבר (מ\"מ)"), fontsize=13, color=DARK); ax.set_ylim(0, total_mm * 1.12); day_axis(ax)
ax2 = ax.twinx(); ax2.plot(q.timestamp, q.discharge_cms, color=BLUE, lw=2.2, zorder=5)
ax2.fill_between(q.timestamp, q.discharge_cms, color=BLUE, alpha=.25, zorder=4)
ax2.set_ylabel(H(f"זרימה בנחל ({Q_UNIT})"), fontsize=13, color=BLUE); q_axis(ax2, 2.6)
ax2.spines[["top"]].set_visible(False); ax2.tick_params(colors=BLUE, labelsize=12)
ax.text(0.02, 0.96, H("קו כהה: כמה גשם הצטבר עד עכשיו"), transform=ax.transAxes, color=DARK, fontsize=13, va="top")
ax.text(0.02, 0.88, H("קו כחול: כמה מים זורמים בנחל"), transform=ax.transAxes, color=BLUE, fontsize=13, va="top")
ax2.annotate(H(f"שיא: {peak_q:.2f} {Q_UNIT}"), xy=(peak_t, peak_q), xytext=(peak_t + pd.Timedelta(hours=20), peak_q * 0.8),
             fontsize=13, color=BLUE, fontweight="bold", arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.5))
headline(fig)
days = list(pd.date_range(start.normalize(), end.normalize()))
n = len(days); w = 0.86 / n
fig.text(0.97, 0.325, H("לפי יום:"), ha="right", fontsize=13, color=GREY, fontweight="bold")
for i, dd in enumerate(days):
    m = rr[rr.date_time.dt.normalize() == dd].mm.sum(); mq = q[q.timestamp.dt.normalize() == dd].discharge_cms.max()
    x = 0.95 - w * (i + 0.5)
    if i % 2 == 0: fig.patches.append(plt.Rectangle((x - w / 2, 0.01), w, 0.29, transform=fig.transFigure, color=BAND, zorder=0))
    fig.text(x, 0.255, H(DAYS[dd.weekday()]) + f"\n{dd:%d/%m}", ha="center", fontsize=11, color=GREY, fontweight="bold")
    fig.text(x, 0.17, f"{m:.0f}", ha="center", fontsize=24, fontweight="bold", color=DARK)
    fig.text(x, 0.13, H("מ\"מ גשם"), ha="center", fontsize=10, color=GREY)
    fig.text(x, 0.075, f"{mq:.2f}" if np.isfinite(mq) else "–", ha="center", fontsize=24, fontweight="bold", color=BLUE)
    fig.text(x, 0.035, H(f"שיא {Q_UNIT}"), ha="center", fontsize=10, color=GREY)
fig.savefig("reports/public_C_daily_story.png", dpi=170); plt.close(fig)
