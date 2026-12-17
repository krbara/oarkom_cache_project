"""
Simulasi Subsistem Cache Memory — Project Akhir Organisasi & Arsitektur Komputer
Membandingkan tiga desain arsitektural:
1. Baseline : Direct-Mapped Cache
2. Usulan v1: 2-Way Set-Associative Cache (LRU) + Always-On Next-Line Prefetcher
3. Revisi v2: 2-Way Set-Associative Cache (LRU) + Adaptive Next-Line Prefetcher
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class CacheStats:
    design_name: str
    total_accesses: int = 0
    hits: int = 0
    misses: int = 0
    prefetches_issued: int = 0
    useful_prefetches: int = 0
    evictions: int = 0
    hit_latency_cycles: float = 1.0
    miss_penalty_cycles: float = 20.0

    @property
    def hit_rate_pct(self) -> float:
        if self.total_accesses == 0:
            return 0.0
        return (self.hits / self.total_accesses) * 100.0

    @property
    def miss_rate(self) -> float:
        if self.total_accesses == 0:
            return 0.0
        return self.misses / self.total_accesses

    @property
    def amat_cycles(self) -> float:
        """Average Memory Access Time (dalam siklus model)."""
        return self.hit_latency_cycles + (self.miss_rate * self.miss_penalty_cycles)

    @property
    def total_memory_fetches(self) -> int:
        """Total blok yang diambil dari memori utama (demand miss + prefetch)."""
        return self.misses + self.prefetches_issued

    def to_dict(self) -> Dict[str, object]:
        return {
            "design_name": self.design_name,
            "total_accesses": self.total_accesses,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate_pct": round(self.hit_rate_pct, 2),
            "miss_rate_pct": round(self.miss_rate * 100.0, 2),
            "amat_cycles": round(self.amat_cycles, 3),
            "prefetches_issued": self.prefetches_issued,
            "useful_prefetches": self.useful_prefetches,
            "total_memory_fetches": self.total_memory_fetches,
            "evictions": self.evictions,
        }


@dataclass
class CacheLine:
    valid: bool = False
    tag: int = 0
    last_used: int = 0
    prefetched: bool = False


class BaseCache:
    """Kelas dasar untuk seluruh model cache."""

    def __init__(
        self,
        cache_size_bytes: int = 1024,
        block_size_bytes: int = 16,
        associativity: int = 1,
        address_bits: int = 16,
        hit_latency_cycles: float = 1.0,
        miss_penalty_cycles: float = 20.0,
        design_name: str = "BaseCache",
    ):
        assert cache_size_bytes > 0 and (cache_size_bytes & (cache_size_bytes - 1)) == 0
        assert block_size_bytes > 0 and (block_size_bytes & (block_size_bytes - 1)) == 0
        assert associativity >= 1

        self.cache_size_bytes = cache_size_bytes
        self.block_size_bytes = block_size_bytes
        self.associativity = associativity
        self.address_bits = address_bits
        self.max_address = (1 << address_bits) - 1

        self.num_blocks = cache_size_bytes // block_size_bytes
        self.num_sets = self.num_blocks // associativity
        assert self.num_sets >= 1

        self.offset_bits = int(math.log2(block_size_bytes))
        self.index_bits = int(math.log2(self.num_sets))
        self.tag_bits = address_bits - self.offset_bits - self.index_bits

        self.hit_latency_cycles = hit_latency_cycles
        self.miss_penalty_cycles = miss_penalty_cycles
        self.design_name = design_name

        self.reset()

    def reset(self) -> None:
        """Mengosongkan seluruh cache (flush) dan mereset statistik."""
        self.sets: List[List[CacheLine]] = [
            [CacheLine() for _ in range(self.associativity)]
            for _ in range(self.num_sets)
        ]
        self.tick = 0
        self.stats = CacheStats(
            design_name=self.design_name,
            hit_latency_cycles=self.hit_latency_cycles,
            miss_penalty_cycles=self.miss_penalty_cycles,
        )

    def decode_address(self, address: int) -> Tuple[int, int, int]:
        """Memecah alamat memori menjadi (tag, set_index, block_offset)."""
        if address < 0 or address > self.max_address:
            raise ValueError(
                f"Alamat 0x{address:X} di luar rentang {self.address_bits}-bit "
                f"(0x0000 - 0x{self.max_address:X})."
            )
        offset = address & ((1 << self.offset_bits) - 1)
        block_addr = address >> self.offset_bits
        set_index = block_addr & ((1 << self.index_bits) - 1)
        tag = block_addr >> self.index_bits
        return tag, set_index, offset

    def hardware_cost(self) -> Dict[str, int]:
        """Menghitung biaya relatif perangkat keras (komparator & bit overhead)."""
        valid_bits_total = self.num_blocks * 1
        tag_bits_total = self.num_blocks * self.tag_bits
        lru_bits_total = self.num_sets * (1 if self.associativity == 2 else 0)
        return {
            "comparators": self.associativity,
            "tag_bits_per_line": self.tag_bits,
            "total_metadata_bits": valid_bits_total + tag_bits_total + lru_bits_total,
            "prefetcher_control_bits": 0,
        }

    def access(self, address: int) -> bool:
        raise NotImplementedError

    def run_workload(self, addresses: List[int]) -> CacheStats:
        self.reset()
        for addr in addresses:
            self.access(addr)
        return self.stats


class DirectMappedCache(BaseCache):
    """Desain Baseline: Direct-Mapped Cache (1-way)."""

    def __init__(
        self,
        cache_size_bytes: int = 1024,
        block_size_bytes: int = 16,
        address_bits: int = 16,
        hit_latency_cycles: float = 1.0,
        miss_penalty_cycles: float = 20.0,
    ):
        super().__init__(
            cache_size_bytes=cache_size_bytes,
            block_size_bytes=block_size_bytes,
            associativity=1,
            address_bits=address_bits,
            hit_latency_cycles=hit_latency_cycles,
            miss_penalty_cycles=miss_penalty_cycles,
            design_name="Baseline (Direct-Mapped)",
        )

    def access(self, address: int) -> bool:
        tag, set_index, _ = self.decode_address(address)
        self.tick += 1
        self.stats.total_accesses += 1

        line = self.sets[set_index][0]
        if line.valid and line.tag == tag:
            self.stats.hits += 1
            line.last_used = self.tick
            return True

        self.stats.misses += 1
        if line.valid:
            self.stats.evictions += 1
        line.valid = True
        line.tag = tag
        line.last_used = self.tick
        line.prefetched = False
        return False


class SetAssociativePrefetchCache(BaseCache):
    """
    Desain Usulan v1: 2-Way Set-Associative Cache (LRU)
    + Always-On Next-Line Prefetcher.
    """

    def __init__(
        self,
        cache_size_bytes: int = 1024,
        block_size_bytes: int = 16,
        address_bits: int = 16,
        hit_latency_cycles: float = 1.1,
        miss_penalty_cycles: float = 20.0,
        design_name: str = "Usulan v1 (2-Way + Always-On Prefetch)",
    ):
        super().__init__(
            cache_size_bytes=cache_size_bytes,
            block_size_bytes=block_size_bytes,
            associativity=2,
            address_bits=address_bits,
            hit_latency_cycles=hit_latency_cycles,
            miss_penalty_cycles=miss_penalty_cycles,
            design_name=design_name,
        )

    def hardware_cost(self) -> Dict[str, int]:
        cost = super().hardware_cost()
        # Next-line prefetcher membutuhkan adder blok berikutnya (~12 bit)
        cost["prefetcher_control_bits"] = self.address_bits - self.offset_bits
        cost["total_metadata_bits"] += cost["prefetcher_control_bits"]
        return cost

    def _insert_block(self, address: int, is_prefetch: bool = False) -> bool:
        """Memasukkan blok ke cache dengan kebijakan LRU. Return True jika baru dimasukkan."""
        if address < 0 or address > self.max_address:
            return False
        tag, set_index, _ = self.decode_address(address)
        cache_set = self.sets[set_index]

        # Jangan masukkan ulang jika sudah ada di cache
        for line in cache_set:
            if line.valid and line.tag == tag:
                return False

        # Cari slot kosong terlebih dahulu
        victim: Optional[CacheLine] = None
        for line in cache_set:
            if not line.valid:
                victim = line
                break

        # Jika set penuh, pilih blok LRU (last_used paling kecil)
        if victim is None:
            victim = min(cache_set, key=lambda ln: ln.last_used)
            self.stats.evictions += 1

        victim.valid = True
        victim.tag = tag
        victim.last_used = self.tick
        victim.prefetched = is_prefetch
        return True

    def _maybe_prefetch(self, address: int) -> None:
        """Always-On Next-Line Prefetcher: selalu prefetch blok berikutnya."""
        next_block_addr = ((address >> self.offset_bits) + 1) << self.offset_bits
        if next_block_addr <= self.max_address:
            inserted = self._insert_block(next_block_addr, is_prefetch=True)
            if inserted:
                self.stats.prefetches_issued += 1

    def access(self, address: int) -> bool:
        tag, set_index, _ = self.decode_address(address)
        self.tick += 1
        self.stats.total_accesses += 1

        cache_set = self.sets[set_index]
        for line in cache_set:
            if line.valid and line.tag == tag:
                self.stats.hits += 1
                if line.prefetched:
                    self.stats.useful_prefetches += 1
                    line.prefetched = False
                line.last_used = self.tick
                self._maybe_prefetch(address)
                return True

        # Cache miss
        self.stats.misses += 1
        self._insert_block(address, is_prefetch=False)
        self._maybe_prefetch(address)
        return False


class AdaptivePrefetchCache(SetAssociativePrefetchCache):
    """
    Desain Revisi v2: 2-Way Set-Associative Cache (LRU)
    + Adaptive Next-Line Prefetcher (Confidence Counter).
    Prefetcher hanya aktif ketika terdeteksi pola akses blok berurutan
    sesuai ambang batas confidence_threshold (default: 2) untuk mencegah
    cache pollution pada workload acak (random).
    """

    def __init__(
        self,
        cache_size_bytes: int = 1024,
        block_size_bytes: int = 16,
        address_bits: int = 16,
        hit_latency_cycles: float = 1.1,
        miss_penalty_cycles: float = 20.0,
        confidence_threshold: int = 2,
    ):
        self.confidence_threshold = confidence_threshold
        super().__init__(
            cache_size_bytes=cache_size_bytes,
            block_size_bytes=block_size_bytes,
            address_bits=address_bits,
            hit_latency_cycles=hit_latency_cycles,
            miss_penalty_cycles=miss_penalty_cycles,
            design_name="Revisi v2 (2-Way + Adaptive Prefetch)",
        )

    def reset(self) -> None:
        super().reset()
        self.last_block_addr: Optional[int] = None
        self.seq_confidence: int = 0

    def hardware_cost(self) -> Dict[str, int]:
        cost = super().hardware_cost()
        # Tambahan register last_block_addr (12 bit) + 2-bit saturating counter
        extra_bits = (self.address_bits - self.offset_bits) + 2
        cost["prefetcher_control_bits"] += extra_bits
        cost["total_metadata_bits"] += extra_bits
        return cost

    def _update_confidence(self, current_block_addr: int) -> None:
        if self.last_block_addr is None:
            self.seq_confidence = 0
        elif current_block_addr == self.last_block_addr:
            # Akses masih di dalam blok yang sama; pertahankan confidence
            pass
        elif current_block_addr == self.last_block_addr + 1:
            # Pola blok berurutan terdeteksi -> naikkan confidence (maks 3)
            self.seq_confidence = min(3, self.seq_confidence + 1)
        else:
            # Pola melompat/acak -> turunkan confidence ke 0 segera
            self.seq_confidence = 0
        self.last_block_addr = current_block_addr

    def _maybe_prefetch(self, address: int) -> None:
        current_block_addr = address >> self.offset_bits
        self._update_confidence(current_block_addr)
        if self.seq_confidence >= self.confidence_threshold:
            next_block_addr = (current_block_addr + 1) << self.offset_bits
            if next_block_addr <= self.max_address:
                inserted = self._insert_block(next_block_addr, is_prefetch=True)
                if inserted:
                    self.stats.prefetches_issued += 1
