"""
Skrip Eksekusi Eksperimen Kinerja & Pembuatan Grafik Perbandingan.
Membandingkan Baseline (Direct-Mapped), Usulan v1 (2-Way + Always-On Prefetch),
dan Revisi v2 (2-Way + Adaptive Prefetch) pada 3 workload terkontrol.
"""

import csv
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cache_sim import (
    AdaptivePrefetchCache,
    DirectMappedCache,
    SetAssociativePrefetchCache,
)
from generate_workloads import load_workload


def main() -> None:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "config.json"), "r", encoding="utf-8") as f:
        cfg = json.load(f)

    workloads = [
        ("Sekuensial", os.path.join(root, "workloads", "workload_sequential.txt")),
        ("Acak (Random)", os.path.join(root, "workloads", "workload_random.txt")),
        ("Strided / Thrashing", os.path.join(root, "workloads", "workload_strided.txt")),
    ]

    caches = [
        DirectMappedCache(
            cache_size_bytes=cfg["cache_size_bytes"],
            block_size_bytes=cfg["block_size_bytes"],
            address_bits=cfg["address_bits"],
            hit_latency_cycles=cfg["hit_latency_direct_mapped_cycles"],
            miss_penalty_cycles=cfg["miss_penalty_cycles"],
        ),
        SetAssociativePrefetchCache(
            cache_size_bytes=cfg["cache_size_bytes"],
            block_size_bytes=cfg["block_size_bytes"],
            address_bits=cfg["address_bits"],
            hit_latency_cycles=cfg["hit_latency_2way_cycles"],
            miss_penalty_cycles=cfg["miss_penalty_cycles"],
        ),
        AdaptivePrefetchCache(
            cache_size_bytes=cfg["cache_size_bytes"],
            block_size_bytes=cfg["block_size_bytes"],
            address_bits=cfg["address_bits"],
            hit_latency_cycles=cfg["hit_latency_2way_cycles"],
            miss_penalty_cycles=cfg["miss_penalty_cycles"],
            confidence_threshold=cfg["prefetch_confidence_threshold"],
        ),
    ]

    results_dir = os.path.join(root, "results")
    os.makedirs(results_dir, exist_ok=True)

    all_rows = []
    for wl_name, wl_path in workloads:
        addresses = load_workload(wl_path)
        for cache in caches:
            stats = cache.run_workload(addresses)
            row = {"workload": wl_name}
            row.update(stats.to_dict())
            all_rows.append(row)

    # Biaya relatif hardware
    hw_costs = {}
    for cache in caches:
        hw_costs[cache.design_name] = cache.hardware_cost()

    # Simpan CSV
    csv_path = os.path.join(results_dir, "metrics.csv")
    fieldnames = list(all_rows[0].keys())
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    # Simpan JSON lengkap
    json_path = os.path.join(results_dir, "metrics.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {"config": cfg, "hardware_costs": hw_costs, "experiments": all_rows},
            f,
            indent=2,
        )

    # Cetak ringkasan rapi ke stdout
    print("=== RINGKASAN HASIL EKSPERIMEN ===")
    for r in all_rows:
        print(
            f"{r['workload']:20s} | {r['design_name']:38s} | "
            f"HitRate: {r['hit_rate_pct']:6.2f}% | AMAT: {r['amat_cycles']:6.3f} cyc | "
            f"Prefetch: {r['prefetches_issued']:4d} | MemFetch: {r['total_memory_fetches']:4d}"
        )
    print("\n=== BIAYA RELATIF PERANGKAT KERAS ===")
    for name, cost in hw_costs.items():
        print(f"{name:38s} | {cost}")

    # Buat grafik perbandingan (gaya akademik bersih)
    plt.rcParams["font.family"] = "DejaVu Serif"
    plt.rcParams["axes.edgecolor"] = "#333333"
    plt.rcParams["axes.linewidth"] = 0.8

    wl_labels = [w[0] for w in workloads]
    design_labels = [
        "Baseline\n(Direct-Mapped)",
        "Usulan v1\n(2-Way + Always-On)",
        "Revisi v2\n(2-Way + Adaptive)",
    ]
    design_keys = [c.design_name for c in caches]
    colors = ["#4A5568", "#2B6CB0", "#2F855A"]

    def plot_metric(metric_key: str, ylabel: str, title: str, out_file: str, ylim=None):
        x = np.arange(len(wl_labels))
        width = 0.25
        fig, ax = plt.subplots(figsize=(8.5, 4.6), dpi=200)
        for idx, dkey in enumerate(design_keys):
            vals = [
                next(r[metric_key] for r in all_rows if r["workload"] == wl and r["design_name"] == dkey)
                for wl in wl_labels
            ]
            bars = ax.bar(x + (idx - 1) * width, vals, width, label=design_labels[idx].replace("\n", " "), color=colors[idx], edgecolor="#1A202C", linewidth=0.6)
            for bar, v in zip(bars, vals):
                fmt = f"{v:.1f}%" if metric_key == "hit_rate_pct" else (f"{v:.2f}" if metric_key == "amat_cycles" else f"{int(v)}")
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    bar.get_height() + (max(vals) * 0.02 if max(vals) > 0 else 0.5),
                    fmt,
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                    fontweight="bold",
                    color="#000000",
                )
        ax.set_ylabel(ylabel, fontsize=10, fontweight="bold", color="#000000")
        ax.set_title(title, fontsize=11.5, fontweight="bold", color="#000000", pad=12)
        ax.set_xticks(x)
        ax.set_xticklabels(wl_labels, fontsize=10, color="#000000")
        if ylim:
            ax.set_ylim(*ylim)
        ax.yaxis.grid(True, linestyle="--", alpha=0.4, color="#718096")
        ax.set_axisbelow(True)
        ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E0", fontsize=8.5, loc="best")
        plt.tight_layout()
        plt.savefig(os.path.join(results_dir, out_file), dpi=200)
        plt.close(fig)

    plot_metric(
        "hit_rate_pct",
        "Hit Rate (%)",
        "Perbandingan Hit Rate: Baseline vs Usulan v1 vs Revisi v2",
        "chart_hit_rate.png",
        ylim=(0, 112),
    )
    plot_metric(
        "amat_cycles",
        "AMAT (Siklus Model)",
        "Perbandingan Latensi Rata-Rata (AMAT): Baseline vs Usulan v1 vs Revisi v2",
        "chart_amat.png",
        ylim=(0, 24),
    )
    plot_metric(
        "total_memory_fetches",
        "Total Pengambilan Blok dari Memori Utama",
        "Perbandingan Beban Trafik Memori (Demand Miss + Prefetch)",
        "chart_memory_traffic.png",
    )


if __name__ == "__main__":
    main()
