"""Raw-data check of the odd flow event of 02/01/2024 (runoff coefficient > 1000%). Output: reports/check_event_20240102.png"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from bidi.algorithm import get_display
from gazelle_valley import config as cfg
from gazelle_valley.discharge import load_discharge

plt.rcParams.update({"font.family": "Arial", "axes.unicode_minus": False})
H = get_display
a, b = pd.Timestamp("2024-01-01 12:00"), pd.Timestamp("2024-01-03 12:00")
d = load_discharge(cfg.DISCHARGE_RAW_CSV); d = d[(d.timestamp >= a) & (d.timestamp <= b)]
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True, gridspec_kw={"height_ratios": [1, 1.4], "hspace": 0.1})
for name, path, col in [("עמק הצבאים", cfg.GV_PROC_CSV, "#8DA0CB"), ("זיו", cfg.ZIV_PROC_CSV, "#66C2A5"), ("גבעת רם", cfg.RAM_PROC_CSV, "#FC8D62")]:
    r = pd.read_csv(path); r["date_time"] = pd.to_datetime(r["date_time"]); r = r[(r.date_time >= a) & (r.date_time <= b)]
    h = r.set_index("date_time").rain_mm.resample("1h").sum()
    ax1.step(h.index, h.values.cumsum(), where="post", color=col, lw=2, label=H(name))
ax1.set_ylabel(H("גשם מצטבר (מ\"מ)"), fontsize=12); ax1.set_ylim(0, 5); ax1.legend(frameon=False, loc="upper left"); ax1.grid(color="#d5dbe1")
ax2.plot(d.timestamp, d.discharge_cms, color="#1f77b4", lw=2); ax2.fill_between(d.timestamp, d.discharge_cms, color="#1f77b4", alpha=.3)
ax2.set_ylabel(H("זרימה (מ³/ש׳)"), fontsize=12); ax2.set_ylim(0, 0.35); ax2.grid(color="#d5dbe1")
ax2.set_xlim(a, b)
fig.suptitle(H("בדיקת אירוע 02/01/2024: זרימה קבועה כ-12 שעות כמעט בלי גשם"), fontsize=16, fontweight="bold")
for ax in (ax1, ax2):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.savefig("reports/check_event_20240102.png", dpi=150)
