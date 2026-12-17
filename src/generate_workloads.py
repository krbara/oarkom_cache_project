"""
Generator 3 Workload Terkontrol untuk Eksperimen Cache Memory.
Setiap workload menghasilkan 1.000 alamat memori (16-bit) secara deterministik.
"""

import json
import os
import random
from typing import List


def generate_sequential(length: int = 1000, stride_bytes: int = 4) -> List[int]:
    """Workload 1: Akses sekuensial (simulasi pembacaan elemen array 32-bit berurutan)."""
    return [(i * stride_bytes) & 0xFFFF for i in range(length)]


def generate_random(
    length: int = 1000,
    working_set_blocks: int = 128,
    block_size_bytes: int = 16,
    seed: int = 42,
) -> List[int]:
    """
    Workload 2: Akses acak (random) dengan working set 2 KB (128 blok = 2x ukuran cache 1 KB)
    dan distribusi 80/20 (hot-cold temporal locality, pola umum aplikasi nyata).
    Pada skenario ini, prefetcher always-on akan memuat blok tetangga yang jarang diakses
    sehingga memicu cache pollution dan lonjakan trafik memori utama.
    """
    rng = random.Random(seed)
    # 32 blok panas (hot) yang sering diakses + 96 blok dingin (cold) tersebar berjauhan
    hot_blocks = [i * 4 for i in range(32)]  # Berjarak 4 blok agar blok N+1 adalah blok dingin
    cold_blocks = [b for b in range(working_set_blocks) if b not in hot_blocks]
    addresses: List[int] = []
    for _ in range(length):
        if rng.random() < 0.80:
            block = rng.choice(hot_blocks)
        else:
            block = rng.choice(cold_blocks)
        word_offset = rng.choice([0, 4, 8, 12])
        addr = (block * block_size_bytes) + word_offset
        addresses.append(addr)
    return addresses


def generate_strided_thrashing(
    length: int = 1000, cache_size_bytes: int = 1024
) -> List[int]:
    """
    Workload 3: Akses strided / thrashing.
    Mengakses pasangan alamat yang terpaut tepat 1.024 byte (ukuran cache), sehingga
    selalu memetakan ke indeks yang sama pada Direct-Mapped Cache (conflict miss tinggi),
    sementara 2-Way Set-Associative mampu menampung keduanya secara bersamaan.
    """
    addresses: List[int] = []
    # 16 pasang alamat yang masing-masing berjarak 1024 byte (indeks identik di Direct-Mapped)
    base_offsets = [i * 16 for i in range(16)]
    for i in range(length):
        pair_idx = (i // 2) % len(base_offsets)
        bank = i % 2  # 0 atau 1 -> jarak tepat cache_size_bytes (1024)
        addr = base_offsets[pair_idx] + (bank * cache_size_bytes)
        addresses.append(addr)
    return addresses


def save_workload(filepath: str, addresses: List[int]) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        for addr in addresses:
            f.write(f"0x{addr:04X}\n")


def load_workload(filepath: str) -> List[int]:
    with open(filepath, "r", encoding="utf-8") as f:
        return [int(line.strip(), 16) for line in f if line.strip()]


def main() -> None:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "config.json"), "r", encoding="utf-8") as f:
        cfg = json.load(f)

    length = cfg["workload_length"]
    cache_size = cfg["cache_size_bytes"]
    block_size = cfg["block_size_bytes"]
    seed = cfg["random_seed"]

    workloads_dir = os.path.join(root, "workloads")
    save_workload(
        os.path.join(workloads_dir, "workload_sequential.txt"),
        generate_sequential(length=length),
    )
    save_workload(
        os.path.join(workloads_dir, "workload_random.txt"),
        generate_random(
            length=length,
            working_set_blocks=(cache_size // block_size) * 2,
            block_size_bytes=block_size,
            seed=seed,
        ),
    )
    save_workload(
        os.path.join(workloads_dir, "workload_strided.txt"),
        generate_strided_thrashing(length=length, cache_size_bytes=cache_size),
    )
    print(f"Berhasil menghasilkan 3 file workload (masing-masing {length} alamat) di {workloads_dir}")


if __name__ == "__main__":
    main()
