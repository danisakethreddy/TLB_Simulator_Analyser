"""
analyzer.py — Performance Analysis Module
==========================================
Computes EMAT, generates comparison data across TLB sizes and policies,
plots graphs, and exports results to CSV.

EMAT formula (Effective Memory Access Time):
  EMAT = h*(TLB_time + M) + (1-h)*(TLB_time + 2*M)
  where:
    h         = TLB hit ratio
    TLB_time  = time to access TLB (nanoseconds)
    M         = main memory access time (nanoseconds)

  Simplified: EMAT = TLB_time + (2 - h) * M

Author: TLB Performance Analyzer Project
"""

import csv
import os
from typing import List, Tuple

# Matplotlib is imported lazily so that the module still loads
# even in environments without a display (useful for testing).
try:
    import matplotlib
    # Don't force TkAgg — let matplotlib pick the best available backend.
    # TkAgg can conflict with Tkinter GUI's own mainloop.
    # On Windows, the default backend is usually fine for both cases.
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False


# ─────────────────────────────────────────────────────────────────
# EMAT Computation
# ─────────────────────────────────────────────────────────────────
def compute_emat(
    hit_ratio: float,
    tlb_time: float,
    mem_time: float,
) -> float:
    """
    Compute Effective Memory Access Time (EMAT).

    Formula:
        EMAT = h*(TLB_time + M) + (1-h)*(TLB_time + 2*M)
             = TLB_time + M + (1-h)*M
             = TLB_time + (2 - h)*M

    :param hit_ratio: TLB hit ratio [0.0, 1.0].
    :param tlb_time:  TLB lookup time in nanoseconds.
    :param mem_time:  Main memory access time in nanoseconds.
    :return: EMAT value in nanoseconds.
    """
    h = max(0.0, min(1.0, hit_ratio))   # clamp to [0,1]
    emat = h * (tlb_time + mem_time) + (1 - h) * (tlb_time + 2 * mem_time)
    return round(emat, 4)


# ─────────────────────────────────────────────────────────────────
# Sweep: vary TLB size and collect (hit_ratio, EMAT) per policy
# ─────────────────────────────────────────────────────────────────
def sweep_tlb_sizes(
    tlb_sizes: List[int],
    policy: str,
    references: List[int],
    page_table,
    tlb_time: float,
    mem_time: float,
    page_size: int = 256,
    verbose: bool = False,
) -> List[dict]:
    """
    Run the simulator for each TLB size in tlb_sizes and collect metrics.

    :param tlb_sizes:   List of TLB sizes to test.
    :param policy:      'LRU' or 'FIFO'.
    :param references:  Virtual address reference string.
    :param page_table:  PageTable instance.
    :param tlb_time:    TLB access time (ns).
    :param mem_time:    Memory access time (ns).
    :param page_size:   Page size in bytes.
    :param verbose:     Print per-access trace (can be very long).
    :return: List of result dicts, one per TLB size.
    """
    # Import here to avoid circular imports
    from tlb import create_tlb
    from simulator import TLBSimulator

    results = []
    for size in tlb_sizes:
        tlb = create_tlb(policy, size)
        sim = TLBSimulator(tlb, page_table, page_size=page_size, verbose=verbose)
        sim.run(references)

        summary = sim.get_summary()
        hr = summary["hit_ratio"]
        emat = compute_emat(hr, tlb_time, mem_time)

        results.append({
            "policy":     policy,
            "tlb_size":   size,
            "hits":       summary["hits"],
            "misses":     summary["misses"],
            "total":      summary["total"],
            "hit_ratio":  round(hr, 6),
            "miss_ratio": round(summary["miss_ratio"], 6),
            "emat_ns":    emat,
            "tlb_time":   tlb_time,
            "mem_time":   mem_time,
        })

    return results


# ─────────────────────────────────────────────────────────────────
# Plotting
# ─────────────────────────────────────────────────────────────────
def plot_hit_ratio_vs_emat(
    lru_results: List[dict],
    fifo_results: List[dict],
    save_path: str = None,
):
    """
    Plot Hit Ratio vs EMAT for LRU and FIFO on the same axes.
    Also plots a secondary graph: TLB Size vs Hit Ratio.

    :param lru_results:  Results from sweep_tlb_sizes for LRU.
    :param fifo_results: Results from sweep_tlb_sizes for FIFO.
    :param save_path:    If given, saves the figure to this file path (.png).
    """
    if not MATPLOTLIB_AVAILABLE:
        print("[Analyzer] matplotlib not available -- skipping plot.")
        return

    lru_hr   = [r["hit_ratio"] for r in lru_results]
    lru_emat = [r["emat_ns"]   for r in lru_results]
    lru_sz   = [r["tlb_size"]  for r in lru_results]

    fifo_hr   = [r["hit_ratio"] for r in fifo_results]
    fifo_emat = [r["emat_ns"]   for r in fifo_results]
    fifo_sz   = [r["tlb_size"]  for r in fifo_results]

    # ── Figure with 2 subplots ──────────────────────────────────
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(
        "TLB Performance Analysis: LRU vs FIFO",
        fontsize=15, fontweight="bold", y=1.01
    )

    # ── Plot 1: Hit Ratio vs EMAT ───────────────────────────────
    ax1 = axes[0]
    ax1.plot(lru_hr, lru_emat, "o-", color="#E63946", linewidth=2,
             markersize=7, label="LRU", zorder=3)
    ax1.plot(fifo_hr, fifo_emat, "s--", color="#457B9D", linewidth=2,
             markersize=7, label="FIFO", zorder=3)

    # annotate each point with the TLB size
    for hr, emat, sz in zip(lru_hr, lru_emat, lru_sz):
        ax1.annotate(f"N={sz}", (hr, emat),
                     textcoords="offset points", xytext=(4, 4), fontsize=8,
                     color="#E63946")
    for hr, emat, sz in zip(fifo_hr, fifo_emat, fifo_sz):
        ax1.annotate(f"N={sz}", (hr, emat),
                     textcoords="offset points", xytext=(4, -12), fontsize=8,
                     color="#457B9D")

    ax1.set_xlabel("Hit Ratio (h)", fontsize=12)
    ax1.set_ylabel("EMAT (nanoseconds)", fontsize=12)
    ax1.set_title("Hit Ratio vs EMAT", fontsize=13, fontweight="bold")
    ax1.legend(fontsize=11)
    ax1.grid(True, linestyle="--", alpha=0.6)
    ax1.xaxis.set_major_formatter(ticker.PercentFormatter(xmax=1.0))

    # ── Plot 2: TLB Size vs Hit Ratio ──────────────────────────
    ax2 = axes[1]
    ax2.plot(lru_sz, lru_hr, "o-", color="#E63946", linewidth=2,
             markersize=7, label="LRU", zorder=3)
    ax2.plot(fifo_sz, fifo_hr, "s--", color="#457B9D", linewidth=2,
             markersize=7, label="FIFO", zorder=3)

    ax2.set_xlabel("TLB Size (entries)", fontsize=12)
    ax2.set_ylabel("Hit Ratio (h)", fontsize=12)
    ax2.set_title("TLB Size vs Hit Ratio", fontsize=13, fontweight="bold")
    ax2.legend(fontsize=11)
    ax2.grid(True, linestyle="--", alpha=0.6)
    ax2.yaxis.set_major_formatter(ticker.PercentFormatter(xmax=1.0))

    plt.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"[Analyzer] Graph saved to '{save_path}'")

    plt.show()


def plot_single_run(
    hit_ratios: List[float],
    emats: List[float],
    label: str = "Simulation",
    save_path: str = None,
):
    """
    Plot hit ratio progression and EMAT progression over successive accesses.
    Useful for visualizing a single simulation run.

    :param hit_ratios: Running hit ratio after each access.
    :param emats:      Running EMAT after each access.
    :param label:      Legend label.
    :param save_path:  Optional path to save the figure.
    """
    if not MATPLOTLIB_AVAILABLE:
        print("[Analyzer] matplotlib not available -- skipping plot.")
        return

    steps = list(range(1, len(hit_ratios) + 1))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
    fig.suptitle(f"Real-Time Performance - {label}", fontsize=14, fontweight="bold")

    ax1.plot(steps, hit_ratios, color="#2A9D8F", linewidth=1.5, label="Hit Ratio")
    ax1.set_ylabel("Hit Ratio", fontsize=11)
    ax1.set_ylim(-0.05, 1.05)
    ax1.legend()
    ax1.grid(True, linestyle="--", alpha=0.5)

    ax2.plot(steps, emats, color="#E76F51", linewidth=1.5, label="EMAT (ns)")
    ax2.set_ylabel("EMAT (ns)", fontsize=11)
    ax2.set_xlabel("Memory Access #", fontsize=11)
    ax2.legend()
    ax2.grid(True, linestyle="--", alpha=0.5)

    plt.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"[Analyzer] Single-run graph saved to '{save_path}'")

    plt.show()


# ─────────────────────────────────────────────────────────────────
# CSV Export
# ─────────────────────────────────────────────────────────────────
def export_to_csv(results: List[dict], filepath: str):
    """
    Export a list of result dicts to a CSV file.

    :param results:  List of dicts (e.g., from sweep_tlb_sizes).
    :param filepath: Destination file path (e.g., 'results.csv').
    """
    if not results:
        print("[Analyzer] No results to export.")
        return

    fieldnames = list(results[0].keys())

    with open(filepath, mode="w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"[Analyzer] Results exported to '{filepath}' ({len(results)} rows).")


def export_log_to_csv(log, filepath: str):
    """
    Export the step-by-step simulation log (list of AccessRecord) to CSV.

    :param log:      List of AccessRecord objects from TLBSimulator.
    :param filepath: Destination CSV file path.
    """
    if not log:
        print("[Analyzer] Log is empty -- nothing to export.")
        return

    fieldnames = ["step", "virtual_address", "page_number", "offset",
                  "result", "frame_number", "tlb_snapshot"]

    with open(filepath, mode="w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for record in log:
            writer.writerow({
                "step":            record.step,
                "virtual_address": f"0x{record.virtual_address:X}",
                "page_number":     record.page_number,
                "offset":          record.offset,
                "result":          record.result,
                "frame_number":    record.frame_number,
                "tlb_snapshot":    str(record.tlb_snapshot),
            })

    print(f"[Analyzer] Log exported to '{filepath}' ({len(log)} rows).")


# ─────────────────────────────────────────────────────────────────
# Print tabular comparison
# ─────────────────────────────────────────────────────────────────
def print_comparison_table(lru_results: List[dict], fifo_results: List[dict]):
    """
    Print a side-by-side comparison table of LRU vs FIFO metrics.

    :param lru_results:  Output from sweep_tlb_sizes for LRU.
    :param fifo_results: Output from sweep_tlb_sizes for FIFO.
    """
    col = 16
    print(f"\n{'='*90}")
    print("  COMPARISON TABLE: LRU vs FIFO")
    print(f"{'='*90}")
    header = (
        f"  {'TLB Size':>8} | "
        f"{'LRU HitRate':>{col}} {'LRU EMAT(ns)':>{col}} | "
        f"{'FIFO HitRate':>{col}} {'FIFO EMAT(ns)':>{col}}"
    )
    print(header)
    print(f"{'-'*90}")

    lru_by_size  = {r["tlb_size"]: r for r in lru_results}
    fifo_by_size = {r["tlb_size"]: r for r in fifo_results}
    all_sizes    = sorted(set(lru_by_size) | set(fifo_by_size))

    for sz in all_sizes:
        lr = lru_by_size.get(sz, {})
        fr = fifo_by_size.get(sz, {})
        lru_hr   = f"{lr.get('hit_ratio', 0):.4f}" if lr else "-"
        lru_emat = f"{lr.get('emat_ns', 0):.2f}"   if lr else "-"
        fifo_hr  = f"{fr.get('hit_ratio', 0):.4f}" if fr else "-"
        fifo_emat= f"{fr.get('emat_ns', 0):.2f}"   if fr else "-"

        print(
            f"  {sz:>8} | "
            f"{lru_hr:>{col}} {lru_emat:>{col}} | "
            f"{fifo_hr:>{col}} {fifo_emat:>{col}}"
        )

    print(f"{'='*90}\n")
