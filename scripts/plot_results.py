#!/usr/bin/env python3
"""Aggregate benchmark CSV logs and generate publication-quality plots (Vietnamese UTF-8)."""

import argparse
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REQUIRED_COLUMNS = [
    "experiment", "algorithm", "schedule", "charset_size", "password_length",
    "total_candidates", "threads", "chunk_size", "run_id", "attempts",
    "elapsed_seconds", "found", "found_index", "throughput",
]

PALETTE = {
    "navy": "#1B365D",
    "blue": "#2563EB",
    "crimson": "#B91C1C",
    "orange": "#D97706",
    "teal": "#0D9488",
    "gray": "#64748B",
}


def iqr(series: pd.Series) -> float:
    return float(series.quantile(0.75) - series.quantile(0.25))


def std_sample(series: pd.Series) -> float:
    return float(series.std(ddof=1)) if len(series) > 1 else 0.0


def load_and_validate(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        raise FileNotFoundError(f"Không tìm thấy tệp CSV: {csv_path}")
    df = pd.read_csv(csv_path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"CSV thiếu cột bắt buộc: {missing}")
    if df.empty:
        raise ValueError("Tệp CSV rỗng.")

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
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Segoe UI"],
        "figure.figsize": (8.6, 5.1),
        "figure.dpi": 220,
        "savefig.dpi": 220,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.linestyle": "--",
        "grid.alpha": 0.45,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.size": 10.2,
        "axes.titlesize": 12.2,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.5,
        "legend.fontsize": 9.3,
        "legend.framealpha": 0.92,
    })


def plot_exp01(summary: pd.DataFrame, out_dir: Path) -> None:
    sub = summary[summary["experiment"] == "EXP01"].sort_values("total_candidates")
    if sub.empty:
        return
    fig, ax = plt.subplots()
    for (alg, sched, threads), grp in sub.groupby(["algorithm", "schedule", "threads"]):
        grp = grp.sort_values("total_candidates")
        if alg == "sequential":
            label, color, marker = "Tuần tự (1 luồng)", PALETTE["orange"], "s"
            voffset = 10
        else:
            label, color, marker = f"Song song {sched} ({int(threads)} luồng)", PALETTE["navy"], "o"
            voffset = -16
        ax.errorbar(
            grp["total_candidates"], grp["time_median"],
            yerr=[grp["time_median"] - grp["time_min"], grp["time_max"] - grp["time_median"]],
            marker=marker, markersize=6.5, capsize=4, linewidth=2.2, color=color, label=label,
        )
        for x, y in zip(grp["total_candidates"], grp["time_median"]):
            ax.annotate(
                f"{y:.3f} s" if y < 1 else f"{y:.2f} s",
                (x, y), textcoords="offset points", xytext=(0, voffset),
                ha="center", fontsize=8.4, color=color, fontweight="semibold",
            )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Kích thước không gian tìm kiếm $N = C^L$")
    ax.set_ylabel("Thời gian trung vị (giây) [Min–Max]")
    ax.set_title("EXP-01: Thời gian thực thi theo quy mô dữ liệu $N$ (thang log–log)")
    ax.set_xticks([1e6, 1e7, 1e8])
    ax.set_xticklabels([r"$10^6$ ($L=6$)", r"$10^7$ ($L=7$)", r"$10^8$ ($L=8$)"])
    ax.set_ylim(bottom=sub["time_min"].min() * 0.55, top=sub["time_max"].max() * 1.9)
    ax.legend(loc="upper left")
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

    # 1. Execution time vs threads
    fig, ax = plt.subplots()
    for sched, grp in par.groupby("schedule"):
        grp = grp.sort_values("threads")
        ax.errorbar(
            grp["threads"], grp["time_median"],
            yerr=[grp["time_median"] - grp["time_min"], grp["time_max"] - grp["time_median"]],
            marker="o", markersize=6.5, capsize=4, linewidth=2.2,
            color=PALETTE["navy"], label=f"Song song ({sched})",
        )
        for x, y in zip(grp["threads"], grp["time_median"]):
            ax.annotate(
                f"{y:.2f} s", (x, y), textcoords="offset points",
                xytext=(0, 9), ha="center", fontsize=8.3, color=PALETTE["navy"],
            )
    if not seq.empty:
        seq_med = float(seq["time_median"].median())
        ax.axhline(seq_med, color=PALETTE["crimson"], linestyle="--", linewidth=1.7,
                   label=f"Mốc tuần tự ({seq_med:.2f} s)")
    ax.set_xticks(threads_sorted)
    ax.set_xlabel("Số luồng OpenMP ($P$)")
    ax.set_ylabel("Thời gian trung vị (giây) [Min–Max]")
    ax.set_title(r"EXP-02: Thời gian thực thi theo số luồng ($N = 10^8$)")
    ax.set_ylim(bottom=0, top=max(par["time_max"].max(), seq["time_median"].max() if not seq.empty else 0) * 1.15)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(out_dir / "exp02_time_vs_threads.png")
    plt.close(fig)

    # 2. Speedup vs threads
    fig, ax = plt.subplots()
    ax.plot(threads_sorted, threads_sorted, linestyle=":", linewidth=1.8, color=PALETTE["gray"],
            label="Tăng tốc lý tưởng ($S_P = P$)")
    for sched, grp in par.groupby("schedule"):
        grp = grp.sort_values("threads")
        ax.plot(grp["threads"], grp["speedup"], marker="o", markersize=6.5, linewidth=2.2,
                color=PALETTE["navy"], label=f"Song song ({sched})")
        for x, y in zip(grp["threads"], grp["speedup"]):
            ax.annotate(
                f"{y:.2f}×", (x, y), textcoords="offset points",
                xytext=(0, -14 if y > 2 else 9), ha="center", fontsize=8.3, color=PALETTE["navy"],
                fontweight="semibold",
            )
    ax.set_xticks(threads_sorted)
    ax.set_xlabel("Số luồng OpenMP ($P$)")
    ax.set_ylabel(r"Hệ số tăng tốc $S_P = T_{\mathrm{seq}} / T_P$")
    ax.set_title(r"EXP-02: Hệ số tăng tốc (Speedup) theo số luồng ($N = 10^8$)")
    ax.set_ylim(bottom=0, top=max(threads_sorted) * 1.1)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(out_dir / "exp02_speedup_vs_threads.png")
    plt.close(fig)

    # 3. Efficiency vs threads
    fig, ax = plt.subplots()
    ax.axhline(100.0, linestyle=":", linewidth=1.8, color=PALETTE["gray"],
               label="Hiệu suất lý tưởng (100%)")
    for sched, grp in par.groupby("schedule"):
        grp = grp.sort_values("threads")
        ax.plot(grp["threads"], grp["efficiency_pct"], marker="D", markersize=6.2, linewidth=2.2,
                color=PALETTE["teal"], label=f"Song song ({sched})")
        for x, y in zip(grp["threads"], grp["efficiency_pct"]):
            offset_y = -15 if y > 88 else 9
            ax.annotate(
                f"{y:.1f}%", (x, y), textcoords="offset points",
                xytext=(0, offset_y), ha="center", fontsize=8.3, color=PALETTE["teal"],
                fontweight="semibold",
            )
    ax.set_xticks(threads_sorted)
    ax.set_ylim(bottom=0, top=max(115.0, float(par["efficiency_pct"].max()) * 1.15))
    ax.set_xlabel("Số luồng OpenMP ($P$)")
    ax.set_ylabel(r"Hiệu suất song song $E_P = S_P / P$ (%)")
    ax.set_title(r"EXP-02: Hiệu suất song song (Efficiency) theo số luồng ($N = 10^8$)")
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(out_dir / "exp02_efficiency_vs_threads.png")
    plt.close(fig)


def plot_exp03(summary: pd.DataFrame, out_dir: Path) -> None:
    sub = summary[summary["experiment"] == "EXP03"]
    if sub.empty:
        return
    sub = sub.copy()
    sub["label"] = sub.apply(
        lambda r: "static" if r["schedule"] == "static" else f"dynamic\n(chunk={int(r['chunk_size'])})",
        axis=1,
    )
    sub = sub.groupby(["label", "schedule", "chunk_size", "threads", "total_candidates"], as_index=False).agg(
        time_median=("time_median", "median"),
        time_min=("time_min", "min"),
        time_max=("time_max", "max"),
    ).sort_values(["schedule", "chunk_size"], ascending=[False, True])

    fig, ax = plt.subplots()
    x = np.arange(len(sub))
    colors = [PALETTE["navy"] if s == "static" else PALETTE["orange"] for s in sub["schedule"]]
    bars = ax.bar(
        x, sub["time_median"], width=0.58,
        yerr=[sub["time_median"] - sub["time_min"], sub["time_max"] - sub["time_median"]],
        capsize=4, color=colors, alpha=0.92, edgecolor="white", linewidth=0.8,
    )
    for rect, med, hi in zip(bars, sub["time_median"], sub["time_max"]):
        ax.text(
            rect.get_x() + rect.get_width() / 2.0,
            hi + sub["time_max"].max() * 0.025,
            f"{med:.2f} s",
            ha="center", va="bottom", fontsize=9.0, fontweight="bold", color="#1E293B",
        )
    ax.set_xticks(x)
    ax.set_xticklabels(sub["label"])
    ax.set_ylabel("Thời gian trung vị (giây) [Min–Max]")
    ax.set_title(r"EXP-03: So sánh lập lịch Static và Dynamic ($N = 10^8, P = 4$)")
    ax.set_ylim(0, sub["time_max"].max() * 1.18)
    fig.tight_layout()
    fig.savefig(out_dir / "exp03_static_vs_dynamic.png")
    plt.close(fig)


def plot_comparison(summary1: pd.DataFrame, summary2: pd.DataFrame, out_dir: Path,
                    label1: str, label2: str) -> None:
    # EXP-02 Speedup & Efficiency comparison
    p1 = summary1[(summary1["experiment"] == "EXP02") & (summary1["algorithm"] == "parallel")].sort_values("threads")
    p2 = summary2[(summary2["experiment"] == "EXP02") & (summary2["algorithm"] == "parallel")].sort_values("threads")
    if not p1.empty and not p2.empty:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.9))
        all_t = sorted(set(p1["threads"].astype(int)).union(set(p2["threads"].astype(int))))

        ax1.plot(all_t, all_t, linestyle=":", color=PALETTE["gray"], linewidth=1.6, label="Lý tưởng ($S_P = P$)")
        ax1.plot(p1["threads"], p1["speedup"], marker="o", markersize=6.2, linewidth=2.2,
                 color=PALETTE["navy"], label=label1)
        ax1.plot(p2["threads"], p2["speedup"], marker="s", markersize=6.0, linewidth=2.2,
                 color=PALETTE["crimson"], label=label2)
        for x, y in [(p1["threads"].iloc[-1], p1["speedup"].iloc[-1])]:
            ax1.annotate(f"{y:.2f}×", (x, y), xytext=(-6, 10), textcoords="offset points",
                         ha="center", fontsize=8.5, color=PALETTE["navy"], fontweight="bold")
        for x, y in [(p2["threads"].iloc[-1], p2["speedup"].iloc[-1])]:
            ax1.annotate(f"{y:.2f}×", (x, y), xytext=(-6, -15), textcoords="offset points",
                         ha="center", fontsize=8.5, color=PALETTE["crimson"], fontweight="bold")
        ax1.set_xticks(all_t)
        ax1.set_xlabel("Số luồng ($P$)")
        ax1.set_ylabel(r"Hệ số tăng tốc $S_P$")
        ax1.set_title(r"So sánh Speedup (EXP-02, $N = 10^8$)")
        ax1.legend(loc="upper left", fontsize=8.3)

        ax2.axhline(100.0, linestyle=":", color=PALETTE["gray"], linewidth=1.6, label="Lý tưởng (100%)")
        ax2.plot(p1["threads"], p1["efficiency_pct"], marker="o", markersize=6.2, linewidth=2.2,
                 color=PALETTE["navy"], label=label1)
        ax2.plot(p2["threads"], p2["efficiency_pct"], marker="s", markersize=6.0, linewidth=2.2,
                 color=PALETTE["crimson"], label=label2)
        for x, y in [(p1["threads"].iloc[-1], p1["efficiency_pct"].iloc[-1])]:
            ax2.annotate(f"{y:.1f}%", (x, y), xytext=(0, 9), textcoords="offset points",
                         ha="center", fontsize=8.5, color=PALETTE["navy"], fontweight="bold")
        for x, y in [(p2["threads"].iloc[-1], p2["efficiency_pct"].iloc[-1])]:
            ax2.annotate(f"{y:.1f}%", (x, y), xytext=(-4, 9), textcoords="offset points",
                         ha="center", fontsize=8.5, color=PALETTE["crimson"], fontweight="bold")
        ax2.set_xticks(all_t)
        ax2.set_ylim(0, max(118.0, float(max(p1["efficiency_pct"].max(), p2["efficiency_pct"].max())) * 1.12))
        ax2.set_xlabel("Số luồng ($P$)")
        ax2.set_ylabel("Hiệu suất (%)")
        ax2.set_title(r"So sánh Efficiency (EXP-02, $N = 10^8$)")
        ax2.legend(loc="lower left", fontsize=8.3)

        fig.tight_layout()
        fig.savefig(out_dir / "compare_exp02_laptop1_vs_laptop2.png")
        plt.close(fig)

    # EXP-03 Static vs Dynamic comparison
    e1 = summary1[summary1["experiment"] == "EXP03"].copy()
    e2 = summary2[summary2["experiment"] == "EXP03"].copy()
    if not e1.empty and not e2.empty:
        order = [("static", 0), ("dynamic", 1), ("dynamic", 16), ("dynamic", 64), ("dynamic", 256)]
        labels = ["static", "dyn(1)", "dyn(16)", "dyn(64)", "dyn(256)"]
        v1, v2 = [], []
        for sched, ch in order:
            r1 = e1[(e1["schedule"] == sched) & (e1["chunk_size"] == ch)]
            r2 = e2[(e2["schedule"] == sched) & (e2["chunk_size"] == ch)]
            v1.append(float(r1["time_median"].median()) if not r1.empty else np.nan)
            v2.append(float(r2["time_median"].median()) if not r2.empty else np.nan)

        fig, ax = plt.subplots(figsize=(9.2, 5.0))
        x = np.arange(len(labels))
        w = 0.36
        b1 = ax.bar(x - w / 2, v1, w, color=PALETTE["navy"], label=label1)
        b2 = ax.bar(x + w / 2, v2, w, color=PALETTE["crimson"], label=label2)
        for rect in list(b1) + list(b2):
            h = rect.get_height()
            if np.isfinite(h):
                ax.text(rect.get_x() + rect.get_width() / 2.0, h + 0.35,
                        f"{h:.2f} s", ha="center", va="bottom", fontsize=8.0, fontweight="semibold")
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylabel("Thời gian trung vị (giây)")
        ax.set_title(r"So sánh EXP-03: Static vs Dynamic ($N = 10^8, P = 4$) trên hai nền tảng")
        ax.set_ylim(0, max(np.nanmax(v1), np.nanmax(v2)) * 1.18)
        ax.legend(loc="upper right", fontsize=8.8)
        fig.tight_layout()
        fig.savefig(out_dir / "compare_exp03_laptop1_vs_laptop2.png")
        plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description="Tổng hợp thống kê và vẽ biểu đồ benchmark.")
    parser.add_argument("--csv", default="results/benchmark.csv")
    parser.add_argument("--summary", default="results/summary_metrics.csv")
    parser.add_argument("--out-dir", default="results/plots")
    parser.add_argument("--compare-csv", default=None, help="CSV của máy đối chứng để vẽ biểu đồ so sánh.")
    parser.add_argument("--label1", default="Máy 1: i5-12450HX (Clang/LLVM libomp, 12T)")
    parser.add_argument("--label2", default="Máy 2: Ultra 7 155H (GCC 16.2/GNU libgomp, 22T)")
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

    if args.compare_csv:
        try:
            df2 = load_and_validate(Path(args.compare_csv))
            summary2 = summarize_metrics(df2)
            plot_comparison(summary, summary2, Path(args.out_dir), args.label1, args.label2)
            print(f"[OK] Đã tạo biểu đồ đối chứng từ {args.compare_csv}")
        except Exception as exc:
            print(f"[WARN] Không thể vẽ biểu đồ đối chứng: {exc}", file=sys.stderr)

    print(summary.to_string(index=False))
    print(f"\n[OK] Đã lưu {args.summary} và biểu đồ tại {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
