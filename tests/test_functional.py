"""
Pengujian 6 Skenario Fungsional (termasuk Kasus Batas) untuk Simulator Cache Memory.
Memenuhi syarat minimum panduan: minimal 6 skenario fungsional termasuk kasus batas.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from cache_sim import (
    AdaptivePrefetchCache,
    DirectMappedCache,
    SetAssociativePrefetchCache,
)


class TestCacheFunctionalScenarios(unittest.TestCase):
    """6 Skenario Uji Fungsional Wajib."""

    def test_01_cold_miss_on_empty_cache(self):
        """Skenario 1: Cold miss pada akses pertama saat cache masih kosong."""
        dm = DirectMappedCache()
        v1 = SetAssociativePrefetchCache()
        v2 = AdaptivePrefetchCache()

        self.assertFalse(dm.access(0x0010), "Akses pertama Direct-Mapped harus miss")
        self.assertFalse(v1.access(0x0010), "Akses pertama Usulan v1 harus miss")
        self.assertFalse(v2.access(0x0010), "Akses pertama Revisi v2 harus miss")
        self.assertEqual(dm.stats.misses, 1)
        self.assertEqual(dm.stats.hits, 0)

    def test_02_cache_hit_same_block(self):
        """Skenario 2: Cache hit saat mengakses ulang alamat dalam blok 16-byte yang sama."""
        for cache in [DirectMappedCache(), SetAssociativePrefetchCache(), AdaptivePrefetchCache()]:
            self.assertFalse(cache.access(0x0020))  # Cold miss (blok 2, offset 0)
            self.assertTrue(cache.access(0x0024))   # Hit (blok 2, offset 4)
            self.assertTrue(cache.access(0x002C))   # Hit (blok 2, offset 12)
            self.assertEqual(cache.stats.hits, 2)
            self.assertEqual(cache.stats.misses, 1)

    def test_03_conflict_miss_and_lru_eviction(self):
        """Skenario 3: Conflict miss di Direct-Mapped vs penyimpanan 2 blok + eviction LRU di 2-Way."""
        # Alamat 0x0000, 0x0400, 0x0800 semuanya memetakan ke Set 0 (jarak kelipatan 1024 byte)
        dm = DirectMappedCache()
        self.assertFalse(dm.access(0x0000))  # Masuk blok A
        self.assertFalse(dm.access(0x0400))  # Mengusir blok A (conflict miss)
        self.assertFalse(dm.access(0x0000))  # Miss lagi karena A tergusur!
        self.assertEqual(dm.stats.evictions, 2)

        # Pada 2-Way (v2), dua blok (0x0000 dan 0x0400) muat bersamaan tanpa saling mengusir
        v2 = AdaptivePrefetchCache()
        self.assertFalse(v2.access(0x0000))  # Masuk way 0 (tick 1)
        self.assertFalse(v2.access(0x0400))  # Masuk way 1 (tick 2)
        self.assertTrue(v2.access(0x0000))   # Hit! Sekarang 0x0000 paling baru (tick 3), 0x0400 jadi LRU
        self.assertFalse(v2.access(0x0800))  # Set penuh -> mengusir LRU (0x0400)
        self.assertTrue(v2.access(0x0000))   # 0x0000 masih ada (Hit)
        self.assertFalse(v2.access(0x0400))  # 0x0400 sudah tergusur LRU (Miss)

    def test_04_boundary_addresses_and_out_of_range(self):
        """Skenario 4 (Kasus Batas): Alamat minimum 0x0000, maksimum 0xFFFF, dan error di luar batas."""
        for cache in [DirectMappedCache(), SetAssociativePrefetchCache(), AdaptivePrefetchCache()]:
            # Batas bawah 0x0000
            self.assertFalse(cache.access(0x0000))
            self.assertTrue(cache.access(0x000F))  # Akhir blok pertama
            # Batas atas 0xFFFF (prefetcher tidak boleh crash atau overflow melewati 0xFFFF)
            self.assertFalse(cache.access(0xFFFF))
            self.assertTrue(cache.access(0xFFF0))  # Awal blok terakhir
            # Di luar batas 16-bit harus ditolak dengan ValueError
            with self.assertRaises(ValueError):
                cache.access(0x10000)
            with self.assertRaises(ValueError):
                cache.access(-1)

    def test_05_prefetcher_trigger_always_on_vs_adaptive(self):
        """Skenario 5: Perbedaan pemicu prefetcher Always-On (v1) vs Adaptive (v2)."""
        # Pada v1 (Always-On), akses blok 0 langsung mem-prefetch blok 1
        v1 = SetAssociativePrefetchCache()
        self.assertFalse(v1.access(0x0000))  # Miss blok 0 -> prefetch blok 1 (0x0010)
        self.assertEqual(v1.stats.prefetches_issued, 1)
        self.assertTrue(v1.access(0x0010))   # Langsung HIT berkat prefetch!
        self.assertEqual(v1.stats.useful_prefetches, 1)

        # Pada v2 (Adaptive, threshold=2), akses acak tidak memicu prefetch;
        # baru aktif setelah 2 transisi blok sekuensial berturut-turut
        v2 = AdaptivePrefetchCache(confidence_threshold=2)
        self.assertFalse(v2.access(0x0000))  # Blok 0 (conf=0) -> tidak prefetch
        self.assertEqual(v2.stats.prefetches_issued, 0)
        self.assertFalse(v2.access(0x0010))  # Blok 1 (conf=1) -> belum prefetch
        self.assertEqual(v2.stats.prefetches_issued, 0)
        self.assertFalse(v2.access(0x0020))  # Blok 2 (conf=2) -> MULAI prefetch blok 3 (0x0030)
        self.assertEqual(v2.stats.prefetches_issued, 1)
        self.assertTrue(v2.access(0x0030))   # Blok 3 langsung HIT berkat adaptive prefetch!
        # Lompat acak ke blok 100 -> confidence langsung turun ke 0, tidak ada prefetch baru
        prev_prefetches = v2.stats.prefetches_issued
        self.assertFalse(v2.access(0x0640))
        self.assertEqual(v2.stats.prefetches_issued, prev_prefetches)

    def test_06_cache_reset_controlled_initial_state(self):
        """Skenario 6: Reset/flush cache menjamin kondisi awal terkontrol sebelum eksperimen baru."""
        v2 = AdaptivePrefetchCache()
        v2.access(0x0000)
        v2.access(0x0010)
        v2.access(0x0020)
        self.assertGreater(v2.stats.total_accesses, 0)

        v2.reset()
        self.assertEqual(v2.stats.total_accesses, 0)
        self.assertEqual(v2.stats.hits, 0)
        self.assertEqual(v2.stats.misses, 0)
        self.assertEqual(v2.stats.prefetches_issued, 0)
        self.assertEqual(v2.seq_confidence, 0)
        # Alamat yang sebelumnya ada di cache harus kembali cold miss setelah reset
        self.assertFalse(v2.access(0x0000))


if __name__ == "__main__":
    unittest.main(verbosity=2)
