"""
sample_run.py — Demonstrates TLB Simulator features without the GUI
=====================================================================
Runs three demos:
  1. Single simulation (LRU) with step-by-step trace
  2. Single simulation (FIFO) with step-by-step trace
  3. Sweep analysis: LRU vs FIFO across TLB sizes 2–16
     → prints comparison table, exports CSV, and plots graphs

Usage:
    python sample_run.py
"""

from tlb import create_tlb
from page_table import PageTable
from simulator import TLBSimulator, generate_random_references
from analyzer import (
    compute_emat,
    sweep_tlb_sizes,
    plot_hit_ratio_vs_emat,
    print_comparison_table,
    export_to_csv,
    export_log_to_csv,
)


def demo_single_simulation(policy: str = "LRU"):
    """Run a single simulation and display step-by-step trace."""
    print(f"\n{'#'*70}")
    print(f"  DEMO: Single Simulation -- {policy}")
    print(f"{'#'*70}")

    # ── Configuration ─────────────────────────────────────────
    TLB_SIZE    = 4        # TLB can hold 4 entries
    NUM_PAGES   = 16       # 16 virtual pages
    NUM_FRAMES  = 8        # 8 physical frames
    PAGE_SIZE   = 256      # 256 bytes per page
    NUM_REFS    = 25       # Simulate 25 memory accesses
    LOCALITY    = 0.7      # 70% of accesses target a hot set
    SEED        = 42       # Reproducible results

    TLB_TIME    = 5.0      # TLB lookup: 5 ns
    MEM_TIME    = 100.0    # Memory access: 100 ns

    # ── Build components ─────────────────────────────────────
    page_table = PageTable(NUM_PAGES, NUM_FRAMES, seed=SEED)
    page_table.display(max_rows=16)

    # Generate reference string with temporal locality
    references = generate_random_references(
        NUM_REFS, NUM_PAGES, PAGE_SIZE, LOCALITY, seed=SEED
    )
    print(f"  Reference string ({len(references)} addresses):")
    for i, addr in enumerate(references):
        page = addr // PAGE_SIZE
        print(f"    [{i+1:>3}] VA=0x{addr:06X}  -> Page {page}")
    print()

    # ── Create TLB and simulator ─────────────────────────────
    tlb = create_tlb(policy, TLB_SIZE)
    sim = TLBSimulator(tlb, page_table, page_size=PAGE_SIZE, verbose=True)

    # ── Run ──────────────────────────────────────────────────
    log = sim.run(references)

    # ── Compute EMAT ─────────────────────────────────────────
    summary = sim.get_summary()
    emat = compute_emat(summary["hit_ratio"], TLB_TIME, MEM_TIME)

    print(f"  {'EMAT Calculation':-<50}")
    h = summary["hit_ratio"]
    print(f"  EMAT = h*(TLB+M) + (1-h)*(TLB+2M)")
    print(f"       = {h:.4f}*({TLB_TIME}+{MEM_TIME}) + {1-h:.4f}*({TLB_TIME}+{2*MEM_TIME})")
    print(f"       = {emat:.4f} ns\n")

    return log, summary, emat


def demo_sweep_analysis():
    """Compare LRU vs FIFO across a range of TLB sizes."""
    print(f"\n{'#'*70}")
    print(f"  DEMO: Sweep Analysis -- LRU vs FIFO")
    print(f"{'#'*70}")

    # ── Configuration ─────────────────────────────────────────
    NUM_PAGES   = 32
    NUM_FRAMES  = 16
    PAGE_SIZE   = 256
    NUM_REFS    = 200
    LOCALITY    = 0.7
    SEED        = 42
    TLB_TIME    = 5.0
    MEM_TIME    = 100.0

    TLB_SIZES   = [2, 4, 6, 8, 10, 12, 14, 16]

    # ── Build components ─────────────────────────────────────
    page_table = PageTable(NUM_PAGES, NUM_FRAMES, seed=SEED)
    references = generate_random_references(
        NUM_REFS, NUM_PAGES, PAGE_SIZE, LOCALITY, seed=SEED
    )

    print(f"  Pages: {NUM_PAGES}  |  Frames: {NUM_FRAMES}  |  "
          f"References: {NUM_REFS}  |  Locality: {LOCALITY}")
    print(f"  TLB sizes to test: {TLB_SIZES}")
    print()

    # ── Sweep both policies ──────────────────────────────────
    lru_results = sweep_tlb_sizes(
        TLB_SIZES, "LRU", references, page_table,
        TLB_TIME, MEM_TIME, PAGE_SIZE
    )
    fifo_results = sweep_tlb_sizes(
        TLB_SIZES, "FIFO", references, page_table,
        TLB_TIME, MEM_TIME, PAGE_SIZE
    )

    # ── Print comparison ─────────────────────────────────────
    print_comparison_table(lru_results, fifo_results)

    # ── Export to CSV ────────────────────────────────────────
    export_to_csv(lru_results + fifo_results, "tlb_sweep_results.csv")

    # ── Plot (opens matplotlib window) ───────────────────────
    print("  Opening graph window...  (close it to continue)")
    plot_hit_ratio_vs_emat(
        lru_results, fifo_results,
        save_path="tlb_performance_graph.png"
    )

    return lru_results, fifo_results


def demo_custom_addresses():
    """Demonstrate a simulation with user-defined addresses."""
    print(f"\n{'#'*70}")
    print(f"  DEMO: Custom Address Reference String")
    print(f"{'#'*70}")

    TLB_SIZE   = 3
    NUM_PAGES  = 8
    NUM_FRAMES = 4
    PAGE_SIZE  = 256
    TLB_TIME   = 5.0
    MEM_TIME   = 100.0

    # User-defined addresses — deliberately repeat some pages
    # Pages accessed: 1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5
    custom_addresses = [
        1*256 + 10,   # Page 1
        2*256 + 20,   # Page 2
        3*256 + 30,   # Page 3
        4*256 + 40,   # Page 4  <- TLB full, evicts depend on policy
        1*256 + 50,   # Page 1  <- was it evicted?
        2*256 + 60,   # Page 2
        5*256 + 70,   # Page 5  <- new page
        1*256 + 80,   # Page 1
        2*256 + 90,   # Page 2
        3*256 + 100,  # Page 3
        4*256 + 110,  # Page 4
        5*256 + 120,  # Page 5
    ]

    page_table = PageTable(NUM_PAGES, NUM_FRAMES, seed=0)

    for policy in ["LRU", "FIFO"]:
        tlb = create_tlb(policy, TLB_SIZE)
        sim = TLBSimulator(tlb, page_table, page_size=PAGE_SIZE, verbose=True)
        log = sim.run(custom_addresses)
        summary = sim.get_summary()
        emat = compute_emat(summary["hit_ratio"], TLB_TIME, MEM_TIME)
        print(f"  -> {policy} EMAT = {emat:.2f} ns\n")


# ═══════════════════════════════════════════════════════════════
#  Run all demos
# ═══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    # Demo 1 & 2: single simulation with both policies
    demo_single_simulation("LRU")
    demo_single_simulation("FIFO")

    # Demo 3: custom addresses showing LRU vs FIFO difference
    demo_custom_addresses()

    # Demo 4: full sweep analysis with graph
    demo_sweep_analysis()

    print("\n[OK]  All demos complete.")
