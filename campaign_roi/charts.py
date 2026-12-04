"""Static PNG charts for the README, built from the SQL, A/B test, ROI and uplift result tables."""
from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402

BLUE, RED, GREY = "#257de0", "#d6423f", "#b9c2cc"
ORANGE, GREEN = "#e8862a", "#2e9e6a"
ARM_COLORS = {"mens_email": BLUE, "womens_email": ORANGE, "control": GREY}
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "figure.dpi": 110,
    "savefig.dpi": 160,
    "font.size": 10,
    "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED,
    "axes.titlecolor": TEXT,
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "legend.frameon": False,
})


def _save(fig, out_dir: Path, name: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.png"
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path



def _labels(arms):
    return [config.ARM_LABELS[a] for a in arms]


def results_by_arm(r, out_dir):
    ov = r["01_experiment_overview"]
    arms = list(ov["arm"])
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8))
    specs = [("visit_rate_pct", "Visited website (%)", "{:.1f}%"),
             ("conversion_rate_pct", "Bought something (%)", "{:.2f}%"),
             ("spend_per_customer", "Revenue per customer ($)", "${:.2f}")]
    for ax, (col, title, fmt) in zip(axes, specs):
        vals = ov[col].tolist()
        ax.bar(_labels(arms), vals, color=[ARM_COLORS[a] for a in arms], width=0.6)
        for i, v in enumerate(vals):
            ax.text(i, v * 1.02, fmt.format(v), ha="center", va="bottom", color=TEXT, fontsize=9)
        ax.set_title(title, fontsize=11)
        ax.set_ylim(0, max(vals) * 1.2)
        ax.grid(axis="x", visible=False)
        ax.tick_params(axis="x", labelsize=8.5)
    fig.suptitle("Two weeks after the campaign: both e-mails beat sending nothing", x=0.01, ha="left",
                 fontweight="bold", fontsize=12.5, color=TEXT)
    return _save(fig, out_dir, "01_results_by_arm")


def lift_by_buyer_type(r, out_dir):
    df = r["04_lift_by_buyer_type"]
    segs = list(dict.fromkeys(df["segment"]))
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    w = 0.36
    for j, arm in enumerate(config.TREATMENTS):
        d = df[df["arm"] == arm].set_index("segment").loc[segs]
        xs = [i + (j - 0.5) * w for i in range(len(segs))]
        ax.bar(xs, d["visit_lift_pp"], w, yerr=d["visit_lift_ci95_pp"], capsize=3,
               color=ARM_COLORS[arm], label=config.ARM_LABELS[arm], error_kw={"ecolor": MUTED, "lw": 1})
        for x, v in zip(xs, d["visit_lift_pp"]):
            if v >= 3:
                ax.text(x, v / 2, f"+{v:.1f}", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
            else:
                ax.text(x + w * 0.32, v + 0.25, f"+{v:.1f}", ha="left", va="bottom", color=TEXT, fontsize=8.5)
    ax.set_xticks(range(len(segs)), [f"Bought {s.lower()}" if s != "Both" else "Bought both" for s in segs])
    ax.set_ylabel("Extra visits vs no e-mail (percentage points)")
    ax.set_title("The men's e-mail lifts everyone; the women's e-mail does little for men's buyers")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left")
    ax.text(0, -0.16, "Error bars: 95% confidence interval.", transform=ax.transAxes, color=MUTED, fontsize=8)
    return _save(fig, out_dir, "02_lift_by_buyer_type")


def naive_vs_incremental(r, out_dir):
    roi = r["roi_by_email"].set_index("arm").loc[config.TREATMENTS]
    labels = _labels(config.TREATMENTS)
    incr = roi["incremental_revenue"] / 1000
    total = roi["revenue_from_emailed_customers"] / 1000
    base = total - incr
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    ax.barh(labels, base, color=GREY, label="Would have been spent anyway (control-group rate)")
    ax.barh(labels, incr, left=base, color=[ARM_COLORS[a] for a in config.TREATMENTS], label="Caused by the e-mail")
    for i, (b, n, t) in enumerate(zip(base, incr, total)):
        ax.text(b / 2, i, f"${b:.1f}K", ha="center", va="center", color=TEXT, fontsize=9)
        ax.text(b + n / 2, i, f"${n:.1f}K", ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        ax.text(t + 0.3, i, f"{n / t * 100:.0f}% incremental", va="center", color=TEXT, fontsize=9)
    ax.set_xlim(0, total.max() * 1.3)
    ax.invert_yaxis()
    ax.set_xlabel("Revenue from e-mailed customers in the 2 weeks after ($K)")
    ax.set_title("Last-touch reporting would credit the e-mail with about twice the revenue it caused")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, fontsize=8)
    return _save(fig, out_dir, "03_naive_vs_incremental")


def break_even(r, out_dir):
    roi = r["roi_by_email"].set_index("arm").loc[config.TREATMENTS]
    ab = r["ab_test_results"]
    labels = _labels(config.TREATMENTS)
    m = roi["assumed_gross_margin"].iloc[0]
    lo = [m * ab[(ab["comparison"] == f"{a} vs control") & (ab["metric"] == "spend_per_customer")]["ci95_low"].iloc[0]
          for a in config.TREATMENTS]
    hi = [m * ab[(ab["comparison"] == f"{a} vs control") & (ab["metric"] == "spend_per_customer")]["ci95_high"].iloc[0]
          for a in config.TREATMENTS]
    be = roi["break_even_cost_per_email"].tolist()
    fig, ax = plt.subplots(figsize=(8.5, 3.2))
    ax.barh(labels, be, color=[ARM_COLORS[a] for a in config.TREATMENTS], height=0.5,
            xerr=[[b - l for b, l in zip(be, lo)], [h - b for b, h in zip(be, hi)]], capsize=4,
            error_kw={"ecolor": MUTED, "lw": 1})
    for i, b in enumerate(be):
        ax.text(b / 2, i, f"${b:.2f}", ha="center", va="center", color="white", fontsize=10, fontweight="bold")
    cost = roi["assumed_cost_per_email"].iloc[0]
    ax.axvline(cost, color=RED, ls="--", lw=1.2)
    ax.text(cost, -0.42, f"  assumed cost ${cost:.2f}", color=RED, fontsize=8.5, va="center")
    ax.invert_yaxis()
    ax.set_xlabel(f"Break-even cost per e-mail ($) at {m:.0%} gross margin")
    ax.set_title("An e-mail pays for itself if it costs less than this")
    ax.grid(axis="y", visible=False)
    ax.text(0, -0.3, "Error bars: 95% confidence interval of incremental revenue per e-mail x margin.",
            transform=ax.transAxes, color=MUTED, fontsize=8)
    return _save(fig, out_dir, "04_break_even_cost")


def uplift_deciles(r, out_dir):
    d = r["11_uplift_by_decile"]
    fig, ax = plt.subplots(figsize=(8.5, 3.8))
    ax.bar(d["uplift_decile"], d["observed_visit_uplift_pp"], color=BLUE, width=0.65, label="Observed (test half)")
    ax.plot(d["uplift_decile"], d["predicted_visit_uplift_pp"], color=RED, marker="o", lw=1.5, label="Predicted by model")
    for x, v in zip(d["uplift_decile"], d["observed_visit_uplift_pp"]):
        ax.text(x, v - 0.4, f"{v:.1f}", ha="center", va="top", color="white", fontsize=8.5, fontweight="bold")
    ax.set_xticks(d["uplift_decile"])
    ax.set_xlabel("Predicted-uplift decile (1 = model expects the biggest gain)")
    ax.set_ylabel("Extra visits vs no e-mail (pp)")
    ax.set_title("The model finds the top 10% clearly; below that its ranking is flat")
    ax.grid(axis="x", visible=False)
    ax.legend()
    return _save(fig, out_dir, "05_uplift_deciles")


def cost_sweep(r, out_dir):
    d = r["cost_sweep"]
    show = {"Everyone: men's e-mail": BLUE, "Top 50%: model's best e-mail": GREEN,
            "Top 10%: model's best e-mail": ORANGE, "No e-mail": GREY}
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    for name, color in show.items():
        s = d[d["policy"] == name]
        ax.plot(s["cost_per_contact"], s["net_profit_per_1000_customers"], marker="o", ms=4, color=color, lw=2, label=name)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xlabel("Cost per contact ($)")
    ax.set_ylabel("Net profit per 1,000 customers ($)")
    ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}"))
    ax.xaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:.2f}"))
    ax.set_title("Cheap contacts: e-mail everyone. Expensive contacts: send nothing")
    ax.legend(fontsize=8.5)
    return _save(fig, out_dir, "06_targeting_vs_cost")


def make_all(r: dict[str, pd.DataFrame], out_dir: Path = config.FIGURES_DIR) -> list[Path]:
    return [f(r, out_dir) for f in (results_by_arm, lift_by_buyer_type, naive_vs_incremental,
                                    break_even, uplift_deciles, cost_sweep)]
