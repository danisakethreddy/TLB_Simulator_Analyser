# TLB Performance Analyzer & Simulator

A complete Python project that simulates **Translation Lookaside Buffer (TLB)** behavior and analyzes its impact on memory access time.

Built as an OS course project demonstrating virtual memory address translation, TLB caching, and replacement policies.

---

## Features

| Feature | Description |
|---|---|
| **TLB Simulation** | Configurable TLB with LRU and FIFO replacement policies |
| **Address Translation** | Full virtual → physical address translation pipeline |
| **EMAT Calculation** | Effective Memory Access Time: `EMAT = h(TLB+M) + (1-h)(TLB+2M)` |
| **Step-by-Step Logs** | Detailed trace of every memory access (HIT/MISS + TLB state) |
| **Sweep Analysis** | Compare LRU vs FIFO across multiple TLB sizes |
| **Visualization** | Matplotlib graphs: Hit Ratio vs EMAT, TLB Size vs Hit Ratio |
| **CSV Export** | Export simulation traces and sweep results |
| **Tkinter GUI** | Dark-themed desktop GUI with interactive controls |
| **CLI Menu** | Terminal-based interactive menu for headless use |

---

## Project Structure

```
os project/
├── tlb.py              # TLB classes (LRU, FIFO) with replacement logic
├── page_table.py       # Page table: virtual page → physical frame mapping
├── simulator.py        # Simulation engine — drives address translation
├── analyzer.py         # EMAT computation, sweep analysis, plotting, CSV export
├── main.py             # Entry point: Tkinter GUI + CLI menu
├── sample_run.py       # Automated demo that exercises all features
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Launch the GUI

```bash
python main.py
```

### 3. Or use the CLI menu

```bash
python main.py --cli
```

### 4. Run the automated demo

```bash
python sample_run.py
```

---

## How It Works

### Address Translation Flow

```
CPU generates Virtual Address
        │
        ▼
┌─────────────────┐
│ Extract Page #   │  page = VA // PAGE_SIZE
│ Extract Offset   │  offset = VA % PAGE_SIZE
└────────┬────────┘
         ▼
┌─────────────────┐     ┌──────────┐
│   Check TLB     │────▶│   HIT    │ → Frame found in TLB (fast)
└────────┬────────┘     └──────────┘
         │ MISS
         ▼
┌─────────────────┐     ┌──────────┐
│ Check Page Table│────▶│ Get Frame│ → One extra memory access (slow)
└────────┬────────┘     └──────────┘
         │
         ▼
┌─────────────────┐
│  Update TLB     │  → Insert entry, evict if full (LRU/FIFO)
└─────────────────┘
```

### EMAT Formula

```
EMAT = h × (TLB_time + Memory_time) + (1 - h) × (TLB_time + 2 × Memory_time)
```

Where:
- **h** = TLB hit ratio
- **TLB_time** = time to search the TLB (typically 1–10 ns)
- **Memory_time** = main memory access time (typically 50–200 ns)
- On a **HIT**: 1 TLB access + 1 memory access
- On a **MISS**: 1 TLB access + 2 memory accesses (page table walk + data fetch)

---

## GUI Screenshots

The Tkinter GUI features:
- **Left panel**: All configurable parameters
- **Simulation Trace tab**: Step-by-step HIT/MISS log (color-coded)
- **Statistics tab**: Hit ratio, miss ratio, EMAT with formula breakdown
- **Comparison tab**: LRU vs FIFO side-by-side metrics
- **TLB State tab**: Click any trace row to inspect TLB contents at that step

---

## Configuration Parameters

| Parameter | Default | Description |
|---|---|---|
| TLB Size | 4 | Number of entries the TLB can hold |
| Policy | LRU | Replacement policy: LRU, FIFO, or Both |
| TLB Access Time | 5 ns | Time to search the TLB |
| Memory Access Time | 100 ns | Time for one main memory access |
| # References | 30 | Number of virtual addresses to simulate |
| # Virtual Pages | 16 | Total pages in virtual address space |
| # Physical Frames | 8 | Total frames in physical memory |
| Page Size | 256 bytes | Size of each page/frame |
| Locality Factor | 0.7 | Probability of accessing a "hot" page (0–1) |

---

## Sample Output

```
══════════════════════════════════════════════════════════════════════════════════════════
  TLB SIMULATION  |  Policy: LRUTLB  |  TLB Size: 4  |  References: 12
══════════════════════════════════════════════════════════════════════════════════════════
  Step |  Virtual Addr |   Page |  Offset | Result | Frame | TLB State
──────────────────────────────────────────────────────────────────────────────────────────
     1 | 0x000000010A |      1 |      10 | ✘ MISS |     2 | [P1→F2]
     2 | 0x0000000214 |      2 |      20 | ✘ MISS |     0 | [P1→F2, P2→F0]
     3 | 0x000000031E |      3 |      30 | ✘ MISS |     3 | [P1→F2, P2→F0, P3→F3]
     4 | 0x0000000428 |      4 |      40 | ✘ MISS |     1 | [P2→F0, P3→F3, P4→F1, ...]
     5 | 0x0000000132 |      1 |      50 | ✘ MISS |     2 | [P3→F3, P4→F1, P1→F2, ...]
     ...
──────────────────────────────────────────────────────────────────────────────────────────

  SUMMARY
  Total Accesses        : 12
  TLB Hits              : 4
  TLB Misses            : 8
  Hit Ratio             : 0.3333  (33.33%)
  Miss Ratio            : 0.6667  (66.67%)
══════════════════════════════════════════════════════════════════════════════════════════

  EMAT = 0.3333*(5+100) + 0.6667*(5+200) = 171.67 ns
```

---

## Tech Stack

- **Python 3.9+**
- `collections.OrderedDict` — LRU cache implementation
- `matplotlib` — graphing and visualization
- `tkinter` — desktop GUI (ships with Python)
- `csv` — result export
- `dataclasses` — structured simulation records

---

## Author

Built as a systems programming project for OS coursework.

## License

MIT — free to use, modify, and distribute.
