"""
simulator.py — TLB Simulation Engine
=======================================
Drives address translation step by step:
  1. Generate / accept a reference string of virtual addresses.
  2. Extract the page number from each address.
  3. Check TLB → HIT: return frame; MISS: consult page table, load TLB.
  4. Record a detailed log of every memory access.

Author: TLB Performance Analyzer Project
"""

import random
from dataclasses import dataclass, field
from typing import List

from tlb import TLBBase, create_tlb
from page_table import PageTable


# ─────────────────────────────────────────────────────────────────
# Data class that holds the result of a single memory access
# ─────────────────────────────────────────────────────────────────
@dataclass
class AccessRecord:
    """Captures everything about one virtual memory access."""
    step: int                  # Access number (1-indexed)
    virtual_address: int       # Full virtual address presented by CPU
    page_number: int           # Page number extracted from virtual address
    offset: int                # Offset within the page
    result: str                # 'HIT' or 'MISS'
    frame_number: int          # Physical frame after translation
    tlb_snapshot: dict = field(default_factory=dict)  # TLB state after this access

    def __str__(self) -> str:
        tlb_str = ", ".join(f"P{p}->F{f}" for p, f in self.tlb_snapshot.items())
        return (
            f"Step {self.step:>4} | VA=0x{self.virtual_address:06X} | "
            f"Page={self.page_number:>4} | Offset={self.offset:>5} | "
            f"{self.result:>4} | Frame={self.frame_number:>4} | "
            f"TLB=[{tlb_str}]"
        )


# ─────────────────────────────────────────────────────────────────
# Address Reference String Generators
# ─────────────────────────────────────────────────────────────────
def generate_random_references(
    num_references: int,
    num_pages: int,
    page_size: int = 256,
    locality: float = 0.7,
    seed: int = 0,
) -> List[int]:
    """
    Generate a realistic reference string with temporal locality.

    :param num_references: Number of virtual addresses to generate.
    :param num_pages:      Total number of virtual pages.
    :param page_size:      Number of bytes per page (determines offset range).
    :param locality:       Probability of accessing a page from the 'hot set'
                           (a small group of frequently used pages). Range [0,1].
    :param seed:           Random seed for reproducibility.
    :return: List of virtual addresses (integers).
    """
    rng = random.Random(seed)

    # Hot set: a small subset of pages accessed most often
    hot_set_size = max(1, num_pages // 5)
    hot_pages = rng.sample(range(num_pages), hot_set_size)

    references = []
    for _ in range(num_references):
        if rng.random() < locality:
            # Access a page from the hot set → simulates spatial locality
            page = rng.choice(hot_pages)
        else:
            # Random page access → simulates cold/compulsory misses
            page = rng.randint(0, num_pages - 1)

        offset = rng.randint(0, page_size - 1)
        virtual_address = page * page_size + offset
        references.append(virtual_address)

    return references


def parse_custom_references(
    address_list: List[int],
    page_size: int = 256,
) -> List[int]:
    """
    Validate and return a user-provided list of virtual addresses.

    :param address_list: User-supplied virtual address integers.
    :param page_size:    Page size used during simulation.
    :return: Validated list of virtual addresses.
    """
    if not address_list:
        raise ValueError("Address list cannot be empty.")
    for addr in address_list:
        if addr < 0:
            raise ValueError(f"Virtual address {addr} is negative -- invalid.")
    return list(address_list)


# ─────────────────────────────────────────────────────────────────
# The Simulator
# ─────────────────────────────────────────────────────────────────
class TLBSimulator:
    """
    Drives the full TLB simulation:
      - Accepts configuration and a reference string.
      - Steps through each address access, using the TLB and page table.
      - Records a detailed log of every access for analysis and display.
    """

    def __init__(
        self,
        tlb: TLBBase,
        page_table: PageTable,
        page_size: int = 256,
        verbose: bool = True,
    ):
        """
        :param tlb:        A pre-constructed TLB (LRU or FIFO).
        :param page_table: A pre-constructed PageTable.
        :param page_size:  Number of bytes per page. Used to extract page# and offset.
        :param verbose:    If True, print step-by-step logs to stdout.
        """
        self.tlb = tlb
        self.page_table = page_table
        self.page_size = page_size
        self.verbose = verbose

        self.log: List[AccessRecord] = []   # Complete log of all accesses

    # ────────────────────────────────────────────────────
    # Core simulation loop
    # ────────────────────────────────────────────────────
    def run(self, references: List[int]) -> List[AccessRecord]:
        """
        Run the simulation over the provided reference string.

        :param references: List of virtual addresses to process.
        :return: List of AccessRecord objects (one per access).
        """
        self.tlb.reset()
        self.log.clear()

        if self.verbose:
            print(f"\n{'='*90}")
            print(f"  TLB SIMULATION  |  Policy: {type(self.tlb).__name__}  "
                  f"|  TLB Size: {self.tlb.size}  |  References: {len(references)}")
            print(f"{'='*90}")
            header = (
                f"{'Step':>6} | {'Virtual Addr':>12} | {'Page':>6} | "
                f"{'Offset':>7} | {'Result':>4} | {'Frame':>5} | TLB State"
            )
            print(header)
            print(f"{'-'*90}")

        for step, vaddr in enumerate(references, start=1):
            # ── Step 1: Decode the virtual address ──────────────────────
            page_number = vaddr // self.page_size        # integer division
            offset      = vaddr  % self.page_size        # remainder

            # ── Step 2: TLB lookup ────────────────────────────────────────
            frame = self.tlb.lookup(page_number)

            if frame is not None:
                # ─── TLB HIT ────────────────────────────────────────────
                result = "HIT"
            else:
                # ─── TLB MISS: consult page table, load entry into TLB ──
                result = "MISS"
                frame = self.page_table.lookup(page_number)   # page table walk
                self.tlb.update(page_number, frame)           # bring into TLB

            # ── Step 3: Record the access ────────────────────────────────
            record = AccessRecord(
                step=step,
                virtual_address=vaddr,
                page_number=page_number,
                offset=offset,
                result=result,
                frame_number=frame,
                tlb_snapshot=self.tlb.get_state(),
            )
            self.log.append(record)

            # ── Step 4: Verbose output ────────────────────────────────────
            if self.verbose:
                tlb_str = ", ".join(
                    f"P{p}->F{f}" for p, f in record.tlb_snapshot.items()
                )
                marker = "[+]" if result == "HIT" else "[x]"
                print(
                    f"{step:>6} | 0x{vaddr:>010X} | {page_number:>6} | "
                    f"{offset:>7} | {marker} {result:<4} | {frame:>5} | [{tlb_str}]"
                )

        if self.verbose:
            print(f"{'-'*90}")
            self._print_summary()

        return self.log

    # ────────────────────────────────────────────────────
    # Summary statistics
    # ────────────────────────────────────────────────────
    def _print_summary(self):
        """Print hit/miss summary after simulation completes."""
        total  = self.tlb.hits + self.tlb.misses
        print(f"\n  SUMMARY")
        print(f"  {'Total Accesses':<22}: {total}")
        print(f"  {'TLB Hits':<22}: {self.tlb.hits}")
        print(f"  {'TLB Misses':<22}: {self.tlb.misses}")
        print(f"  {'Hit Ratio':<22}: {self.tlb.hit_ratio:.4f}  ({self.tlb.hit_ratio*100:.2f}%)")
        print(f"  {'Miss Ratio':<22}: {self.tlb.miss_ratio:.4f}  ({self.tlb.miss_ratio*100:.2f}%)")
        print(f"{'='*90}\n")

    def get_summary(self) -> dict:
        """Return summary statistics as a dict for use by other modules."""
        return {
            "total": self.tlb.hits + self.tlb.misses,
            "hits": self.tlb.hits,
            "misses": self.tlb.misses,
            "hit_ratio": self.tlb.hit_ratio,
            "miss_ratio": self.tlb.miss_ratio,
        }
