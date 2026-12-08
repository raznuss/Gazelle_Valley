"""Three plain-language hydrograph designs for non-hydrologists (Hebrew), latest event."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
import numpy as np, pandas as pd
from matplotlib.ticker import FuncFormatter
from bidi.algorithm import get_display
from gazelle_valley import config as cfg
from gazelle_valley.discharge import load_discharge

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = lambda s: get_display(s)
BLUE, RAIN, INK, GREY = "#1f77b4", "#5b9bd5", "#1b2a3a", "#8a96a3"
DAYS = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]

d = load_discharge(cfg.DISCHARGE_RAW_CSV)
r = pd.read_csv(cfg.RAM_PROC_CSV); r["date_time"] = pd.to_datetime(r["date_time"])
ev = pd.read_csv(cfg.FLOW_RAIN_CSV).iloc[2:]
start = pd.to_datetime(ev.iloc[-1]["rain"])
end = min(r.date_time.max(), d.timestamp.max() + pd.Timedelta(hours=1))
q = d[(d.timestamp >= start) & (d.timestamp <= end)].copy()
q["ls"] = q.discharge_cms * 1000
rr = r[(r.date_time >= start) & (r.date_time <= end)].copy()
rr["mm"] = rr.rain_intens_10min_mm_hr / 6
rr["cum"] = rr.mm.cumsum()
total_mm = rr.mm.sum()
sec = (q.timestamp - q.timestamp.iloc[0]).dt.total_seconds().values
vol = float(np.trapezoid(q.discharge_cms.values, sec))
ip = q.discharge_cms.idxmax(); peak_t, peak_q = q.loc[ip, "timestamp"], q.loc[ip, "discharge_cms"]
pools = vol / 2500
ongoing = rr.date_time.max() >= r.date_time.max() - pd.Timedelta(hours=3)
dayfmt = lambda t: f"{DAYS[t.weekday()]} {t:%d/%m}"
print(f"rain {total_mm:.1f} mm, volume {vol:,.0f} m3, peak {peak_q*1000:,.0f} L/s at {peak_t}, window {start} - {end}")

def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GREY); ax.spines["bottom"].set_color(GREY)
    ax.tick_params(colors=INK, labelsize=11)

def day_axis(ax):
    ax.xaxis.set_major_locator(mdates.DayLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: H(dayfmt(mdates.num2date(x)))))

def peak_note(ax, y_off=0.12, ytext=None):
    ax.annotate(H(f"שיא: {peak_q*1000:,.0f} ליטר בשנייה") + "\n" + H(f"{dayfmt(peak_t)} בשעה {peak_t:%H:%M}") .replace("  ", " "),
                xy=(peak_t, q.ls.max()), xytext=(peak_t + pd.Timedelta(hours=14), ytext or q.ls.max() * 0.92),
                fontsize=12, color=INK, fontweight="bold", va="center",
                arrowprops=dict(arrowstyle="->", color=INK, lw=1.5))

def headline(fig, y=0.965):
    fig.text(0.5, y, H(f"{total_mm:.0f} מ\"מ גשם בכמה ימים – והנחל הגיע ל-{peak_q*1000:,.0f} ליטר בשנייה"),
             ha="center", fontsize=19, fontweight="bold", color=INK)
    sub = H("נתוני גשם: גבעת רם | נתוני זרימה: עמק הצבאים" + (" | האירוע עדיין נמשך" if ongoing else ""))
    fig.text(0.5, y - 0.045, sub, ha="center", fontsize=12, color=GREY)

# ---- A: two stacked panels
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 9), sharex=True, gridspec_kw={"height_ratios": [1, 1.5], "hspace": 0.12})
fig.subplots_adjust(top=0.84, left=0.1, right=0.96, bottom=0.08)
a1.bar(rr.date_time, rr.mm, width=pd.Timedelta(minutes=10), color=RAIN)
a1.set_ylabel(H("גשם (מ\"מ ב-10 דקות)"), color=INK, fontsize=12); a1.set_title(H("כמה ירד גשם"), loc="right", fontsize=14, color=INK, fontweight="bold")
a2.fill_between(q.timestamp, q.ls, color=BLUE, alpha=.35); a2.plot(q.timestamp, q.ls, color=BLUE, lw=2)
a2.set_ylabel(H("זרימה בנחל (ליטר בשנייה)"), color=INK, fontsize=12); a2.set_title(H("כמה מים זרמו בנחל"), loc="right", fontsize=14, color=INK, fontweight="bold")
a2.set_ylim(0, q.ls.max() * 1.15); a2.yaxis.set_major_formatter(lambda v, p: f"{v:,.0f}")
peak_note(a2); day_axis(a2)
for a in (a1, a2): style(a)
headline(fig)
fig.savefig("reports/public_A_two_panels.png", dpi=170); plt.close(fig)

# ---- B: one panel, rain hanging from the top, big numbers on the side
fig = plt.figure(figsize=(10, 7))
ax = fig.add_axes([0.1, 0.1, 0.86, 0.62]); style(ax)
ax.fill_between(q.timestamp, q.ls, color=BLUE, alpha=.4); ax.plot(q.timestamp, q.ls, color=BLUE, lw=2.2)
ax.set_ylim(0, q.ls.max() * 1.1); ax.yaxis.set_major_formatter(lambda v, p: f"{v:,.0f}")
ax.set_ylabel(H("זרימה בנחל (ליטר בשנייה)"), fontsize=12, color=INK); day_axis(ax); peak_note(ax)
axr = ax.twinx(); axr.bar(rr.date_time, rr.mm, width=pd.Timedelta(minutes=10), color="#2c3e50", alpha=.55)
axr.set_ylim(rr.mm.max() * 4, 0); axr.set_yticks([]); axr.spines[:].set_visible(False)
ax.text(0.01, 0.97, H("עמודות כהות = גשם (יורד מלמעלה)"), transform=ax.transAxes, fontsize=11, color="#2c3e50", va="top")
ax.text(0.01, 0.62, H("אזור כחול = מים בנחל"), transform=ax.transAxes, fontsize=11, color=BLUE, va="top")
for x, big, small in [(0.84, f"{total_mm:.0f}", "מ\"מ גשם"), (0.5, f"{peak_q*1000:,.0f}", "ליטר בשנייה בשיא"), (0.16, f"{vol/1000:,.1f}K".replace("K", " אלף"), "מ\"ק מים זרמו")]:
    fig.text(x, 0.87, big if "אלף" not in big else H(big), ha="center", fontsize=34, fontweight="bold", color=BLUE)
    fig.text(x, 0.815, H(small), ha="center", fontsize=13, color=INK)
fig.text(0.5, 0.965, H("אירוע הגשם האחרון בעמק הצבאים" + (" (עדיין נמשך)" if ongoing else "")), ha="center", fontsize=19, fontweight="bold", color=INK)
fig.savefig("reports/public_B_big_numbers.png", dpi=170); plt.close(fig)

# ---- C: story - cumulative rain vs water in the stream, with daily table
fig = plt.figure(figsize=(10, 8))
ax = fig.add_axes([0.1, 0.4, 0.78, 0.43]); style(ax)
ax.fill_between(rr.date_time, rr.cum, color="#2c3e50", alpha=.25, step="post"); ax.plot(rr.date_time, rr.cum, color="#2c3e50", lw=2.5)
ax.set_ylabel(H("גשם מצטבר (מ\"מ)"), fontsize=12, color="#2c3e50"); ax.set_ylim(0, total_mm * 1.1); day_axis(ax)
ax2 = ax.twinx(); ax2.plot(q.timestamp, q.ls, color=BLUE, lw=2.5); ax2.fill_between(q.timestamp, q.ls, color=BLUE, alpha=.15)
ax2.set_ylabel(H("זרימה בנחל (ליטר בשנייה)"), fontsize=12, color=BLUE); ax2.set_ylim(0, q.ls.max() * 1.2); ax2.spines[["top"]].set_visible(False)
ax2.yaxis.set_major_formatter(lambda v, p: f"{v:,.0f}"); ax2.tick_params(colors=BLUE)
ax.text(0.02, 0.93, H("הקו הכהה: כמה גשם הצטבר עד עכשיו"), transform=ax.transAxes, color="#2c3e50", fontsize=12, va="top")
ax.text(0.30, 0.50, H("הקו הכחול: כמה מים זורמים בנחל"), transform=ax.transAxes, color=BLUE, fontsize=12, va="top", ha="left")
headline(fig)
# daily table
days = pd.date_range(start.normalize(), end.normalize())
rows = []
for dd in days:
    m = rr[rr.date_time.dt.normalize() == dd].mm.sum(); mq = q[q.timestamp.dt.normalize() == dd].ls.max()
    rows.append((dd, m, mq))
n = len(rows); w = 0.86 / n
for i, (dd, m, mq) in enumerate(rows):
    x = 0.96 - w * (i + 0.5) - 0.0
    fig.text(x, 0.29, H(DAYS[dd.weekday()]) + f"\n{dd:%d/%m}", ha="center", fontsize=11, color=GREY, fontweight="bold")
    fig.text(x, 0.19, f"{m:.0f}", ha="center", fontsize=22, fontweight="bold", color="#2c3e50")
    fig.text(x, 0.145, H("מ\"מ גשם"), ha="center", fontsize=10, color=GREY)
    fig.text(x, 0.075, f"{mq:,.0f}" if np.isfinite(mq) else "–", ha="center", fontsize=22, fontweight="bold", color=BLUE)
    fig.text(x, 0.03, H("שיא ליטר/שנ'"), ha="center", fontsize=10, color=GREY)
fig.savefig("reports/public_C_daily_story.png", dpi=170); plt.close(fig)
