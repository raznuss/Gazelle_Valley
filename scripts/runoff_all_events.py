"""
Runoff coefficient of all flow events (Givat Ram rain, catchment 1.1 km2), from flow_rain_events.csv.
Left : runoff depth vs rain depth (linear), lines of constant runoff coefficient.
Right: runoff coefficient of each event in time order, linear axis 0-100 %.
The latest event is shown three ways: whole event, without the intense downpour, and the downpour alone.
Events with a coefficient above 100 % are physically impossible (rain not measured / not representative);
they are listed in a note, not plotted.
Output: reports/runoff_all_events.png
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
from bidi.algorithm import get_display
from gazelle_valley import config as cfg
from gazelle_valley.discharge import load_discharge

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
BLUE, INK, GREY, HOT, HOT2, HOT3 = "#1f77b4", "#1b2a3a", "#7b8794", "#e8710a", "#b5470a", "#f2a65a"
AREA = cfg.CATCHMENT_AREA_KM2 * 1e6          # m2

# ---------------------------------------------------------------- all events (project table, Givat Ram rain)
e = pd.read_csv(cfg.FLOW_RAIN_CSV).iloc[2:]
ev = pd.DataFrame({"t": pd.to_datetime(e["discharge.3"]), "vol": pd.to_numeric(e["discharge.2"]),
                   "rain": pd.to_numeric(e.iloc[:, 45]), "runoff": pd.to_numeric(e.iloc[:, 64]),
                   "c": pd.to_numeric(e.iloc[:, 67])}).dropna().sort_values("t").reset_index(drop=True)
bad = ev[ev.c > 1]; ev_ok = ev[ev.c <= 1]
last = ev.iloc[-1]; others = ev_ok.iloc[:-1]
med = ev_ok.c.median()

# ---------------------------------------------------------------- latest event: with / without the intense downpour
d = load_discharge(cfg.DISCHARGE_RAW_CSV)
r = pd.read_csv(cfg.RAM_PROC_CSV); r["date_time"] = pd.to_datetime(r["date_time"]); r["mm"] = r.rain_intens_10min_mm_hr / 6
rain_a, rain_b = pd.Timestamp("2026-12-02 08:00"), pd.Timestamp("2026-12-02 08:50")      # the strongest hour (10-min values 08:00..08:50)
flow_a, flow_b = pd.Timestamp("2026-12-02 08:00"), pd.Timestamp("2026-12-02 10:00")      # its flow response (until the flow is low again)
q = d[(d.timestamp >= flow_a) & (d.timestamp <= flow_b)]
burst_vol = float((q.discharge_cms.values[1:] * np.diff(q.timestamp.values).astype("timedelta64[s]").astype(float)).sum())
burst_mm = float(r[(r.date_time >= rain_a) & (r.date_time <= rain_b)].mm.sum())
parts = {                                              # name: (rain mm, runoff mm)
    "whole": (last.rain, last.runoff),
    "without": (last.rain - burst_mm, (last.vol - burst_vol) / AREA * 1000),
    "burst": (burst_mm, burst_vol / AREA * 1000),
}
for k, (m, ro) in parts.items(): print(f"latest event, {k}: rain {m:.1f} mm, runoff {ro:.2f} mm, coefficient {ro / m:.3f}")
print(f"{len(ev)} events, {len(bad)} above 100%: {[f'{t:%Y-%m-%d}' for t in bad.t]}; median {med:.3f}")


def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#b8c1cc")
    ax.tick_params(colors=INK, labelsize=11)
    ax.grid(color="#d5dbe1", lw=0.8, zorder=0); ax.set_axisbelow(True)

STY = {"whole": (HOT, "o", 130, "כל האירוע האחרון"), "without": (HOT2, "D", 90, "האירוע האחרון בלי השעה החזקה"),
       "burst": (HOT3, "^", 110, "השעה החזקה בלבד")}
legend = [Line2D([], [], marker="o", color="none", markerfacecolor=BLUE, markersize=9, label=H("אירועים קודמים"))] + \
         [Line2D([], [], marker=m, color="none", markerfacecolor=c, markeredgecolor="white", markersize=10, label=H(lab))
          for c, m, s, lab in STY.values()]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 7), gridspec_kw={"wspace": 0.2})
fig.subplots_adjust(top=0.82, left=0.06, right=0.98, bottom=0.17)
fig.suptitle(H(f"אחוז הנגר בכל אירועי הזרימה ({len(ev_ok)} אירועים)"), fontsize=22, fontweight="bold", color=INK, y=0.97)
fig.text(0.5, 0.895, H("נתוני גשם: גבעת רם | שטח האגן: 1.1 קמ\"ר"), ha="center", fontsize=12, color=GREY)

# ---- left: rain vs runoff (linear)
style(a1)
x = np.array([0, 190])
for c in (0.05, 0.1, 0.2):
    a1.plot(x, x * c * 1.0, color="#9aa5b1", lw=1.2, ls="--", zorder=1)
    a1.text(min(186, 24 / c - 4), min(186, 24 / c - 4) * c + 0.3, f"{c * 100:g}%", color=GREY, fontsize=11, ha="right", va="bottom")
a1.scatter(others.rain, others.runoff, c=BLUE, s=55, zorder=3, edgecolor="white", lw=0.8)
for k, (m, ro) in parts.items():
    c, mk, s, _ = STY[k]; a1.scatter([m], [ro], c=c, marker=mk, s=s, zorder=5, edgecolor="white", lw=1)
a1.set_xlim(0, 190); a1.set_ylim(0, 25)
a1.set_xlabel(H("כמה גשם ירד (מ\"מ)"), fontsize=13, color=INK)
a1.set_ylabel(H("כמה נגר נוצר (מ\"מ)"), fontsize=13, color=INK)
a1.set_title(H("כל אירוע: גשם מול נגר"), loc="right", fontsize=15, color=INK, fontweight="bold", pad=10)
a1.legend(handles=legend, loc="upper left", frameon=False, fontsize=11)

# ---- right: coefficient by date (linear, 0-100 %)
style(a2)
a2.axhline(med, color=INK, lw=1.4, ls="--", zorder=2)
a2.text(pd.Timestamp("2024-06-01"), med + 0.012, H(f"חציון: {med * 100:.0f}%"), fontsize=12, color=INK, fontweight="bold")
a2.scatter(others.t, others.c, c=BLUE, s=55, zorder=3, edgecolor="white", lw=0.8)
for k, off in (("whole", 0), ("without", -9), ("burst", 9)):
    c, mk, s, _ = STY[k]; m, ro = parts[k]
    a2.scatter([last.t + pd.Timedelta(days=off)], [ro / m], c=c, marker=mk, s=s, zorder=5, edgecolor="white", lw=1)
a2.set_ylim(0, 1); a2.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v * 100:.0f}%"))
a2.set_xlim(pd.Timestamp("2023-10-01"), pd.Timestamp("2027-01-15"))
ticks = pd.date_range("2024-01-01", "2027-01-01", freq="6MS")
a2.set_xticks(ticks); a2.set_xticklabels([f"{t:%m/%Y}" for t in ticks], fontsize=11)
a2.set_ylabel(H("אחוז הנגר"), fontsize=13, color=INK)
a2.set_title(H("אחוז הנגר בכל אירוע, לפי תאריך"), loc="right", fontsize=15, color=INK, fontweight="bold", pad=10)

note = "; ".join(f"{t:%d/%m/%Y}: {c * 100:,.0f}%" for t, c in zip(bad.t, bad.c))
fig.text(0.5, 0.04, H(f"לא מוצג בגרפים: אירוע עם אחוז נגר מעל 100%, וזה לא ייתכן פיזיקלית ({note}). הזרימה באירוע הזה הייתה קבועה כ-12 שעות, וזה לא נראה כמו זרימה מגשם."),
         ha="center", fontsize=11, color=GREY)
fig.savefig("reports/runoff_all_events.png", dpi=150)
plt.close(fig)
print("saved reports/runoff_all_events.png")
