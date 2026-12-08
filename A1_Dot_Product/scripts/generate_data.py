#!/usr/bin/env python3
"""
Generate reproducible small text datasets or large binary vector datasets
compatible with dot_bench.exe (--mode file --format text|binary).
"""

import argparse
import os
import struct
import numpy as np


def generate_dataset(n: int, seed: int, fmt: str, out_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    rng = np.random.default_rng(seed)
    a = rng.uniform(-1.0, 1.0, size=n).astype(np.float64)
    b = rng.uniform(-1.0, 1.0, size=n).astype(np.float64)

    if fmt == "binary":
        with open(out_path, "wb") as f:
            f.write(struct.pack("<Q", n))
            f.write(a.tobytes(order="C"))
            f.write(b.tobytes(order="C"))
        size_mb = os.path.getsize(out_path) / (1024.0 * 1024.0)
        print(f"[OK] Wrote binary dataset N={n} ({size_mb:.2f} MiB) to {out_path}")
    else:
        # Compute high-precision reference dot product using float128/longdouble or math.fsum
        import math
        expected = math.fsum(float(x) * float(y) for x, y in zip(a, b))
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"# Generated deterministic dataset (seed={seed})\n")
            f.write(f"{n} {expected:.17g}\n")
            for x, y in zip(a, b):
                f.write(f"{x:.17g} {y:.17g}\n")
        print(f"[OK] Wrote text dataset N={n} (expected={expected:.12g}) to {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate vector datasets for dot product benchmarks.")
    parser.add_argument("--n", type=int, default=1000000, help="Number of elements per vector")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--format", choices=["text", "binary"], default="binary", help="Output file format")
    parser.add_argument("--out", type=str, required=True, help="Output file path")
    args = parser.parse_args()

    generate_dataset(args.n, args.seed, args.format, args.out)


if __name__ == "__main__":
    main()
