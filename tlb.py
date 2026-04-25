"""
tlb.py — Translation Lookaside Buffer (TLB) Module
====================================================
Simulates a TLB cache with configurable size and
replacement policies: LRU and FIFO.

Author: TLB Performance Analyzer Project
"""

from collections import OrderedDict


# ─────────────────────────────────────────────────────────────────
# Base TLB class — shared logic for hit/miss tracking
# ─────────────────────────────────────────────────────────────────
class TLBBase:
    def __init__(self, size: int):
        """
        Initialize the TLB.
        :param size: Maximum number of entries the TLB can hold.
        """
        if size <= 0:
            raise ValueError("TLB size must be a positive integer.")
        self.size = size          # Maximum capacity of TLB
        self.hits = 0             # Count of TLB hits
        self.misses = 0           # Count of TLB misses

    def lookup(self, page_number: int):
        """
        Look up a virtual page number in the TLB.
        Must be implemented by subclasses.
        :param page_number: Virtual page number to look up.
        :return: Frame number if HIT, else None (MISS).
        """
        raise NotImplementedError

    def update(self, page_number: int, frame_number: int):
        """
        Insert or update a TLB entry.
        Must be implemented by subclasses.
        :param page_number: Virtual page number.
        :param frame_number: Corresponding physical frame number.
        """
        raise NotImplementedError

    def get_state(self) -> dict:
        """
        Return a snapshot of current TLB contents.
        Must be implemented by subclasses.
        :return: dict mapping page_number → frame_number.
        """
        raise NotImplementedError

    @property
    def hit_ratio(self) -> float:
        """Compute hit ratio = hits / total accesses."""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0

    @property
    def miss_ratio(self) -> float:
        """Compute miss ratio = misses / total accesses."""
        total = self.hits + self.misses
        return self.misses / total if total > 0 else 0.0

    def reset(self):
        """Reset hit/miss counters and clear TLB entries."""
        self.hits = 0
        self.misses = 0


# ─────────────────────────────────────────────────────────────────
# LRU TLB — uses OrderedDict to track recency of access
# ─────────────────────────────────────────────────────────────────
class LRUTLB(TLBBase):
    """
    TLB with Least Recently Used (LRU) replacement policy.
    The entry that was accessed least recently is evicted on overflow.
    Uses Python's OrderedDict with move_to_end() for O(1) LRU operations.
    """

    def __init__(self, size: int):
        super().__init__(size)
        # OrderedDict preserves insertion order; we use it as an LRU cache.
        # Most recently used → moved to end. Least recently used → at front.
        self._cache: OrderedDict[int, int] = OrderedDict()

    def lookup(self, page_number: int):
        """
        Check if page_number is in TLB.
        On HIT  → move to end (mark as recently used), return frame.
        On MISS → increment miss counter, return None.
        """
        if page_number in self._cache:
            # Move to end to mark as most recently used
            self._cache.move_to_end(page_number)
            self.hits += 1
            return self._cache[page_number]
        else:
            self.misses += 1
            return None

    def update(self, page_number: int, frame_number: int):
        """
        Insert a new TLB entry. If TLB is full, evict the LRU entry (front).
        If entry already exists, update frame and mark as recently used.
        """
        if page_number in self._cache:
            # Update existing and move to end
            self._cache.move_to_end(page_number)
            self._cache[page_number] = frame_number
        else:
            if len(self._cache) >= self.size:
                # Evict least recently used (first item)
                self._cache.popitem(last=False)
            self._cache[page_number] = frame_number

    def get_state(self) -> dict:
        """Return current TLB contents as a plain dict (ordered MRU to LRU)."""
        return dict(self._cache)

    def reset(self):
        super().reset()
        self._cache.clear()


# ─────────────────────────────────────────────────────────────────
# FIFO TLB — uses a list as a queue for insertion order tracking
# ─────────────────────────────────────────────────────────────────
class FIFOTLB(TLBBase):
    """
    TLB with First In First Out (FIFO) replacement policy.
    The oldest inserted entry is evicted when capacity is exceeded.
    """

    def __init__(self, size: int):
        super().__init__(size)
        self._cache: dict[int, int] = {}      # page → frame mappings
        self._queue: list[int] = []           # tracks insertion order

    def lookup(self, page_number: int):
        """
        Check if page_number is in TLB.
        On HIT  → return frame number (FIFO doesn't reorder on access).
        On MISS → return None.
        """
        if page_number in self._cache:
            self.hits += 1
            return self._cache[page_number]
        else:
            self.misses += 1
            return None

    def update(self, page_number: int, frame_number: int):
        """
        Insert a new TLB entry.
        If already present, just update frame (no eviction needed).
        If full, evict the oldest entry (front of queue).
        """
        if page_number in self._cache:
            # Simply update existing entry; do not change queue order
            self._cache[page_number] = frame_number
        else:
            if len(self._cache) >= self.size:
                # Evict the oldest entry (FIFO: first inserted)
                oldest = self._queue.pop(0)
                del self._cache[oldest]
            self._cache[page_number] = frame_number
            self._queue.append(page_number)

    def get_state(self) -> dict:
        """Return current TLB contents in insertion order."""
        return {p: self._cache[p] for p in self._queue}

    def reset(self):
        super().reset()
        self._cache.clear()
        self._queue.clear()


# ─────────────────────────────────────────────────────────────────
# Factory function — create TLB by policy name
# ─────────────────────────────────────────────────────────────────
def create_tlb(policy: str, size: int) -> TLBBase:
    """
    Factory to create a TLB instance by policy name.
    :param policy: 'LRU' or 'FIFO' (case-insensitive).
    :param size: TLB capacity.
    :return: TLBBase subclass instance.
    """
    policy = policy.upper().strip()
    if policy == "LRU":
        return LRUTLB(size)
    elif policy == "FIFO":
        return FIFOTLB(size)
    else:
        raise ValueError(f"Unknown TLB policy: '{policy}'. Choose 'LRU' or 'FIFO'.")
