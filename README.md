# Simulasi dan Optimasi Subsistem Cache Memory (Python)

**Project Akhir Mata Kuliah Organisasi dan Arsitektur Komputer**  
Program Studi Informatika — Fakultas Teknik — Universitas Bengkulu — Organisasi Dan Arsitektur Komputer

## 1. Ringkasan Proyek
Proyek ini merancang, mensimulasikan, menguji, dan merevisi subsistem **Cache Memory (1 KB, blok 16 byte)** menggunakan Python standar untuk mengevaluasi *trade-off* antara kinerja (*Hit Rate*, AMAT), beban trafik memori (*memory fetches*), dan biaya relatif perangkat keras pada tiga beban kerja (*workload*) terkontrol.

Tiga desain yang dibandingkan secara terkontrol:
1. **Baseline (`DirectMappedCache`)**: Cache pemetaan langsung (1-way, 64 baris, 1 komparator, hit latency 1,0 siklus).
2. **Desain Usulan v1 (`SetAssociativePrefetchCache`)**: 2-Way Set-Associative Cache (32 set, LRU, 2 komparator, hit latency 1,1 siklus) + **Always-On Next-Line Prefetcher**.
3. **Desain Revisi v2 (`AdaptivePrefetchCache`)**: 2-Way Set-Associative Cache (LRU) + **Adaptive Next-Line Prefetcher** dengan *2-bit saturating confidence counter* (aktif hanya setelah terdeteksi 2 transisi blok sekuensial berturut-turut) untuk mencegah lonjakan trafik memori (*over-prefetching*) pada pola akses acak.

## 2. Struktur Direktori
```
orkom_cache_project/
├── config.json                     # Parameter simulasi terkontrol
├── README.md                       # Dokumentasi proyek & panduan reproduksi
├── src/
│   ├── cache_sim.py                # Implementasi Baseline, Usulan v1, dan Revisi v2
│   ├── generate_workloads.py       # Generator deterministik 3 workload (seed=42)
│   ├── run_experiments.py          # Eksekusi eksperimen & pembuat grafik metrik
│   └── generate_diagrams.py        # Generator diagram blok arsitektur
├── tests/
│   └── test_functional.py          # 6 skenario uji fungsional (termasuk kasus batas)
├── workloads/
│   ├── workload_sequential.txt     # 1.000 alamat akses sekuensial (stride 4 byte)
│   ├── workload_random.txt         # 1.000 alamat akses acak 80/20 (working set 2 KB)
│   └── workload_strided.txt        # 1.000 alamat akses strided/thrashing (jarak 1.024 byte)
├── results/
│   ├── functional_test_log.txt     # Bukti kelulusan 6/6 skenario uji fungsional
│   ├── metrics.csv                 # Tabel hasil eksperimen (CSV)
│   ├── metrics.json                # Hasil eksperimen & biaya relatif hardware (JSON)
│   ├── chart_hit_rate.png          # Grafik perbandingan Hit Rate (%)
│   ├── chart_amat.png              # Grafik perbandingan AMAT (siklus model)
│   └── chart_memory_traffic.png    # Grafik perbandingan beban trafik memori utama
└── docs/
    └── diagram_blok_arsitektur.png # Diagram blok Baseline vs Usulan v1/v2
```

## 3. Cara Menjalankan Ulang (Reproducibility)
Pastikan Python 3 (`>= 3.8`) dan `matplotlib` + `numpy` terpasang:

```bash
# 1. (Opsional) Pasang library grafik jika belum ada
pip install matplotlib numpy

# 2. Generate ulang 3 workload terkontrol (deterministik, seed=42)
python3 src/generate_workloads.py

# 3. Jalankan 6 skenario uji fungsional (harus lulus 6/6 OK)
python3 tests/test_functional.py

# 4. Jalankan eksperimen 3 workload & buat ulang tabel + grafik
python3 src/run_experiments.py

# 5. Buat ulang diagram blok arsitektur
python3 src/generate_diagrams.py
```

## 4. Ringkasan Hasil Eksperimen Terverifikasi
| Workload | Desain | Hit Rate (%) | AMAT (Siklus) | Prefetch | Total MemFetch |
|---|---|---:|---:|---:|---:|
| Sekuensial | Baseline (Direct-Mapped) | 75,00% | 6,000 | 0 | 250 |
| Sekuensial | Usulan v1 (Always-On) | 99,90% | 1,120 | 250 | 251 |
| Sekuensial | Revisi v2 (Adaptive) | 99,70% | 1,160 | 248 | 251 |
| Acak (Random) | Baseline (Direct-Mapped) | 46,00% | 11,800 | 0 | 540 |
| Acak (Random) | Usulan v1 (Always-On) | 49,80% | 11,140 | 507 | 1.009 |
| Acak (Random) | Revisi v2 (Adaptive) | 47,90% | 11,520 | 0 | 521 |
| Strided / Thrashing | Baseline (Direct-Mapped) | 0,00% | 21,000 | 0 | 1.000 |
| Strided / Thrashing | Usulan v1 (Always-On) | 99,80% | 1,140 | 32 | 34 |
| Strided / Thrashing | Revisi v2 (Adaptive) | 96,80% | 1,740 | 0 | 32 |

**Temuan Utama:** Revisi v2 (*Adaptive Prefetcher*) hanya menambah **14 bit** metadata kontrol dibanding v1 (total 570 bit vs 556 bit), namun memangkas beban trafik memori utama pada workload Acak sebesar **48,4%** (dari 1.009 blok turun menjadi 521 blok) dengan tetap mempertahankan Hit Rate **99,70%** pada workload Sekuensial dan **96,80%** pada workload Strided/Thrashing.

## 5. Tim Pengembang & Kontributor
| Nama Lengkap | NPM | Peran Utama | Kontribusi |
|---|---|---|---|
| **Fainaya Fadillah** | **G1A025064** | Architecture Designer | Spesifikasi *workload*, diagram blok arsitektur, alternatif desain, & *baseline* |
| **Alysa Kirana Desmaha Rani** | **G1A025066** | Simulation Engineer | Implementasi model usulan v1 & revisi v2 (`cache_sim.py`), generator *workload*, & uji fungsional |
| **Thoriq Sulthan Hafizh Satria** | **G1A025076** | **Performance Analyst** | Eksperimen 3 *workload*, metrik & 3 grafik perbandingan, koordinasi *peer review*, & penyuntingan laporan |
