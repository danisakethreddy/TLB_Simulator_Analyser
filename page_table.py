"""
page_table.py — Page Table Module
===================================
Simulates a flat single-level page table that maps virtual page
numbers to physical frame numbers. Supports random auto-generation
and manual mapping.

Author: TLB Performance Analyzer Project
"""

import random


class PageTable:
    """
    A simple single-level page table.

    In a real OS, the page table lives in physical memory and is
    accessed on every TLB miss (costing one extra memory access).

    Here we model it as a Python dict for clarity.
    """

    def __init__(self, num_pages: int, num_frames: int, seed: int = 42):
        """
        Initialize and populate the page table with random frame mappings.

        :param num_pages:  Total number of virtual pages in the address space.
        :param num_frames: Total number of physical frames available.
        :param seed:       Random seed for reproducibility.
        """
        if num_pages <= 0 or num_frames <= 0:
            raise ValueError("num_pages and num_frames must be positive integers.")

        self.num_pages = num_pages
        self.num_frames = num_frames
        self.seed = seed

        # The page table: page_number → frame_number
        # Populated once at construction — every valid page maps to a frame.
        self._table: dict[int, int] = {}
        self._build(seed)

    # ─────────────────────────────────────────────────────────────
    # Internal: build random page → frame mapping
    # ─────────────────────────────────────────────────────────────
    def _build(self, seed: int):
        """
        Randomly assign each virtual page to a physical frame.
        Multiple pages can map to the same frame (shared mapping).
        """
        rng = random.Random(seed)
        for page in range(self.num_pages):
            frame = rng.randint(0, self.num_frames - 1)
            self._table[page] = frame

    # ─────────────────────────────────────────────────────────────
    # Public API
    # ─────────────────────────────────────────────────────────────
    def lookup(self, page_number: int) -> int:
        """
        Translate a virtual page number to a physical frame number.

        :param page_number: The virtual page to translate.
        :return: Physical frame number.
        :raises KeyError: If page_number is not in the table (invalid access).
        """
        if page_number not in self._table:
            raise KeyError(
                f"Page {page_number} is not in the page table "
                f"(valid range: 0 to {self.num_pages - 1})."
            )
        return self._table[page_number]

    def set_mapping(self, page_number: int, frame_number: int):
        """
        Manually set (override) a page → frame mapping.

        :param page_number:  Virtual page number.
        :param frame_number: Physical frame number.
        """
        if not (0 <= page_number < self.num_pages):
            raise ValueError(
                f"page_number {page_number} out of range [0, {self.num_pages - 1}]."
            )
        if not (0 <= frame_number < self.num_frames):
            raise ValueError(
                f"frame_number {frame_number} out of range [0, {self.num_frames - 1}]."
            )
        self._table[page_number] = frame_number

    def get_all_mappings(self) -> dict:
        """Return a copy of the complete page table."""
        return dict(self._table)

    def display(self, max_rows: int = 20):
        """
        Pretty-print the page table (first max_rows entries).

        :param max_rows: Limit display to this many rows.
        """
        print(f"\n{'-'*30}")
        print(f"  PAGE TABLE  (showing first {min(max_rows, self.num_pages)} rows)")
        print(f"{'-'*30}")
        print(f"  {'Page':>6}  ->  {'Frame':>6}")
        print(f"{'-'*30}")
        for page in sorted(self._table.keys())[:max_rows]:
            print(f"  {page:>6}     {self._table[page]:>6}")
        if self.num_pages > max_rows:
            print(f"  ... ({self.num_pages - max_rows} more rows not shown)")
        print(f"{'-'*30}\n")
