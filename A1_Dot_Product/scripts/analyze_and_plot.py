#!/usr/bin/env python3
"""
Compute robust statistics (Median, Mean, Min, Max, Q1, Q3, IQR, Sample StdDev),
Speedup, Efficiency, Effective Memory Bandwidth (GB/s), Throughput (GFLOP/s),
and numerical error summaries from raw benchmark CSV files.
Outputs CSV + JSON summary tables and clean vector SVG charts.
"""

import json
import os
import subprocess
import sys
import numpy as np
import pandas as pd


def summarize_group(df: pd.DataFrame, group_cols: list[str], metric_col: str = "compute_ms") -> pd.DataFrame:
    rows = []
    for keys, grp in df.groupby(group_cols, sort=False):
        if not isinstance(keys, tuple):
            keys = (keys,)
        vals = grp[metric_col].to_numpy(dtype=np.float64)
        tot_vals = grp["total_ms"].to_numpy(dtype=np.float64)
        init_vals = grp["init_ms"].to_numpy(dtype=np.float64)
        io_vals = grp["io_ms"].to_numpy(dtype=np.float64)
        alloc_vals = grp["alloc_ms"].to_numpy(dtype=np.float64)
        rel_errs = grp["rel_error"].to_numpy(dtype=np.float64)

        q25, med, q75 = np.percentile(vals, [25.0, 50.0, 75.0])
        std = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0

        tot_q25, tot_med, tot_q75 = np.percentile(tot_vals, [25.0, 50.0, 75.0])

        row = dict(zip(group_cols, keys))
        n = int(row["n"])
        bytes_accessed = 2.0 * n * 8.0  # 2 vectors of float64
        flops = 2.0 * n                 # N multiplies + N adds

        med_sec = med / 1000.0 if med > 0 else np.nan
        row.update({
            "runs": int(len(vals)),
            "compute_median_ms": float(med),
            "compute_mean_ms": float(np.mean(vals)),
            "compute_min_ms": float(np.min(vals)),
            "compute_max_ms": float(np.max(vals)),
            "compute_q25_ms": float(q25),
            "compute_q75_ms": float(q75),
            "compute_iqr_ms": float(q75 - q25),
            "compute_std_ms": std,
            "alloc_median_ms": float(np.median(alloc_vals)),
            "init_median_ms": float(np.median(init_vals)),
            "io_median_ms": float(np.median(io_vals)),
            "total_median_ms": float(tot_med),
            "total_iqr_ms": float(tot_q75 - tot_q25),
            "total_min_ms": float(np.min(tot_vals)),
            "total_max_ms": float(np.max(tot_vals)),
            "bandwidth_gbps": float((bytes_accessed / 1e9) / med_sec) if med_sec and med_sec > 0 else 0.0,
            "gflops": float((flops / 1e9) / med_sec) if med_sec and med_sec > 0 else 0.0,
            "max_rel_error": float(np.max(rel_errs)),
            "median_rel_error": float(np.median(rel_errs)),
        })
        rows.append(row)

    return pd.DataFrame(rows)


def attach_speedup_efficiency(summary_df: pd.DataFrame) -> pd.DataFrame:
    df = summary_df.copy()

    # Baseline 1: seq_baseline median compute/total time per (tag, n)
    seq_base = (
        df[df["kernel"] == "seq_baseline"]
        .set_index(["tag", "n"])[["compute_median_ms", "total_median_ms"]]
        .rename(columns={
            "compute_median_ms": "seq_compute_ms",
            "total_median_ms": "seq_total_ms",
        })
    )
    df = df.merge(seq_base, on=["tag", "n"], how="left")

    # Baseline 2: same kernel at threads == 1 (self thread-scaling)
    p1_base = (
        df[df["threads"] == 1]
        .set_index(["tag", "kernel", "n"])[["compute_median_ms"]]
        .rename(columns={"compute_median_ms": "p1_compute_ms"})
    )
    df = df.merge(p1_base, on=["tag", "kernel", "n"], how="left")

    df["speedup_compute_vs_seq"] = df["seq_compute_ms"] / df["compute_median_ms"]
    df["efficiency_compute_vs_seq"] = df["speedup_compute_vs_seq"] / df["threads"]
    df["speedup_total_vs_seq"] = df["seq_total_ms"] / df["total_median_ms"]
    df["efficiency_total_vs_seq"] = df["speedup_total_vs_seq"] / df["threads"]
    df["speedup_self_p1"] = df["p1_compute_ms"] / df["compute_median_ms"]
    df["efficiency_self_p1"] = df["speedup_self_p1"] / df["threads"]
    return df


def attach_phase_speedup(phase_df: pd.DataFrame) -> pd.DataFrame:
    df = phase_df.copy()
    p1 = (
        df[df["threads"] == 1]
        .set_index(["mode", "n"])[["compute_median_ms", "total_median_ms"]]
        .rename(columns={
            "compute_median_ms": "p1_compute_ms",
            "total_median_ms": "p1_total_ms",
        })
    )
    df = df.merge(p1, on=["mode", "n"], how="left")
    df["speedup_compute"] = df["p1_compute_ms"] / df["compute_median_ms"]
    df["speedup_total"] = df["p1_total_ms"] / df["total_median_ms"]
    df["efficiency_total"] = df["speedup_total"] / df["threads"]
    df["compute_share_pct"] = 100.0 * df["compute_median_ms"] / df["total_median_ms"]
    return df


def main() -> None:
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    results_dir = os.path.join(project_root, "results")

    raw_scaling = pd.read_csv(os.path.join(results_dir, "raw_scaling.csv"))
    raw_phases = pd.read_csv(os.path.join(results_dir, "raw_phases.csv"))
    raw_flags = pd.read_csv(os.path.join(results_dir, "raw_compiler_flags.csv"))

    sum_scaling = attach_speedup_efficiency(
        summarize_group(raw_scaling, ["tag", "mode", "kernel", "n", "threads"])
    )
    sum_phases = attach_phase_speedup(
        summarize_group(raw_phases, ["tag", "mode", "kernel", "n", "threads"])
    )
    sum_flags = attach_speedup_efficiency(
        summarize_group(raw_flags, ["tag", "mode", "kernel", "n", "threads"])
    )

    sum_scaling.to_csv(os.path.join(results_dir, "summary_scaling.csv"), index=False)
    sum_phases.to_csv(os.path.join(results_dir, "summary_phases.csv"), index=False)
    sum_flags.to_csv(os.path.join(results_dir, "summary_compiler_flags.csv"), index=False)

    bundle = {
        "scaling_summary": sum_scaling.to_dict(orient="records"),
        "phases_summary": sum_phases.to_dict(orient="records"),
        "compiler_flags_summary": sum_flags.to_dict(orient="records"),
    }
    with open(os.path.join(results_dir, "summary_all.json"), "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2, ensure_ascii=False)

    print("[OK] Generated summary_scaling.csv, summary_phases.csv, summary_compiler_flags.csv, summary_all.json")

    if sys.platform == "win32":
        chart_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generate_charts.ps1")
        if os.path.exists(chart_script):
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", chart_script],
                check=True,
            )

    # Print key findings table to stdout for verification
    print("\n=== KEY SCALING RESULTS (omp_simd_static vs seq_baseline) ===")
    sub = sum_scaling[sum_scaling["kernel"].isin(["seq_baseline", "omp_red_static", "omp_simd_static"])]
    cols = ["n", "kernel", "threads", "compute_median_ms", "compute_iqr_ms", "speedup_compute_vs_seq", "efficiency_compute_vs_seq", "bandwidth_gbps"]
    print(sub[cols].to_string(index=False))


if __name__ == "__main__":
    main()
