"""Optional batch analysis. Only source observations enter these summaries."""

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from integrations.simulator.tape import Config, generate
from intelligence.quality import clean


def describe(s: Any) -> dict[str, float | None]:
    a = np.asarray(s.dropna(), dtype=float)
    if not len(a):
        return {"mean": None}
    return dict(
        mean=float(a.mean()),
        median=float(np.median(a)),
        variance=float(a.var()),
        sd=float(a.std()),
        p95=float(np.percentile(a, 95)),
        iqr=float(np.ptp(np.percentile(a, [25, 75]))),
    )


def analyze(out: Path, c: Config, scenario: str = "healthy") -> None:
    t = generate(c, scenario)
    out.mkdir(parents=True, exist_ok=True)
    q = clean(t)
    df = pd.DataFrame(map(asdict, q.accepted))
    subs = df[df.kind == "submission"].sort_values("submitted").copy()
    vs = (
        df[df.kind == "verdict"].sort_values("revision").drop_duplicates("attempt", keep="last")
    )
    reports = df[df.kind == "complaint"]
    subs["result"] = subs.attempt.map(vs.set_index("attempt").verdict).fillna("pending")
    subs["number"] = subs.groupby(["person", "problem"]).cumcount() + 1
    first = subs[subs.result == "AC"].drop_duplicates(["person", "problem"])
    bins = pd.RangeIndex((c.end + 119) // 120)

    def volume(a: Any) -> Any:
        return (a // 120).value_counts().reindex(bins, fill_value=0)

    series = pd.DataFrame(
        {"attempts": volume(subs.submitted), "reports": volume(reports.occurred)}
    )
    # Observed backlog at each boundary, including out-of-order verdicts.
    series["pending"] = [
        int(
            (
                (subs.arrived <= s)
                & ~subs.attempt.isin(df[(df.kind == "verdict") & (df.arrived <= s)].attempt)
            ).sum()
        )
        for s in (bins + 1) * 120
    ]
    people = subs.person.value_counts().reindex(c.members, fill_value=0)
    tab = pd.crosstab(subs.problem, subs.result).reindex(
        index=list(c.scope), columns=["AC", "WA", "pending"], fill_value=0
    )
    tab["settled"] = tab.AC + tab.WA
    tab["reports"] = reports.groupby("problem").size().reindex(tab.index, fill_value=0)
    tab["reporters"] = (
        reports.groupby("problem").person.nunique().reindex(tab.index, fill_value=0)
    )
    for name, num, den in [
        ("ac_rate", tab.AC, tab.settled),
        ("wa_rate", tab.WA, tab.settled),
        ("reports_per_attempt", tab.reports, tab.settled + tab.pending),
        ("report_share", tab.reports, tab.reports * 0 + len(reports)),
    ]:
        tab[name] = num / den.replace(0, np.nan)
    tab.to_csv(out / "problems.csv", na_rep="NA")
    series.to_csv(out / "activity.csv", index_label="bucket", na_rep="NA")
    stats: dict[str, Any] = {
        "quality": q.counts(),
        "attempts": len(subs),
        "reports": len(reports),
        "unique_reporters": int(reports.person.nunique()),
        "reports_per_submission": len(reports) / len(subs),
        "duplicate_rate": len(q.duplicates) / len(t.events),
        "verdicts": subs.result.value_counts().to_dict(),
        "attempt_frequency": people.value_counts().to_dict(),
        "window_correlation": json.loads(series.corr().to_json()),
    }
    for k, v in {
        "volume": series.attempts,
        "activity": people,
        "first_ac_seconds": first.submitted,
        "prior_attempts": first.number - 1,
        "processing_seconds": vs.latency,
        "queue_seconds": vs.queue,
        "arrival_lag": df.arrived - df.occurred,
        "pending": series.pending,
    }.items():
        stats[k] = describe(v)
    (out / "summary.json").write_text(json.dumps(stats, indent=2, allow_nan=False) + "\n")
    with plt.rc_context(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.18,
            "axes.axisbelow": True,
            "figure.facecolor": "#faf9f6",
        }
    ):
        fig, axes = plt.subplots(2, 2, figsize=(12, 7.5), layout="constrained")
        fig.suptitle(
            f"Synthetic contest    /    {c.participants:,} participants    ·    seed {c.seed}",
            fontsize=16,
            ha="left",
            x=0.05,
        )
        a, b, d, f = axes.flat
        a.bar(bins * 2, series.attempts, width=1.75, color="#324b56")
        a.set(xlabel="Submission minute", ylabel="Attempts / 2 min", title="Submission volume")
        b.bar(tab.index, tab.ac_rate * 100, color="#267867", label="Accepted")
        b.bar(
            tab.index,
            tab.wa_rate * 100,
            bottom=tab.ac_rate * 100,
            color="#b64037",
            label="Wrong answer",
        )
        b.set(
            xlabel="Problem",
            ylabel="% of settled attempts",
            title="Verdict composition",
            ylim=(0, 125),
        )
        b.legend(ncol=2, frameon=False)
        for col, color in [("queue", "#b64037"), ("latency", "#324b56")]:
            d.step(
                sorted(vs[col]),
                np.arange(1, len(vs) + 1) / max(1, len(vs)),
                label=col,
                color=color,
            )
        d.set(xlabel="Seconds", ylabel="Cumulative fraction", title="Judge timing")
        d.legend(frameon=False)
        for col, color in [("pending", "#324b56"), ("reports", "#b64037")]:
            f.plot((bins + 1) * 2, series[col], marker=".", label=col, color=color)
        f.set(
            xlabel="Window end (minute)",
            ylabel="Count",
            title="Pending at close and reports per window",
        )
        f.legend(frameon=False)
        fig.savefig(out / "overview.png", dpi=175)
        plt.close(fig)


if __name__ == "__main__":
    for case in ("healthy", "recovery", "outage"):
        analyze(
            Path("artifacts/analysis") / case,
            Config(participants=1000 if case != "healthy" else 40),
            case,
        )
