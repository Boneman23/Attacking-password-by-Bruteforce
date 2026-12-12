#!/usr/bin/env python3
import argparse
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

REQUIRED_COLUMNS = [
    "experiment", "algorithm", "schedule", "charset_size", "password_length",
    "total_candidates", "threads", "chunk_size", "run_id", "attempts",
    "elapsed_seconds", "found", "found_index", "throughput",
]

def iqr(series: pd.Series) -> float:
    return float(series.quantile(0.75) - series.quantile(0.25))

def std_sample(series: pd.Series) -> float:
    return float(series.std(ddof=1)) if len(series) > 1 else 0.0

def load_and_validate(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        raise FileNotFoundError(f"Khong tim thay file CSV: {csv_path}")
    df = pd.read_csv(csv_path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"CSV thieu cot bat buoc: {missing}")
    if df.empty:
        raise ValueError("File CSV rong.")

    numeric_cols = [
        "charset_size", "password_length", "total_candidates", "threads",
        "chunk_size", "run_id", "attempts", "elapsed_seconds", "found",
        "found_index", "throughput",
    ]
    for opt_col in ["init_seconds", "compute_seconds", "io_seconds", "total_seconds"]:
        if opt_col in df.columns:
            numeric_cols.append(opt_col)
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["experiment", "algorithm", "schedule", "elapsed_seconds"])
    df = df[df["elapsed_seconds"] > 0].copy()
    df["throughput_calc"] = df["attempts"] / df["elapsed_seconds"]
    return df

def summarize_metrics(df: pd.DataFrame) -> pd.DataFrame:
    group_cols = [
        "experiment", "algorithm", "schedule", "charset_size",
        "password_length", "total_candidates", "threads", "chunk_size",
    ]
    agg_spec = dict(
        runs=("run_id", "count"),
        attempts_median=("attempts", "median"),
        time_median=("elapsed_seconds", "median"),
        time_mean=("elapsed_seconds", "mean"),
        time_min=("elapsed_seconds", "min"),
        time_max=("elapsed_seconds", "max"),
        time_iqr=("elapsed_seconds", iqr),
        time_std=("elapsed_seconds", std_sample),
        throughput_median=("throughput_calc", "median"),
        throughput_iqr=("throughput_calc", iqr),
    )
    for col, prefix in [
        ("init_seconds", "init"),
        ("compute_seconds", "compute"),
        ("io_seconds", "io"),
        ("total_seconds", "total"),
    ]:
        if col in df.columns:
            agg_spec[f"{prefix}_median"] = (col, "median")
            agg_spec[f"{prefix}_min"] = (col, "min")
            agg_spec[f"{prefix}_max"] = (col, "max")

    summary = df.groupby(group_cols, as_index=False).agg(**agg_spec)

    seq_df = summary[summary["algorithm"] == "sequential"][
        ["experiment", "charset_size", "password_length", "total_candidates", "time_median"]
    ].rename(columns={"time_median": "seq_time_median"})

    seq_fallback = (
        summary[summary["algorithm"] == "sequential"]
        .groupby(["charset_size", "password_length", "total_candidates"], as_index=False)["time_median"]
        .median()
        .rename(columns={"time_median": "seq_time_fallback"})
    )

    merged = summary.merge(
        seq_df,
        on=["experiment", "charset_size", "password_length", "total_candidates"],
        how="left",
    ).merge(
        seq_fallback,
        on=["charset_size", "password_length", "total_candidates"],
        how="left",
    )

    merged["baseline_seq_time"] = merged["seq_time_median"].fillna(merged["seq_time_fallback"])
    merged["speedup"] = merged["baseline_seq_time"] / merged["time_median"]
    merged["efficiency"] = merged["speedup"] / merged["threads"]
    merged["efficiency_pct"] = merged["efficiency"] * 100.0
    return merged.drop(columns=["seq_time_median", "seq_time_fallback"])

def setup_plot_style() -> None:
    plt.rcParams.update({
        "figure.figsize": (8.5, 5.2),
        "figure.dpi": 140,
        "axes.grid": True,
        "grid.linestyle": "--",
        "grid.alpha": 0.45,
        "font.size": 10.5,
        "axes.titlesize": 12,
        "axes.labelsize": 10.5,
        "legend.fontsize": 9.5,
    })

def plot_exp01(summary: pd.DataFrame, out_dir: Path) -> None:
    sub = summary[summary["experiment"] == "EXP01"].sort_values("total_candidates")
    if sub.empty:
        return
    fig, ax = plt.subplots()
    for (alg, sched, threads), grp in sub.groupby(["algorithm", "schedule", "threads"]):
        label = "Sequential (1 thread)" if alg == "sequential" else f"Parallel {sched} ({int(threads)} threads)"
        ax.errorbar(
            grp["total_candidates"], grp["time_median"],
            yerr=[grp["time_median"] - grp["time_min"], grp["time_max"] - grp["time_median"]],
            marker="o", capsize=4, linewidth=2, label=label,
        )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Kich thuoc khong gian N = C^L")
    ax.set_ylabel("Thoi gian median (giay) [Min-Max]")
    ax.set_title("EXP-01: Thoi gian thuc thi theo quy mo N")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "exp01_time_vs_N.png")
    plt.close(fig)

def plot_exp02(summary: pd.DataFrame, out_dir: Path) -> None:
    sub = summary[summary["experiment"] == "EXP02"]
    if sub.empty:
        return
    par = sub[sub["algorithm"] == "parallel"].sort_values("threads")
    seq = sub[sub["algorithm"] == "sequential"]
    if par.empty:
        return
    threads_sorted = sorted(par["threads"].unique())

    fig, ax = plt.subplots()
    for sched, grp in par.groupby("schedule"):
        ax.errorbar(
            grp["threads"], grp["time_median"],
            yerr=[grp["time_median"] - grp["time_min"], grp["time_max"] - grp["time_median"]],
            marker="o", capsize=4, linewidth=2, label=f"Parallel ({sched})",
        )
    if not seq.empty:
        ax.axhline(float(seq["time_median"].median()), color="tab:red", linestyle="--", label="Sequential baseline")
    ax.set_xticks(threads_sorted)
    ax.set_xlabel("So luong thread (P)")
    ax.set_ylabel("Thoi gian median (giay) [Min-Max]")
    ax.set_title("EXP-02: Thoi gian theo so thread")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "exp02_time_vs_threads.png")
    plt.close(fig)

    fig, ax = plt.subplots()
    ax.plot(threads_sorted, threads_sorted, linestyle=":", color="gray", label="Ideal Speedup")
    for sched, grp in par.groupby("schedule"):
        ax.plot(grp["threads"], grp["speedup"], marker="o", linewidth=2, label=f"Parallel ({sched})")
    ax.set_xticks(threads_sorted)
    ax.set_xlabel("So luong thread (P)")
    ax.set_ylabel("Speedup")
    ax.set_title("EXP-02: Speedup theo so thread")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "exp02_speedup_vs_threads.png")
    plt.close(fig)

    fig, ax = plt.subplots()
    ax.axhline(100.0, linestyle=":", color="gray", label="Ideal Efficiency (100%)")
    for sched, grp in par.groupby("schedule"):
        ax.plot(grp["threads"], grp["efficiency_pct"], marker="D", linewidth=2, label=f"Parallel ({sched})")
    ax.set_xticks(threads_sorted)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("So luong thread (P)")
    ax.set_ylabel("Efficiency (%)")
    ax.set_title("EXP-02: Efficiency theo so thread")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "exp02_efficiency_vs_threads.png")
    plt.close(fig)

def plot_exp03(summary: pd.DataFrame, out_dir: Path) -> None:
    sub = summary[summary["experiment"] == "EXP03"]
    if sub.empty:
        return
    sub = sub.copy()
    sub["label"] = sub.apply(
        lambda r: "static" if r["schedule"] == "static" else f"dynamic (chunk={int(r['chunk_size'])})",
        axis=1,
    )
    sub = sub.groupby(["label", "schedule", "chunk_size", "threads", "total_candidates"], as_index=False).agg(
        time_median=("time_median", "median"),
        time_min=("time_min", "min"),
        time_max=("time_max", "max"),
    ).sort_values(["schedule", "chunk_size"], ascending=[False, True])

    fig, ax = plt.subplots()
    x = np.arange(len(sub))
    colors = ["#2b6cb0" if s == "static" else "#dd6b20" for s in sub["schedule"]]
    ax.bar(
        x, sub["time_median"],
        yerr=[sub["time_median"] - sub["time_min"], sub["time_max"] - sub["time_median"]],
        capsize=4, color=colors, alpha=0.88,
    )
    ax.set_xticks(x)
    ax.set_xticklabels(sub["label"], rotation=15, ha="right")
    ax.set_ylabel("Thoi gian median (giay) [Min-Max]")
    ax.set_title("EXP-03: Static vs Dynamic Scheduling")
    fig.tight_layout()
    fig.savefig(out_dir / "exp03_static_vs_dynamic.png")
    plt.close(fig)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="results/benchmark.csv")
    parser.add_argument("--summary", default="results/summary_metrics.csv")
    parser.add_argument("--out-dir", default="results/plots")
    args = parser.parse_args()

    try:
        df = load_and_validate(Path(args.csv))
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    summary = summarize_metrics(df)
    Path(args.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.summary, index=False, float_format="%.6f")

    setup_plot_style()
    plot_exp01(summary, Path(args.out_dir))
    plot_exp02(summary, Path(args.out_dir))
    plot_exp03(summary, Path(args.out_dir))

    print(summary.to_string(index=False))
    print(f"\n[OK] Da luu {args.summary} va bieu do tai {args.out_dir}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
