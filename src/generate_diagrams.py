"""
Pembuat Diagram Blok Arsitektur Cache Memory (Baseline vs Desain Usulan v1/v2)
menggunakan matplotlib patches agar rapi, beresolusi tinggi, dan siap dimasukkan ke laporan.
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


def draw_box(ax, x, y, w, h, text, fc="#FFFFFF", ec="#000000", fontsize=8.5, bold=False):
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.06",
        facecolor=fc,
        edgecolor=ec,
        linewidth=1.1,
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        fontweight="bold" if bold else "normal",
        color="#000000",
    )


def draw_arrow(ax, x1, y1, x2, y2, label=""):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(arrowstyle="->", color="#000000", lw=1.1),
    )
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.08, label, ha="center", va="bottom", fontsize=7.5, color="#000000")


def main() -> None:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    docs_dir = os.path.join(root, "docs")
    os.makedirs(docs_dir, exist_ok=True)

    plt.rcParams["font.family"] = "DejaVu Serif"
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 7.6), dpi=220)

    # --- Panel 1: Baseline (Direct-Mapped Cache) ---
    ax1.set_xlim(0, 10)
    ax1.set_ylim(0, 3.6)
    ax1.axis("off")
    ax1.set_title(
        "A. Arsitektur Baseline: Direct-Mapped Cache (1 KB, Blok 16 Byte, 64 Baris)",
        fontsize=10.5,
        fontweight="bold",
        color="#000000",
        loc="left",
        pad=6,
    )

    draw_box(ax1, 0.2, 2.5, 2.8, 0.7, "Alamat CPU (16-bit)\n[ Tag: 6 | Index: 6 | Offset: 4 ]", fc="#F7FAFC", bold=True)
    draw_box(ax1, 3.8, 2.35, 2.4, 0.9, "Array Cache (64 Baris)\n[ Valid | Tag (6b) | Data (16B) ]", fc="#EDF2F7")
    draw_box(ax1, 3.8, 0.9, 2.4, 0.75, "1x Komparator Tag\n(Tag CPU == Tag Baris?)", fc="#FFFFFF")
    draw_box(ax1, 7.1, 2.4, 2.5, 0.75, "Logika Hit / Miss\nHit: 1,0 siklus | Miss: +20 siklus", fc="#F7FAFC", bold=True)
    draw_box(ax1, 7.1, 0.9, 2.5, 0.75, "Memori Utama\n(Ambil 1 Blok 16 Byte saat Miss)", fc="#EDF2F7")

    draw_arrow(ax1, 3.0, 2.85, 3.8, 2.85, "Index (6b)")
    draw_arrow(ax1, 1.6, 2.5, 1.6, 1.27)
    draw_arrow(ax1, 1.6, 1.27, 3.8, 1.27, "Tag (6b)")
    draw_arrow(ax1, 5.0, 2.35, 5.0, 1.65, "Tag & Valid")
    draw_arrow(ax1, 6.2, 1.27, 6.7, 1.27)
    draw_arrow(ax1, 6.7, 1.27, 6.7, 2.77)
    draw_arrow(ax1, 6.7, 2.77, 7.1, 2.77)
    draw_arrow(ax1, 8.35, 2.4, 8.35, 1.65, "Jika Miss")

    # --- Panel 2: Desain Usulan v1 & Revisi v2 ---
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 4.2)
    ax2.axis("off")
    ax2.set_title(
        "B. Arsitektur Usulan (v1) & Revisi (v2): 2-Way Set-Associative (LRU) + Adaptive Next-Line Prefetcher",
        fontsize=10.5,
        fontweight="bold",
        color="#000000",
        loc="left",
        pad=6,
    )

    draw_box(ax2, 0.2, 3.0, 2.8, 0.75, "Alamat CPU (16-bit)\n[ Tag: 7 | Index: 5 | Offset: 4 ]", fc="#F7FAFC", bold=True)
    draw_box(ax2, 3.6, 3.1, 2.3, 0.65, "Way 0 (32 Set)\n[ V | Tag (7b) | Data (16B) ]", fc="#EDF2F7")
    draw_box(ax2, 3.6, 2.25, 2.3, 0.65, "Way 1 (32 Set) + Bit LRU\n[ V | Tag (7b) | Data (16B) ]", fc="#EDF2F7")
    draw_box(ax2, 6.5, 2.65, 1.6, 0.8, "2x Komparator\n+ Mux Way\n(Hit: 1,1 cyc)", fc="#FFFFFF", bold=True)
    draw_box(ax2, 8.5, 2.65, 1.3, 0.8, "Hit / Miss\n& Update\nLRU", fc="#F7FAFC", bold=True)

    # Blok Prefetcher (Revisi v2)
    draw_box(
        ax2,
        0.2,
        0.55,
        5.7,
        1.15,
        "Modul Adaptive Next-Line Prefetcher (Kontribusi Orisinal v1 -> Revisi v2)\n"
        "- v1 (Always-On): Selalu prefetch Blok (N + 1) -> rawan cache pollution di workload acak.\n"
        "- v2 (Revisi Adaptive): Bandingkan Blok Saat Ini vs Last_Block_Addr + 2-bit Confidence Counter.\n"
        "  Prefetch Blok (N + 1) HANYA jika Confidence >= 2 (pola sekuensial terkonfirmasi).",
        fc="#F0FFF4",
        ec="#000000",
        fontsize=7.8,
    )
    draw_box(ax2, 6.5, 0.7, 3.3, 0.85, "Memori Utama\nDemand Fetch (saat Miss) &\nPrefetch Blok (N+1) saat Aktif", fc="#EDF2F7")

    draw_arrow(ax2, 3.0, 3.42, 3.6, 3.42, "Index (5b)")
    draw_arrow(ax2, 3.0, 3.15, 3.6, 2.58)
    draw_arrow(ax2, 5.9, 3.42, 6.5, 3.15)
    draw_arrow(ax2, 5.9, 2.58, 6.5, 2.95)
    draw_arrow(ax2, 8.1, 3.05, 8.5, 3.05)
    draw_arrow(ax2, 1.6, 3.0, 1.6, 1.7, "Block Addr (12b)")
    draw_arrow(ax2, 5.9, 1.12, 6.5, 1.12, "Req Prefetch")
    draw_arrow(ax2, 9.15, 2.65, 9.15, 1.55, "Jika Miss")

    plt.tight_layout(pad=1.5)
    out_path = os.path.join(docs_dir, "diagram_blok_arsitektur.png")
    plt.savefig(out_path, dpi=220)
    plt.close(fig)
    print(f"Diagram blok tersimpan di {out_path}")


if __name__ == "__main__":
    main()
