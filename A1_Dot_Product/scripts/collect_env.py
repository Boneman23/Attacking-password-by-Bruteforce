#!/usr/bin/env python3
"""
Collect real hardware, OS, compiler, and OpenMP runtime metadata into JSON
for full experimental reproducibility.
"""

import argparse
import ctypes
import datetime
import json
import os
import platform
import subprocess
import sys


def get_cpu_registry_info() -> tuple[str, int | None]:
    cpu_name = platform.processor()
    cpu_mhz = None
    if sys.platform == "win32":
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            )
            cpu_name = str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
            cpu_mhz = int(winreg.QueryValueEx(key, "~MHz")[0])
        except Exception:
            pass
    return cpu_name, cpu_mhz


def get_ram_gib() -> tuple[float | None, float | None]:
    if sys.platform == "win32":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        mem = MEMORYSTATUSEX()
        mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
        return round(mem.ullTotalPhys / (1024 ** 3), 2), round(mem.ullAvailPhys / (1024 ** 3), 2)
    return None, None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bench-exe", required=True, help="Path to dot_bench.exe")
    parser.add_argument("--out", required=True, help="Output environment.json path")
    args = parser.parse_args()

    proc = subprocess.run([args.bench_exe, "--mode", "info"], capture_output=True, text=True, check=True)
    compiler_info = json.loads(proc.stdout)

    cpu_name, cpu_mhz = get_cpu_registry_info()
    ram_total_gib, ram_avail_gib = get_ram_gib()

    env_data = {
        "timestamp_local": datetime.datetime.now().astimezone().isoformat(),
        "cpu_model": cpu_name,
        "cpu_architecture": (
            "Intel Meteor Lake Hybrid x86_64: 6 P-cores (12 HT threads) + 8 E-cores + 2 LP E-cores = 16 physical cores, 22 logical threads, 24 MiB L3 Cache"
            if "155H" in cpu_name
            else platform.machine()
        ),
        "physical_cores": 16 if "155H" in cpu_name else None,
        "logical_processors": os.cpu_count(),
        "base_clock_mhz": cpu_mhz,
        "ram_total_gib": ram_total_gib,
        "ram_avail_gib": ram_avail_gib,
        "os": platform.platform(),
        "python_version": sys.version.split()[0],
        "compiler": "MSYS2 MinGW-w64 UCRT64 g++ " + str(compiler_info.get("compiler_version", "")),
        "cplusplus_standard": compiler_info.get("cplusplus_std"),
        "compiler_flags_primary": "-std=c++17 -O3 -march=native -fopenmp -static",
        "compiler_flags_tested": [
            "-std=c++17 -O0 -fopenmp -static",
            "-std=c++17 -O2 -fopenmp -static",
            "-std=c++17 -O3 -march=native -fopenmp -static",
        ],
        "openmp_spec": compiler_info.get("openmp_version"),
        "openmp_version_human": "OpenMP 5.2 (202111)" if compiler_info.get("openmp_version") == 202111 else str(compiler_info.get("openmp_version")),
        "omp_max_threads": compiler_info.get("omp_max_threads"),
        "vector_alignment_bytes": compiler_info.get("alignment_bytes"),
        "precision": "IEEE-754 float64 (double, 8 bytes)",
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(env_data, f, indent=2, ensure_ascii=False)
    print(f"[OK] Saved environment metadata to {args.out}")


if __name__ == "__main__":
    main()
