"""Build the one-page overview (docs/overview.pdf, docs/overview.png) from outputs/.

Every number on the page is read from outputs/summary.json and the CSVs beside it, the same
files the README results section is rendered from.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from _page import AXIS, BAD, BLUE, GOOD, INK2, M, ORANGE, W, WARN, Page

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
REPO_URL = "github.com/narasimhamungi/equity-var-backtest"
NAME = {"hs": "Historical sim.", "parametric": "Parametric normal", "mc_normal": "Monte Carlo normal"}


def label(r) -> str:
    return f"{NAME.get(r['method'], r['method'])}, {int(r['window_days'])}d"


def main() -> None:
    s = json.loads((OUT / "summary.json").read_text())
    pid, pf = next(iter(s["portfolios"].items()))
    bt = pd.DataFrame(pf["backtest"])
    tl = pd.read_csv(OUT / f"{pid}_traffic_light_summary.csv")
    roll = pd.read_csv(OUT / f"{pid}_rolling_exceptions.csv", parse_dates=["date"])
    b99 = bt[bt["alpha"] == 0.99].sort_values(["window_days", "method"]).reset_index(drop=True)
    b975 = bt[bt["alpha"] == 0.975]
    rejected = b99[b99["reject_5pct"]]
    worst_red = tl.sort_values("red_share", ascending=False).iloc[0]
    bench = pd.DataFrame(pf["benchmark"]) if isinstance(pf["benchmark"], list) else None

    p = Page("Equity portfolio VaR and expected shortfall backtest",
             f"Rolling one-day Value-at-Risk and expected shortfall for an equal-weight portfolio of "
             f"{len(pf['weights'])} US large caps, computed three ways over two estimation windows and backtested "
             f"against {pf['n_returns']:,} daily returns ({pf['first_return_date']} to {pf['last_return_date']}).",
             title_size=14)
    y = p.flow(["Prices from the\nlakehouse gold\nlayer (Postgres)", f"Return checks\n{sum(pf['validation_counts'].values())} outliers\nflagged, kept",
                "VaR and ES:\nhistorical, normal,\nMonte Carlo", "Kupiec test and\nBasel traffic\nlight", "Results written\nback to Postgres",
                "README results\nchecked against\noutputs in CI"], p.y0)
    speed = ""
    if bench is not None and "speedup" in bench and bench["max_abs_diff"].max() < 1e-12:
        speed = f"{bench['speedup'].max():.0f}x"
    tiles = [(f"{len(rejected)} of {len(b99)}", "99% VaR models rejected by\nthe Kupiec test at 5%"),
             (f"{worst_red['red_share']:.1%}", f"of days in the Basel red zone\n({label(worst_red)})"),
             (f"{b975['es_ratio'].min():.2f}-{b975['es_ratio'].max():.2f}x", "loss on breach days vs\nforecast ES at 97.5%")]
    if speed:
        tiles.append((speed, "fastest vectorised speed-up,\nidentical output to a loop"))
    y = p.tiles(tiles, y + 5)

    # chart 1: exceptions vs expected at 99%
    a1 = p.chart(M + 34, y + 13, 56, 40, "Breaks of 99% VaR, full sample", grid="x")
    yy = range(len(b99))[::-1]
    for yi, (_, r) in zip(yy, b99.iterrows()):
        a1.barh(yi, r["exceptions"], color=BAD if r["reject_5pct"] else BLUE, height=0.55)
        a1.text(r["exceptions"] + 0.5, yi, f"{int(r['exceptions'])}  " + ("rejected" if r["reject_5pct"] else "passes"),
                va="center", fontsize=6.2)
        a1.plot([r["expected_exceptions"]] * 2, [yi - 0.35, yi + 0.35], color=INK2, lw=1.2)
    a1.set_yticks(list(yy), [label(r) for _, r in b99.iterrows()], fontsize=6.3)
    a1.set_xlim(0, 48)
    a1.tick_params(axis="y", length=0)
    a1.spines["left"].set_visible(False)
    a1.set_xlabel("breaks (tick = expected)", fontsize=6.2)

    # chart 2: traffic light shares
    a2 = p.chart(140, y + 13, W - M - 140, 40, "Share of days in each Basel zone", grid=None)
    tls = tl.sort_values(["window_days", "method"]).reset_index(drop=True)
    yy2 = range(len(tls))[::-1]
    for yi, (_, r) in zip(yy2, tls.iterrows()):
        left = 0
        for col, colr in (("green_share", GOOD), ("yellow_share", WARN), ("red_share", BAD)):
            v = r[col]
            a2.barh(yi, v, left=left, color=colr, height=0.55, edgecolor="white", linewidth=1)
            if v >= 0.1:
                a2.text(left + v / 2, yi, f"{v:.0%}", ha="center", va="center", fontsize=6,
                        color="#0b0b0b" if col == "yellow_share" else "white")
            left += v
    a2.set_yticks(list(yy2), [label(r) for _, r in tls.iterrows()], fontsize=6.3)
    a2.set_xlim(0, 1)
    a2.set_xticks([])
    a2.tick_params(axis="y", length=0)
    a2.spines["left"].set_visible(False)
    a2.spines["bottom"].set_visible(False)
    a2.text(0, -0.9, "green, yellow (5-9 breaks in 250 days), red (10+)", fontsize=6.0, color=INK2)

    # chart 3: rolling exception count over time
    y2 = y + 13 + 40 + 15
    a3 = p.chart(M + 8, y2, W - 2 * M - 8, 38, "Breaks in the trailing 250 days, 99% VaR, 250-day window")
    for meth, colr in (("hs", BLUE), ("parametric", ORANGE)):
        sub = roll[(roll["method"] == meth) & (roll["window_days"] == 250)]
        if len(sub):
            a3.plot(sub["date"], sub["exceptions_250d"], color=colr, lw=1.6, label=NAME[meth])
    a3.legend(fontsize=6.3, frameon=False, loc="upper right")
    for lvl, txt in ((5, "yellow from 5"), (10, "red from 10")):
        a3.axhline(lvl, color=AXIS, ls="--", lw=0.8)
        a3.text(roll["date"].min(), lvl + 0.3, txt, fontsize=6.0, color=INK2)
    a3.set_ylim(0, max(roll["exceptions_250d"].max() + 2, 12))
    y3 = y2 + 38 + 10

    hs500 = b99[(b99["method"] == "hs") & (b99["window_days"] == 500)].iloc[0]
    par250 = b99[(b99["method"] == "parametric") & (b99["window_days"] == 250)].iloc[0]
    mcg = pf["mc_vs_parametric"]
    p.heading("What the results say", M, y3, size=9.5)
    paras = [
        (f"Every 250-day model fails the Kupiec test at 99%: too many breaks for the confidence level. The 500-day "
         f"windows pass (historical simulation {int(hs500['exceptions'])} breaks against "
         f"{hs500['expected_exceptions']:.1f} expected)." if set(rejected["window_days"]) == {250}
         and len(rejected) == (b99["window_days"] == 250).sum() else
         f"{len(rejected)} of {len(b99)} models fail the Kupiec test at 99%: "
         f"{', '.join(label(r) for _, r in rejected.iterrows())}."),
        f"Passing over the full sample hides long bad stretches. {label(worst_red)} spent {worst_red['red_share']:.1%} of "
        f"days in the red zone, with up to {int(worst_red['max_exceptions_250d'])} breaks in 250 days. Breaks arrive in "
        f"clusters; equal weighting of every day in the window is the usual explanation, not tested here.",
        f"The normal assumption understates the tail. On breach days at 99%, the parametric 250-day model's realised loss "
        f"averaged {par250['es_ratio']:.2f}x its forecast expected shortfall; historical simulation's "
        f"{b99[(b99['method'] == 'hs') & (b99['window_days'] == 250)]['es_ratio'].iloc[0]:.2f}x.",
    ]
    gap = max(x["max_rel_diff_var"] for x in mcg)
    paras.append(f"Monte Carlo agrees with the parametric formula to within {gap:.2%} in VaR on every date, which "
                 "checks the simulation rather than adding a third view of risk.")
    end = p.bullets(paras, y3 + 6.5, width=130, size=7.3)
    p.footer(f"Data: marketdata-lakehouse gold layer, run of {s['generated_at'][:10]}. Zero-mean normal methods; "
             f"{s['risk_config']['mc_draws']:,} Monte Carlo draws. A prototype built to be checked, not a production "
             f"risk system. Built by scripts/build_overview.py from outputs/. {REPO_URL}", end)
    p.save(ROOT / "docs")


if __name__ == "__main__":
    main()
