"""
Public hydrograph, version 2 (Hebrew, for non-hydrologists).
Story: it is the INTENSITY of the rain, not the total amount, that makes the flow peak.
Units: mm, mm/h, m3/s, m3. Nothing is cut: every axis shows the full range.
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
import numpy as np, pandas as pd
from matplotlib.ticker import FuncFormatter
from bidi.algorithm import get_display
from gazelle_valley import config as cfg
from gazelle_valley.discharge import load_discharge

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
BLUE, DARK, INK, GREY, BAND, HOT = "#1f77b4", "#2c3e50", "#1b2a3a", "#7b8794", "#f3f6f9", "#e8710a"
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
hourly = rr.set_index("date_time").mm.resample("1h").sum()           # mm in each clock hour = mm/h
total_mm = rr.mm.sum()
sec = (q.timestamp - q.timestamp.iloc[0]).dt.total_seconds().values
vol = round(float(np.trapezoid(q.discharge_cms.values, sec)), -2)
ip = q.discharge_cms.idxmax(); peak_t, peak_q = q.loc[ip, "timestamp"], q.loc[ip, "discharge_cms"]
ongoing = rr.date_time.max() >= r.date_time.max() - pd.Timedelta(hours=3)

# the burst: the clock hour with the most rain
burst0 = hourly.idxmax(); burst1 = burst0 + pd.Timedelta(hours=1); burst_mm = hourly.max()
# daily summaries (skip days with no rain)
days = [dd for dd in pd.date_range(start.normalize(), end.normalize())
        if rr[rr.date_time.dt.normalize() == dd].mm.sum() > 0]
day_total = [rr[rr.date_time.dt.normalize() == dd].mm.sum() for dd in days]
day_int = [hourly[hourly.index.normalize() == dd].max() for dd in days]
day_peak = [q[q.timestamp.dt.normalize() == dd].discharge_cms.max() for dd in days]
second_peak = max(p for dd, p in zip(days, day_peak) if dd != peak_t.normalize())
ratio = peak_q / second_peak
x0, x1 = start.normalize(), end.normalize() + pd.Timedelta(days=1)
dayfmt = lambda t: f"{DAYS[t.weekday()]} {t:%d/%m}"
print(f"rain {total_mm:.1f} mm; burst {burst_mm:.1f} mm in 1 h from {burst0}; peak {peak_q:.3f} m3/s at {peak_t}; "
      f"next peak {second_peak:.3f}; ratio {ratio:.1f}; volume {vol:,.0f} m3")


# ---------------------------------------------------------------- helpers
def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
    ax.tick_params(colors=INK, labelsize=11)

def section(ax, text):
    ax.set_title(H(text), loc="right", fontsize=15, color=INK, fontweight="bold", pad=10)

def day_axis(ax):
    dl = list(pd.date_range(x0, x1 - pd.Timedelta(days=1)))
    for i, dd in enumerate(dl):
        if i % 2 == 0: ax.axvspan(dd, dd + pd.Timedelta(days=1), color=BAND, zorder=0, lw=0)
    ax.set_xlim(x0, x1)
    ax.set_xticks([dd + pd.Timedelta(hours=12) for dd in dl])
    ax.set_xticklabels([H(dayfmt(dd)) for dd in dl], fontsize=11)
    ax.tick_params(axis="x", length=0)

def plain(v, p): return f"{v:g}"


# ---------------------------------------------------------------- figure
fig = plt.figure(figsize=(10, 16))
fig.text(0.5, 0.972, H("מה יצר את שיא הזרימה? עוצמת הגשם, לא כמותו"), ha="center", fontsize=24, fontweight="bold", color=INK)
fig.text(0.5, 0.945, H(f"שעה אחת של גשם חזק גרמה לשיא זרימה גבוה פי {ratio:.1f} מכל שיא אחר באירוע"),
         ha="center", fontsize=14, color=DARK)
fig.text(0.5, 0.923, H("אירוע הגשם האחרון בעמק הצבאים | נתוני גשם: גבעת רם | נתוני זרימה: עמק הצבאים"
                       + (" | האירוע עדיין נמשך" if ongoing else "")), ha="center", fontsize=11, color=GREY)

tiles = [(0.84, f"{burst_mm:.1f}","מ\"מ גשם בשעה אחת", HOT),
         (0.50, f"{peak_q:.2f}", f"{Q} – שיא הזרימה", HOT),
         (0.16, f"{total_mm:.0f}", "מ\"מ גשם בכל האירוע עד כה", BLUE)]
for x, big, small, col in tiles:
    fig.text(x, 0.862, big, ha="center", fontsize=40, fontweight="bold", color=col)
    fig.text(x, 0.838, H(small), ha="center", fontsize=12.5, color=INK)

gs = fig.add_gridspec(6, 3, left=0.1, right=0.96, top=0.79, bottom=0.045,
                      height_ratios=[0.75, 1.15, 0.7, 0.95, 0.45, 1.0], hspace=0.62, wspace=0.28)

# ---- 1. the week: rain intensity and flow, same time axis
a1 = fig.add_subplot(gs[0, :]); a2 = fig.add_subplot(gs[1, :], sharex=a1)
for a in (a1, a2): style(a); day_axis(a)
cols = [HOT if (t >= burst0 and t < burst1) else "#6aa7d6" for t in hourly.index]
a1.bar(hourly.index + pd.Timedelta(minutes=30), hourly.values, width=pd.Timedelta(minutes=55), color=cols, zorder=3)
a1.set_ylabel(H("עוצמת הגשם (מ\"מ בשעה)"), fontsize=12, color=INK)
section(a1, "1. עוצמת הגשם לאורך האירוע")
a1.annotate(H(f"{burst_mm:.1f} מ\"מ בשעה אחת") + "\n" + H(f"{dayfmt(burst0)}, בין השעות {burst0:%H:%M} ל-{burst1:%H:%M}"),
            xy=(burst0 + pd.Timedelta(minutes=30), burst_mm), xytext=(burst0 + pd.Timedelta(hours=30), burst_mm * 0.9),
            fontsize=12, color=HOT, fontweight="bold", va="center", arrowprops=dict(arrowstyle="->", color=HOT, lw=1.6))
a1.tick_params(labelbottom=False)
a2.fill_between(q.timestamp, q.discharge_cms, color=BLUE, alpha=.35, zorder=3)
a2.plot(q.timestamp, q.discharge_cms, color=BLUE, lw=2, zorder=4)
a2.set_ylim(0, 2.6); a2.yaxis.set_major_formatter(FuncFormatter(plain))
a2.set_ylabel(H(f"הזרימה בנחל ({Q})"), fontsize=12, color=INK)
section(a2, "2. הזרימה בנחל באותו זמן")
a2.annotate(H(f"שיא: {peak_q:.2f} {Q}"), xy=(peak_t, peak_q), xytext=(peak_t + pd.Timedelta(hours=26), peak_q * 0.88),
            fontsize=12, color=HOT, fontweight="bold", va="center", arrowprops=dict(arrowstyle="->", color=HOT, lw=1.6))
for a in (a1, a2): a.axvspan(burst0, burst1, color=HOT, alpha=.22, zorder=1, lw=0)

# ---- 2. the morning of the peak, zoomed in TIME (axes are not cut)
z0, z1 = peak_t.normalize() + pd.Timedelta(hours=6), peak_t.normalize() + pd.Timedelta(hours=11)
b1 = fig.add_subplot(gs[2, :]); b2 = fig.add_subplot(gs[3, :], sharex=b1)
for a in (b1, b2): style(a)
zr = rr[(rr.date_time >= z0) & (rr.date_time <= z1)]; zq = q[(q.timestamp >= z0) & (q.timestamp <= z1)]
zc = [HOT if x >= 20 else "#6aa7d6" for x in zr.rain_intens_10min_mm_hr]
b1.bar(zr.date_time, zr.rain_intens_10min_mm_hr, width=pd.Timedelta(minutes=9), color=zc, zorder=3)
b1.set_ylabel(H("עוצמת הגשם (מ\"מ בשעה)"), fontsize=12, color=INK); b1.tick_params(labelbottom=False)
section(b1, "3. הבוקר של השיא, בהגדלה: הנחל מגיב תוך דקות")
b1.annotate(H(f"{zr.mm.max():.1f} מ\"מ ב-10 דקות") + "\n" + H(f"(עוצמה של {zr.rain_intens_10min_mm_hr.max():.0f} מ\"מ בשעה)"),
            xy=(zr.loc[zr.rain_intens_10min_mm_hr.idxmax(), "date_time"], zr.rain_intens_10min_mm_hr.max()),
            xytext=(z0 + pd.Timedelta(minutes=20), zr.rain_intens_10min_mm_hr.max() * 0.85), fontsize=12, color=HOT, fontweight="bold",
            va="center", arrowprops=dict(arrowstyle="->", color=HOT, lw=1.6))
b2.fill_between(zq.timestamp, zq.discharge_cms, color=BLUE, alpha=.35, zorder=3)
b2.plot(zq.timestamp, zq.discharge_cms, color=BLUE, lw=2.2, zorder=4)
b2.set_ylim(0, 2.6); b2.yaxis.set_major_formatter(FuncFormatter(plain))
b2.set_ylabel(H(f"הזרימה בנחל ({Q})"), fontsize=12, color=INK)
b2.annotate(H(f"שיא הזרימה {peak_t:%H:%M}"), xy=(peak_t, peak_q), xytext=(peak_t + pd.Timedelta(minutes=70), peak_q * 0.8),
            fontsize=12, color=HOT, fontweight="bold", va="center", arrowprops=dict(arrowstyle="->", color=HOT, lw=1.6))
b2.set_xlim(z0, z1); b2.xaxis.set_major_locator(mdates.HourLocator()); b2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
for a in (b1, b2): a.axvspan(burst0, burst1, color=HOT, alpha=.15, zorder=1, lw=0)

# ---- 3. day by day: the total does not explain the peak, the intensity does
labels = [f"{dd:%d/%m}" for dd in days]
panels = [(gs[5, 2], day_total, "כמות הגשם ביום", "מ\"מ"),
          (gs[5, 1], day_int, "עוצמת הגשם המרבית", "מ\"מ בשעה"),
          (gs[5, 0], day_peak, "שיא הזרימה ביום", Q)]
for k, (spec, vals, ttl, unit) in enumerate(panels):
    ax = fig.add_subplot(spec); style(ax)
    best = int(np.argmax(vals)) if k > 0 else None
    col = [HOT if i == int(np.argmax(day_peak)) else "#9fb4c7" for i in range(len(vals))]
    ax.bar(range(len(vals)), vals, color=col, zorder=3)
    ax.set_xticks(range(len(vals))); ax.set_xticklabels(labels, rotation=90, fontsize=9)
    ax.set_title(H(ttl) + "\n" + H(f"({unit})"), fontsize=12, color=INK, fontweight="bold", pad=6)
    ax.yaxis.set_major_formatter(FuncFormatter(plain)); ax.tick_params(axis="y", labelsize=10)
    ax.set_ylim(0, max(vals) * 1.15)
sp = fig.add_subplot(gs[4, :]); sp.axis("off")
sp.text(1, 0.75, H("4. יום אחרי יום: הכמות לא מסבירה את השיא, העוצמה כן"), ha="right", va="center", fontsize=15, color=INK, fontweight="bold", transform=sp.transAxes)
sp.text(1, 0.15, H("02/12 (בכתום) לא היה היום הגשום ביותר, אבל היה היום עם הגשם החזק ביותר – ועם הזרימה הגבוהה ביותר"),
        ha="right", va="center", fontsize=11, color=DARK, transform=sp.transAxes)

fig.savefig("reports/public_final.png", dpi=170)
plt.close(fig)
