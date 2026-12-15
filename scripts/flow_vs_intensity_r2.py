"""
Within-event correlation between flow and rain intensity, for different durations (Givat Ram rain).
For every event: flow Q(t) (10-min mean) against the rain intensity averaged over the last D minutes (trailing window),
over the event window = rain event start .. rain event end + 6 h. r^2 (Pearson) per event and per duration D.
Graph: median over events (line) and the inter-quartile range (band); x = duration (log axis), y = r^2.
Events with a volume coefficient above 100 % (2024-01-02, not rain-driven) and events with fewer than 12 samples are left out.
Output: reports/flow_vs_intensity_r2.png
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from bidi.algorithm import get_display
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from gazelle_valley import config as cfg
from gazelle_valley.discharge import load_discharge

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
BLUE, INK, GREY = "#1f77b4", "#1b2a3a", "#7b8794"
DUR = [10, 20, 30, 60, 120, 240, 360, 720, 1440]
TAIL = pd.Timedelta(hours=6)

e = pd.read_csv(cfg.FLOW_RAIN_CSV).iloc[2:]
ev = pd.DataFrame({"a": pd.to_datetime(e.iloc[:, 5]), "b": pd.to_datetime(e.iloc[:, 6]),
                   "c": pd.to_numeric(e.iloc[:, 67])}).dropna()
ev = ev[ev.c <= 1].reset_index(drop=True)

q = load_discharge(cfg.DISCHARGE_RAW_CSV).set_index("timestamp").discharge_cms.resample("10min").mean()
r = pd.read_csv(cfg.RAM_PROC_CSV); r["date_time"] = pd.to_datetime(r["date_time"])
r = r.set_index("date_time").rain_intens_10min_mm_hr.resample("10min").mean()

rows, skipped = [], 0
for _, x in ev.iterrows():
    w = slice(x.a, x.b + TAIL)
    qq = q[w]
    out = []
    for D in DUR:
        i = r.rolling(D // 10, min_periods=1).mean()[w]
        m = pd.concat([qq, i], axis=1, keys=["q", "i"]).dropna()
        out.append(np.corrcoef(m.q, m.i)[0, 1] ** 2 if len(m) >= 12 and m.q.std() > 0 and m.i.std() > 0 else np.nan)
    if np.isnan(out).all(): skipped += 1; continue
    rows.append(out)
R = pd.DataFrame(rows, columns=DUR)
print(f"{len(R)} events used, {skipped} skipped")
print("median r2 :", R.median().round(2).to_dict())
print("mean r2   :", R.mean().round(2).to_dict())
print("25-75 %   :", R.quantile(.25).round(2).to_dict(), R.quantile(.75).round(2).to_dict())

fig, ax = plt.subplots(figsize=(10, 6.5))
fig.subplots_adjust(top=0.84, left=0.1, right=0.97, bottom=0.13)
fig.suptitle(H("הקשר בין הספיקה לעוצמת הגשם, לפי משך"), fontsize=21, fontweight="bold", color=INK, y=0.97)
fig.text(0.5, 0.895, H(f"נתוני גשם: גבעת רם | r² בתוך כל אירוע | {len(R)} אירועים"), ha="center", fontsize=12, color=GREY)
for s in ("top", "right"): ax.spines[s].set_visible(False)
for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
ax.grid(color="#d5dbe1", lw=0.8, zorder=0); ax.set_axisbelow(True); ax.tick_params(colors=INK, labelsize=12)
x = np.array(DUR)
q1, med, q3 = R.quantile(.25).values, R.median().values, R.quantile(.75).values
ax.fill_between(x, q1, q3, color=BLUE, alpha=0.35, lw=0, zorder=2)
ax.plot(x, med, color="#0b1f6b", lw=2.5, zorder=4)
ax.set_xscale("log"); ax.minorticks_off()
ax.set_xticks(DUR); ax.set_xticklabels([str(n) for n in DUR], fontsize=12)
ax.set_xlim(10, 1440); ax.set_ylim(0, 1)
ax.set_xlabel(H("משך (דקות)"), fontsize=13, color=INK)
ax.set_ylabel("r²", fontsize=15, color=INK)
ax.legend(handles=[Line2D([], [], color="#0b1f6b", lw=2.5, label=H("חציון")),
                   Patch(facecolor=BLUE, alpha=0.35, label=H("טווח בין־רבעוני (IQR)"))], loc="upper right", frameon=False, fontsize=12)
fig.savefig("reports/flow_vs_intensity_r2.png", dpi=150)
plt.close(fig)
print("saved reports/flow_vs_intensity_r2.png")
