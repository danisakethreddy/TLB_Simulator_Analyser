"""
main.py — TLB Performance Analyzer: Main Entry Point
======================================================
Provides:
  1. A rich Tkinter GUI for interactive simulation.
  2. A CLI interactive menu for terminal use.

Run:
    python main.py          → launches the Tkinter GUI
    python main.py --cli    → launches the terminal menu

Author: TLB Performance Analyzer Project
"""

import sys
import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
from typing import List

# ── project modules ──────────────────────────────────────────────
from tlb import create_tlb
from page_table import PageTable
from simulator import TLBSimulator, generate_random_references, parse_custom_references
from analyzer import (
    compute_emat,
    sweep_tlb_sizes,
    plot_hit_ratio_vs_emat,
    plot_single_run,
    export_to_csv,
    export_log_to_csv,
    print_comparison_table,
)


# ═══════════════════════════════════════════════════════════════════
#  SECTION 1: Tkinter GUI
# ═══════════════════════════════════════════════════════════════════

# ── Color palette ─────────────────────────────────────────────────
BG_DARK    = "#0D1117"   # main background
BG_PANEL   = "#161B22"   # panel/card background
BG_INPUT   = "#21262D"   # input fields
ACCENT     = "#58A6FF"   # primary accent (blue)
ACCENT2    = "#F78166"   # secondary accent (orange-red)
SUCCESS    = "#3FB950"   # green for HIT
DANGER     = "#F85149"   # red for MISS
TEXT_MAIN  = "#E6EDF3"   # main text
TEXT_DIM   = "#8B949E"   # dimmed text
BORDER     = "#30363D"   # borders


class TLBAnalyzerGUI(tk.Tk):
    """Main application window for the TLB Performance Analyzer."""

    def __init__(self):
        super().__init__()
        self.title("TLB Performance Analyzer & Simulator")
        self.geometry("1280x820")
        self.minsize(1050, 700)
        self.configure(bg=BG_DARK)

        # ── State ──────────────────────────────────────────────
        self._sim_log: List = []
        self._lru_results: List[dict] = []
        self._fifo_results: List[dict] = []

        # ── Font definitions ───────────────────────────────────
        self._setup_fonts()

        # ── Style ──────────────────────────────────────────────
        self._apply_style()

        # ── Build UI ───────────────────────────────────────────
        self._build_header()
        self._build_main_area()
        self._build_status_bar()

    # ──────────────────────────────────────────────────
    # Fonts & Style
    # ──────────────────────────────────────────────────
    def _setup_fonts(self):
        import tkinter.font as tkfont
        self.font_title  = tkfont.Font(family="Segoe UI", size=18, weight="bold")
        self.font_sub    = tkfont.Font(family="Segoe UI", size=10)
        self.font_label  = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.font_entry  = tkfont.Font(family="Consolas",  size=10)
        self.font_mono   = tkfont.Font(family="Consolas",  size=9)
        self.font_btn    = tkfont.Font(family="Segoe UI",  size=10, weight="bold")

    def _apply_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(".",
            background=BG_DARK, foreground=TEXT_MAIN,
            fieldbackground=BG_INPUT, font=("Segoe UI", 10))

        style.configure("TFrame",     background=BG_DARK)
        style.configure("Panel.TFrame", background=BG_PANEL,
                        relief="flat", borderwidth=1)

        style.configure("TLabel",     background=BG_DARK, foreground=TEXT_MAIN)
        style.configure("Dim.TLabel", background=BG_PANEL, foreground=TEXT_DIM)
        style.configure("Panel.TLabel", background=BG_PANEL, foreground=TEXT_MAIN)

        style.configure("TEntry",
            fieldbackground=BG_INPUT, foreground=TEXT_MAIN,
            insertcolor=TEXT_MAIN, bordercolor=BORDER)

        style.configure("TCombobox",
            fieldbackground=BG_INPUT, foreground=TEXT_MAIN,
            selectbackground=ACCENT, selectforeground=BG_DARK)
        style.map("TCombobox", fieldbackground=[("readonly", BG_INPUT)])

        style.configure("Accent.TButton",
            background=ACCENT, foreground=BG_DARK,
            font=("Segoe UI", 10, "bold"), padding=(12, 6),
            relief="flat", borderwidth=0)
        style.map("Accent.TButton",
            background=[("active", "#79B8FF"), ("pressed", "#388BFD")])

        style.configure("Danger.TButton",
            background=ACCENT2, foreground=BG_DARK,
            font=("Segoe UI", 10, "bold"), padding=(12, 6),
            relief="flat", borderwidth=0)
        style.map("Danger.TButton",
            background=[("active", "#FFA07A"), ("pressed", "#E05555")])

        style.configure("Ghost.TButton",
            background=BG_PANEL, foreground=TEXT_DIM,
            font=("Segoe UI", 9), padding=(8, 4),
            relief="flat", borderwidth=1)
        style.map("Ghost.TButton",
            foreground=[("active", TEXT_MAIN)],
            background=[("active", BG_INPUT)])

        style.configure("TNotebook",
            background=BG_DARK, tabmargins=[2, 4, 0, 0])
        style.configure("TNotebook.Tab",
            background=BG_PANEL, foreground=TEXT_DIM,
            padding=[14, 8], font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab",
            background=[("selected", ACCENT)],
            foreground=[("selected", BG_DARK)])

        style.configure("Treeview",
            background=BG_PANEL, foreground=TEXT_MAIN,
            fieldbackground=BG_PANEL, rowheight=22,
            font=("Consolas", 9))
        style.configure("Treeview.Heading",
            background=BG_INPUT, foreground=ACCENT,
            font=("Segoe UI", 9, "bold"), relief="flat")
        style.map("Treeview",
            background=[("selected", ACCENT)],
            foreground=[("selected", BG_DARK)])

        style.configure("TProgressbar",
            background=ACCENT, troughcolor=BG_INPUT, thickness=6)

    # ──────────────────────────────────────────────────
    # Header
    # ──────────────────────────────────────────────────
    def _build_header(self):
        header = tk.Frame(self, bg=BG_PANEL, height=70)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        tk.Label(
            header, text="⚡ TLB Performance Analyzer & Simulator",
            font=self.font_title, bg=BG_PANEL, fg=ACCENT
        ).pack(side="left", padx=20, pady=15)

        tk.Label(
            header,
            text="Simulate · Analyze · Visualize  |  OS Memory Management",
            font=self.font_sub, bg=BG_PANEL, fg=TEXT_DIM
        ).pack(side="left", padx=4, pady=22)

        ttk.Button(
            header, text="📤 Export CSV", style="Ghost.TButton",
            command=self._export_csv
        ).pack(side="right", padx=10)

        ttk.Button(
            header, text="📊 Plot Graph", style="Ghost.TButton",
            command=self._plot_graphs
        ).pack(side="right", padx=4)

    # ──────────────────────────────────────────────────
    # Main area: left panel + right notebook
    # ──────────────────────────────────────────────────
    def _build_main_area(self):
        self.main_frame = tk.Frame(self, bg=BG_DARK)
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=8)

        # Left panel: configuration (scrollable + fixed buttons at bottom)
        left = tk.Frame(self.main_frame, bg=BG_PANEL, width=310)
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)

        # Scrollable settings area
        self._build_config_panel(left)

        # Right area: tabbed output
        right = tk.Frame(self.main_frame, bg=BG_DARK)
        right.pack(side="left", fill="both", expand=True)
        self._build_notebook(right)

    # ──────────────────────────────────────────────────
    # Configuration Panel (left) — scrollable with fixed buttons
    # ──────────────────────────────────────────────────
    def _build_config_panel(self, parent):
        # ── Fixed action buttons at the BOTTOM (always visible) ──
        btn_frame = tk.Frame(parent, bg=BG_PANEL)
        btn_frame.pack(side="bottom", fill="x")

        tk.Frame(btn_frame, bg=BORDER, height=1).pack(fill="x", padx=16, pady=(4, 4))

        ttk.Button(
            btn_frame, text="▶  Run Simulation", style="Accent.TButton",
            command=self._run_simulation
        ).pack(fill="x", padx=16, pady=3)

        ttk.Button(
            btn_frame, text="📈  Run Sweep & Compare", style="Danger.TButton",
            command=self._run_sweep
        ).pack(fill="x", padx=16, pady=3)

        ttk.Button(
            btn_frame, text="🗑  Clear All", style="Ghost.TButton",
            command=self._clear_all
        ).pack(fill="x", padx=16, pady=(3, 8))

        # ── Scrollable configuration area ──────────────────
        canvas = tk.Canvas(parent, bg=BG_PANEL, highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg=BG_PANEL)

        scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas_window = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")

        # Make inner frame fill canvas width
        def _on_canvas_configure(event):
            canvas.itemconfig(canvas_window, width=event.width)
        canvas.bind("<Configure>", _on_canvas_configure)

        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Enable mousewheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # ── Now pack all settings into scroll_frame ──
        inner = scroll_frame

        def section(text):
            tk.Label(
                inner, text=text, font=("Segoe UI", 9, "bold"),
                bg=BG_PANEL, fg=ACCENT
            ).pack(anchor="w", padx=16, pady=(10, 2))
            tk.Frame(inner, bg=BORDER, height=1).pack(fill="x", padx=16)

        def row(label, var, placeholder="", combo_values=None, width=14):
            f = tk.Frame(inner, bg=BG_PANEL)
            f.pack(fill="x", padx=16, pady=2)
            tk.Label(f, text=label, font=self.font_label,
                     bg=BG_PANEL, fg=TEXT_MAIN, width=22, anchor="w").pack(side="left")
            if combo_values:
                w = ttk.Combobox(f, textvariable=var, values=combo_values,
                                 state="readonly", width=width, font=self.font_entry)
                w.pack(side="left")
            else:
                w = ttk.Entry(f, textvariable=var, width=width+1, font=self.font_entry)
                w.pack(side="left")
            return w

        tk.Label(
            inner, text="CONFIGURATION", font=("Segoe UI", 11, "bold"),
            bg=BG_PANEL, fg=TEXT_MAIN
        ).pack(anchor="w", padx=16, pady=(12, 4))

        # ── TLB Settings ──────────────────────────────
        section("TLB Settings")
        self.v_tlb_size    = tk.StringVar(value="4")
        self.v_policy      = tk.StringVar(value="LRU")
        row("TLB Size (entries)",   self.v_tlb_size)
        row("Replacement Policy",   self.v_policy,
            combo_values=["LRU", "FIFO", "Both (Compare)"])

        # ── Memory Timing ─────────────────────────────
        section("Memory Timing (ns)")
        self.v_tlb_time = tk.StringVar(value="5")
        self.v_mem_time = tk.StringVar(value="100")
        row("TLB Access Time",  self.v_tlb_time)
        row("Memory Access Time", self.v_mem_time)

        # ── Reference String ──────────────────────────
        section("Reference String")
        self.v_ref_count  = tk.StringVar(value="30")
        self.v_num_pages  = tk.StringVar(value="16")
        self.v_num_frames = tk.StringVar(value="8")
        self.v_page_size  = tk.StringVar(value="256")
        self.v_locality   = tk.StringVar(value="0.7")
        self.v_seed       = tk.StringVar(value="42")
        row("# References",    self.v_ref_count)
        row("# Virtual Pages", self.v_num_pages)
        row("# Phys Frames",   self.v_num_frames)
        row("Page Size (bytes)", self.v_page_size)
        row("Locality Factor", self.v_locality)
        row("Random Seed",     self.v_seed)

        # ── Custom Address Input ───────────────────────
        section("Custom Addresses (optional)")
        tk.Label(
            inner,
            text="Comma-separated virtual addresses\n(overrides random generation)",
            font=("Segoe UI", 8), bg=BG_PANEL, fg=TEXT_DIM
        ).pack(anchor="w", padx=16)
        self.v_custom = tk.Text(inner, height=2, bg=BG_INPUT, fg=TEXT_MAIN,
                                font=self.font_mono, insertbackground=TEXT_MAIN,
                                relief="flat", padx=6, pady=4)
        self.v_custom.pack(fill="x", padx=16, pady=4)

        # ── Sweep Settings ────────────────────────────
        section("Sweep Analysis")
        self.v_sweep_min = tk.StringVar(value="2")
        self.v_sweep_max = tk.StringVar(value="16")
        self.v_sweep_step= tk.StringVar(value="2")
        row("Min TLB Size", self.v_sweep_min)
        row("Max TLB Size", self.v_sweep_max)
        row("Step",         self.v_sweep_step)

    # ──────────────────────────────────────────────────
    # Right Notebook
    # ──────────────────────────────────────────────────
    def _build_notebook(self, parent):
        self.nb = ttk.Notebook(parent)
        self.nb.pack(fill="both", expand=True)

        # Tab 1: Step-by-step trace
        self.tab_trace = tk.Frame(self.nb, bg=BG_DARK)
        self.nb.add(self.tab_trace, text="  📋 Simulation Trace  ")
        self._build_trace_tab(self.tab_trace)

        # Tab 2: Stats
        self.tab_stats = tk.Frame(self.nb, bg=BG_DARK)
        self.nb.add(self.tab_stats, text="  📊 Statistics  ")
        self._build_stats_tab(self.tab_stats)

        # Tab 3: Comparison table
        self.tab_compare = tk.Frame(self.nb, bg=BG_DARK)
        self.nb.add(self.tab_compare, text="  ⚖  Comparison  ")
        self._build_compare_tab(self.tab_compare)

        # Tab 4: TLB State browser
        self.tab_tlb = tk.Frame(self.nb, bg=BG_DARK)
        self.nb.add(self.tab_tlb, text="  🗄  TLB State  ")
        self._build_tlb_tab(self.tab_tlb)

    # ──────────────────────────────────────────────────
    # Tab 1: Trace
    # ──────────────────────────────────────────────────
    def _build_trace_tab(self, parent):
        cols = ("step", "vaddr", "page", "offset", "result", "frame")
        self.trace_tree = ttk.Treeview(
            parent, columns=cols, show="headings", height=30
        )
        hdrs = {
            "step":   ("Step",    55),
            "vaddr":  ("Virtual Addr", 120),
            "page":   ("Page #",  70),
            "offset": ("Offset",  70),
            "result": ("Result",  75),
            "frame":  ("Frame #", 75),
        }
        for col, (name, width) in hdrs.items():
            self.trace_tree.heading(col, text=name)
            self.trace_tree.column(col, width=width, anchor="center")

        # Tag rows by result
        self.trace_tree.tag_configure("HIT",  foreground=SUCCESS)
        self.trace_tree.tag_configure("MISS", foreground=DANGER)

        vsb = ttk.Scrollbar(parent, orient="vertical",   command=self.trace_tree.yview)
        hsb = ttk.Scrollbar(parent, orient="horizontal", command=self.trace_tree.xview)
        self.trace_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.trace_tree.grid(row=0, column=0, sticky="nsew", padx=(6,0), pady=6)
        vsb.grid(row=0, column=1, sticky="ns", pady=6)
        hsb.grid(row=1, column=0, sticky="ew", padx=6)
        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)

        # Bind row selection → update TLB state tab
        self.trace_tree.bind("<<TreeviewSelect>>", self._on_trace_select)

    # ──────────────────────────────────────────────────
    # Tab 2: Statistics
    # ──────────────────────────────────────────────────
    def _build_stats_tab(self, parent):
        self.stats_txt = scrolledtext.ScrolledText(
            parent, bg=BG_PANEL, fg=TEXT_MAIN,
            font=("Consolas", 11), relief="flat",
            padx=16, pady=12, wrap="word"
        )
        self.stats_txt.pack(fill="both", expand=True, padx=6, pady=6)
        self.stats_txt.configure(state="disabled")

        # Tag colors for stats text
        self.stats_txt.tag_configure("heading",  foreground=ACCENT,   font=("Consolas", 12, "bold"))
        self.stats_txt.tag_configure("hit_val",  foreground=SUCCESS,  font=("Consolas", 11, "bold"))
        self.stats_txt.tag_configure("miss_val", foreground=DANGER,   font=("Consolas", 11, "bold"))
        self.stats_txt.tag_configure("normal",   foreground=TEXT_MAIN)
        self.stats_txt.tag_configure("dim",      foreground=TEXT_DIM)

    # ──────────────────────────────────────────────────
    # Tab 3: Comparison
    # ──────────────────────────────────────────────────
    def _build_compare_tab(self, parent):
        cols = ("size", "lru_hr", "lru_emat", "fifo_hr", "fifo_emat", "winner")
        self.compare_tree = ttk.Treeview(
            parent, columns=cols, show="headings", height=28
        )
        hdrs = {
            "size":      ("TLB Size", 90),
            "lru_hr":    ("LRU Hit Ratio", 130),
            "lru_emat":  ("LRU EMAT (ns)", 130),
            "fifo_hr":   ("FIFO Hit Ratio", 130),
            "fifo_emat": ("FIFO EMAT (ns)", 130),
            "winner":    ("Better Policy", 120),
        }
        for col, (name, width) in hdrs.items():
            self.compare_tree.heading(col, text=name)
            self.compare_tree.column(col, width=width, anchor="center")

        self.compare_tree.tag_configure("lru_win",  foreground="#58A6FF")
        self.compare_tree.tag_configure("fifo_win", foreground="#F78166")
        self.compare_tree.tag_configure("tie",      foreground=TEXT_DIM)

        vsb = ttk.Scrollbar(parent, orient="vertical", command=self.compare_tree.yview)
        self.compare_tree.configure(yscrollcommand=vsb.set)
        self.compare_tree.grid(row=0, column=0, sticky="nsew", padx=(6,0), pady=6)
        vsb.grid(row=0, column=1, sticky="ns", pady=6)
        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)

    # ──────────────────────────────────────────────────
    # Tab 4: TLB State browser
    # ──────────────────────────────────────────────────
    def _build_tlb_tab(self, parent):
        info = tk.Label(
            parent,
            text="Click a row in the Simulation Trace tab to see TLB state at that step.",
            font=("Segoe UI", 10), bg=BG_DARK, fg=TEXT_DIM
        )
        info.pack(anchor="w", padx=10, pady=(8, 4))

        cols = ("page", "frame")
        self.tlb_tree = ttk.Treeview(parent, columns=cols, show="headings", height=16)
        self.tlb_tree.heading("page",  text="Virtual Page")
        self.tlb_tree.heading("frame", text="Physical Frame")
        self.tlb_tree.column("page",  width=160, anchor="center")
        self.tlb_tree.column("frame", width=160, anchor="center")
        self.tlb_tree.pack(fill="both", expand=True, padx=10, pady=6)

    # ──────────────────────────────────────────────────
    # Status Bar
    # ──────────────────────────────────────────────────
    def _build_status_bar(self):
        bar = tk.Frame(self, bg=BG_PANEL, height=28)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        self.status_var = tk.StringVar(value="Ready  |  Configure parameters and click Run Simulation.")
        tk.Label(
            bar, textvariable=self.status_var,
            font=("Segoe UI", 9), bg=BG_PANEL, fg=TEXT_DIM, anchor="w"
        ).pack(side="left", padx=12, pady=4)

        self.progress = ttk.Progressbar(bar, mode="indeterminate", length=120)
        self.progress.pack(side="right", padx=12, pady=6)

    # ──────────────────────────────────────────────────
    # Helpers: status updates
    # ──────────────────────────────────────────────────
    def _set_status(self, msg: str, busy=False):
        self.status_var.set(msg)
        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()
        self.update_idletasks()

    # ──────────────────────────────────────────────────
    # Parse configuration from UI
    # ──────────────────────────────────────────────────
    def _parse_config(self):
        try:
            cfg = {
                "tlb_size":    int(self.v_tlb_size.get()),
                "policy":      self.v_policy.get(),
                "tlb_time":    float(self.v_tlb_time.get()),
                "mem_time":    float(self.v_mem_time.get()),
                "ref_count":   int(self.v_ref_count.get()),
                "num_pages":   int(self.v_num_pages.get()),
                "num_frames":  int(self.v_num_frames.get()),
                "page_size":   int(self.v_page_size.get()),
                "locality":    float(self.v_locality.get()),
                "seed":        int(self.v_seed.get()),
                "sweep_min":   int(self.v_sweep_min.get()),
                "sweep_max":   int(self.v_sweep_max.get()),
                "sweep_step":  int(self.v_sweep_step.get()),
            }
        except ValueError as e:
            messagebox.showerror("Invalid Input", f"Configuration error:\n{e}")
            return None
        return cfg

    def _get_references(self, cfg) -> List[int]:
        """Return custom or auto-generated reference string."""
        raw = self.v_custom.get("1.0", "end").strip()
        if raw:
            try:
                addrs = [int(x.strip()) for x in raw.split(",") if x.strip()]
                return parse_custom_references(addrs, cfg["page_size"])
            except Exception as e:
                messagebox.showerror("Custom Addresses Error", str(e))
                return []
        return generate_random_references(
            cfg["ref_count"], cfg["num_pages"],
            cfg["page_size"], cfg["locality"], cfg["seed"]
        )

    # ──────────────────────────────────────────────────
    # Action: Run single simulation
    # ──────────────────────────────────────────────────
    def _run_simulation(self):
        cfg = self._parse_config()
        if cfg is None:
            return

        self._set_status("Running simulation…", busy=True)

        def worker():
            try:
                refs = self._get_references(cfg)
                if not refs:
                    self.after(0, lambda: self._set_status("No references generated."))
                    return

                pt = PageTable(cfg["num_pages"], cfg["num_frames"], cfg["seed"])

                policies = ["LRU", "FIFO"] if cfg["policy"] == "Both (Compare)" else [cfg["policy"]]

                for pol in policies:
                    tlb = create_tlb(pol, cfg["tlb_size"])
                    sim = TLBSimulator(tlb, pt, page_size=cfg["page_size"], verbose=False)
                    log = sim.run(refs)
                    self._sim_log = log

                    summary = sim.get_summary()
                    emat = compute_emat(summary["hit_ratio"], cfg["tlb_time"], cfg["mem_time"])

                    self.after(0, lambda lg=log, s=summary, e=emat, p=pol:
                               self._update_trace(lg, s, e, p, cfg))

            except Exception as ex:
                self.after(0, lambda: messagebox.showerror("Simulation Error", str(ex)))
            finally:
                self.after(0, lambda: self._set_status("Simulation complete."))

        threading.Thread(target=worker, daemon=True).start()

    # ──────────────────────────────────────────────────
    # Action: Run sweep (LRU vs FIFO)
    # ──────────────────────────────────────────────────
    def _run_sweep(self):
        cfg = self._parse_config()
        if cfg is None:
            return

        self._set_status("Running sweep analysis…", busy=True)

        def worker():
            try:
                refs = self._get_references(cfg)
                if not refs:
                    self.after(0, lambda: self._set_status("No references generated."))
                    return

                pt = PageTable(cfg["num_pages"], cfg["num_frames"], cfg["seed"])
                sizes = list(range(cfg["sweep_min"], cfg["sweep_max"] + 1, cfg["sweep_step"]))

                lru_res  = sweep_tlb_sizes(sizes, "LRU",  refs, pt,
                                           cfg["tlb_time"], cfg["mem_time"],
                                           cfg["page_size"])
                fifo_res = sweep_tlb_sizes(sizes, "FIFO", refs, pt,
                                           cfg["tlb_time"], cfg["mem_time"],
                                           cfg["page_size"])

                self._lru_results  = lru_res
                self._fifo_results = fifo_res

                self.after(0, lambda: self._update_comparison(lru_res, fifo_res))

            except Exception as ex:
                self.after(0, lambda: messagebox.showerror("Sweep Error", str(ex)))
            finally:
                self.after(0, lambda: self._set_status("Sweep complete. Click 'Plot Graph' to visualize."))

        threading.Thread(target=worker, daemon=True).start()

    # ──────────────────────────────────────────────────
    # UI update: Trace tab
    # ──────────────────────────────────────────────────
    def _update_trace(self, log, summary, emat, policy, cfg):
        # Clear old rows
        for row in self.trace_tree.get_children():
            self.trace_tree.delete(row)

        for rec in log:
            tag = rec.result   # "HIT" or "MISS"
            self.trace_tree.insert("", "end", iid=str(rec.step), values=(
                rec.step,
                f"0x{rec.virtual_address:06X}",
                rec.page_number,
                rec.offset,
                rec.result,
                rec.frame_number,
            ), tags=(tag,))

        # Update stats tab
        self._update_stats(summary, emat, policy, cfg)
        self.nb.select(self.tab_trace)

    # ──────────────────────────────────────────────────
    # UI update: Stats tab
    # ──────────────────────────────────────────────────
    def _update_stats(self, summary, emat, policy, cfg):
        txt = self.stats_txt
        txt.configure(state="normal")
        txt.delete("1.0", "end")

        def w(text, tag="normal"):
            txt.insert("end", text, tag)

        w(f"{'─'*55}\n", "dim")
        w(f"  TLB SIMULATION RESULTS\n", "heading")
        w(f"{'─'*55}\n", "dim")
        w(f"\n  Policy         : ", "dim"); w(f"{policy}\n")
        w(f"  TLB Size       : ", "dim"); w(f"{cfg['tlb_size']} entries\n")
        w(f"  TLB Time       : ", "dim"); w(f"{cfg['tlb_time']} ns\n")
        w(f"  Memory Time    : ", "dim"); w(f"{cfg['mem_time']} ns\n")
        w(f"\n{'─'*55}\n", "dim")
        w(f"\n  Total Accesses : ", "dim"); w(f"{summary['total']}\n")
        w(f"  TLB Hits       : ", "dim"); w(f"{summary['hits']}\n", "hit_val")
        w(f"  TLB Misses     : ", "dim"); w(f"{summary['misses']}\n", "miss_val")
        w(f"\n  Hit Ratio      : ", "dim")
        w(f"{summary['hit_ratio']:.6f}  ({summary['hit_ratio']*100:.2f}%)\n", "hit_val")
        w(f"  Miss Ratio     : ", "dim")
        w(f"{summary['miss_ratio']:.6f}  ({summary['miss_ratio']*100:.2f}%)\n", "miss_val")
        w(f"\n{'─'*55}\n", "dim")
        w(f"\n  EMAT Formula:\n", "heading")
        w(f"  EMAT = h*(TLB+M) + (1-h)*(TLB+2M)\n", "dim")
        h  = summary["hit_ratio"]
        tm = cfg["tlb_time"]
        mm = cfg["mem_time"]
        w(f"       = {h:.4f}*({tm}+{mm}) + {1-h:.4f}*({tm}+{2*mm})\n", "dim")
        w(f"\n  ➜  EMAT = ", "normal"); w(f"{emat:.4f} ns\n", "hit_val")
        w(f"\n{'─'*55}\n", "dim")

        if emat < cfg["mem_time"]:
            w(f"\n  ✅ TLB achieved {(1 - emat/cfg['mem_time'])*100:.1f}% speedup vs no-TLB.\n", "hit_val")
        else:
            w(f"\n  ⚠  TLB overhead — EMAT exceeds pure memory time.\n", "miss_val")

        txt.configure(state="disabled")
        self.nb.select(self.tab_stats)

    # ──────────────────────────────────────────────────
    # UI update: Comparison tab
    # ──────────────────────────────────────────────────
    def _update_comparison(self, lru_results, fifo_results):
        for row in self.compare_tree.get_children():
            self.compare_tree.delete(row)

        lru_by  = {r["tlb_size"]: r for r in lru_results}
        fifo_by = {r["tlb_size"]: r for r in fifo_results}

        for sz in sorted(set(lru_by) | set(fifo_by)):
            lr = lru_by.get(sz, {})
            fr = fifo_by.get(sz, {})
            lhr  = lr.get("hit_ratio", 0)
            femat= fr.get("emat_ns",   0)
            lemat= lr.get("emat_ns",   0)
            fhr  = fr.get("hit_ratio", 0)

            if lemat < femat:
                tag, winner = "lru_win", "LRU ✔"
            elif femat < lemat:
                tag, winner = "fifo_win", "FIFO ✔"
            else:
                tag, winner = "tie", "Tie"

            self.compare_tree.insert("", "end", values=(
                sz,
                f"{lhr:.4f} ({lhr*100:.1f}%)",
                f"{lemat:.2f}",
                f"{fhr:.4f} ({fhr*100:.1f}%)",
                f"{femat:.2f}",
                winner,
            ), tags=(tag,))

        self.nb.select(self.tab_compare)

    # ──────────────────────────────────────────────────
    # Trace row select → update TLB State tab
    # ──────────────────────────────────────────────────
    def _on_trace_select(self, event):
        sel = self.trace_tree.selection()
        if not sel:
            return
        step = int(sel[0])
        if not self._sim_log or step > len(self._sim_log):
            return

        record = self._sim_log[step - 1]
        for row in self.tlb_tree.get_children():
            self.tlb_tree.delete(row)
        for page, frame in record.tlb_snapshot.items():
            self.tlb_tree.insert("", "end", values=(f"Page {page}", f"Frame {frame}"))

        self.nb.select(self.tab_tlb)

    # ──────────────────────────────────────────────────
    # Plot graphs (opens matplotlib window)
    # ──────────────────────────────────────────────────
    def _plot_graphs(self):
        if not self._lru_results or not self._fifo_results:
            messagebox.showinfo(
                "No sweep data",
                "Please run 'Run Sweep & Compare' first to generate comparison data."
            )
            return
        threading.Thread(
            target=lambda: plot_hit_ratio_vs_emat(self._lru_results, self._fifo_results),
            daemon=True
        ).start()

    # ──────────────────────────────────────────────────
    # Export to CSV
    # ──────────────────────────────────────────────────
    def _export_csv(self):
        if not self._sim_log and not self._lru_results:
            messagebox.showinfo("No data", "Run a simulation or sweep first.")
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Export Results to CSV",
            initialfile="tlb_results.csv",
        )
        if not path:
            return

        base, ext = os.path.splitext(path)

        if self._lru_results or self._fifo_results:
            sweep_path = base + "_sweep" + ext
            export_to_csv(self._lru_results + self._fifo_results, sweep_path)

        if self._sim_log:
            log_path = base + "_trace" + ext
            export_log_to_csv(self._sim_log, log_path)

        messagebox.showinfo("Export Complete", f"Files saved to:\n{os.path.dirname(path)}")
        self._set_status(f"Exported to {os.path.dirname(path)}")

    # ──────────────────────────────────────────────────
    # Clear all tabs
    # ──────────────────────────────────────────────────
    def _clear_all(self):
        for t in self.trace_tree.get_children():
            self.trace_tree.delete(t)
        for t in self.compare_tree.get_children():
            self.compare_tree.delete(t)
        for t in self.tlb_tree.get_children():
            self.tlb_tree.delete(t)
        self.stats_txt.configure(state="normal")
        self.stats_txt.delete("1.0", "end")
        self.stats_txt.configure(state="disabled")
        self._sim_log.clear()
        self._lru_results.clear()
        self._fifo_results.clear()
        self._set_status("Cleared.")


# ═══════════════════════════════════════════════════════════════════
#  SECTION 2: CLI Interactive Menu
# ═══════════════════════════════════════════════════════════════════

def cli_menu():
    """Terminal-based interactive menu — no GUI required."""
    print("\n" + "="*60)
    print("   TLB Performance Analyzer & Simulator  (CLI Mode)")
    print("="*60)

    # ── Default config ────────────────────────────────────────
    cfg = {
        "tlb_size":   4,
        "policy":     "LRU",
        "tlb_time":   5.0,
        "mem_time":   100.0,
        "ref_count":  20,
        "num_pages":  16,
        "num_frames": 8,
        "page_size":  256,
        "locality":   0.7,
        "seed":       42,
    }

    while True:
        print("\n" + "-"*60)
        print("  MENU")
        print("-"*60)
        print("  [1] Configure Parameters")
        print("  [2] Enter Custom Reference String")
        print("  [3] Run Simulation")
        print("  [4] Run Sweep Analysis (LRU vs FIFO)")
        print("  [5] Show Page Table")
        print("  [6] Export Results to CSV")
        print("  [7] Plot Graph  (requires matplotlib)")
        print("  [0] Exit")
        print("-"*60)

        choice = input("  Select option: ").strip()

        if choice == "0":
            print("  Goodbye!")
            break

        elif choice == "1":
            print("\n  Enter values (press Enter to keep current):")
            fields = [
                ("TLB Size",             "tlb_size",   int),
                ("Replacement Policy (LRU/FIFO)", "policy", str),
                ("TLB Access Time (ns)", "tlb_time",  float),
                ("Memory Access Time (ns)", "mem_time", float),
                ("# References",         "ref_count",  int),
                ("# Virtual Pages",      "num_pages",  int),
                ("# Physical Frames",    "num_frames", int),
                ("Page Size (bytes)",    "page_size",  int),
                ("Locality Factor [0-1]","locality",   float),
                ("Random Seed",          "seed",       int),
            ]
            for label, key, typ in fields:
                cur = cfg[key]
                raw = input(f"    {label} [{cur}]: ").strip()
                if raw:
                    try:
                        val = typ(raw)
                        if key == "policy":
                            val = val.upper()
                            if val not in ("LRU", "FIFO"):
                                print("    Invalid policy -- keeping current.")
                                continue
                        cfg[key] = val
                    except ValueError:
                        print(f"    Invalid value for {label} -- keeping current.")
            print("  [OK] Configuration updated.")

        elif choice == "2":
            raw = input("  Enter comma-separated virtual addresses: ").strip()
            try:
                addrs = [int(x.strip()) for x in raw.split(",") if x.strip()]
                cfg["_custom_refs"] = parse_custom_references(addrs, cfg["page_size"])
                print(f"  [OK] {len(addrs)} custom addresses loaded.")
            except Exception as e:
                print(f"  [ERR] Error: {e}")

        elif choice == "3":
            pt   = PageTable(cfg["num_pages"], cfg["num_frames"], cfg["seed"])
            refs = cfg.pop("_custom_refs", None) or generate_random_references(
                cfg["ref_count"], cfg["num_pages"],
                cfg["page_size"], cfg["locality"], cfg["seed"]
            )
            tlb = create_tlb(cfg["policy"], cfg["tlb_size"])
            sim = TLBSimulator(tlb, pt, page_size=cfg["page_size"], verbose=True)
            log = sim.run(refs)

            summary = sim.get_summary()
            emat = compute_emat(summary["hit_ratio"], cfg["tlb_time"], cfg["mem_time"])
            print(f"\n  EMAT = {emat:.4f} ns")
            cfg["_last_log"] = log
            cfg["_last_summary"] = summary
            cfg["_last_emat"] = emat

        elif choice == "4":
            pt   = PageTable(cfg["num_pages"], cfg["num_frames"], cfg["seed"])
            refs = cfg.pop("_custom_refs", None) or generate_random_references(
                cfg["ref_count"], cfg["num_pages"],
                cfg["page_size"], cfg["locality"], cfg["seed"]
            )
            raw_min  = input("  Sweep from TLB size [2]: ").strip() or "2"
            raw_max  = input("  Sweep to   TLB size [16]: ").strip() or "16"
            raw_step = input("  Step [2]: ").strip() or "2"
            sizes = list(range(int(raw_min), int(raw_max)+1, int(raw_step)))

            print(f"\n  Sweeping TLB sizes: {sizes}")
            lru_res  = sweep_tlb_sizes(sizes, "LRU",  refs, pt,
                                       cfg["tlb_time"], cfg["mem_time"], cfg["page_size"])
            fifo_res = sweep_tlb_sizes(sizes, "FIFO", refs, pt,
                                       cfg["tlb_time"], cfg["mem_time"], cfg["page_size"])

            print_comparison_table(lru_res, fifo_res)
            cfg["_lru_results"]  = lru_res
            cfg["_fifo_results"] = fifo_res

        elif choice == "5":
            pt = PageTable(cfg["num_pages"], cfg["num_frames"], cfg["seed"])
            pt.display()

        elif choice == "6":
            path = input("  Save path [results.csv]: ").strip() or "results.csv"
            lru_res  = cfg.get("_lru_results", [])
            fifo_res = cfg.get("_fifo_results", [])
            log      = cfg.get("_last_log", [])
            if lru_res or fifo_res:
                export_to_csv(lru_res + fifo_res, path)
            if log:
                log_path = path.replace(".csv", "_trace.csv")
                export_log_to_csv(log, log_path)

        elif choice == "7":
            lru_res  = cfg.get("_lru_results", [])
            fifo_res = cfg.get("_fifo_results", [])
            if not lru_res or not fifo_res:
                print("  Run Sweep Analysis (option 4) first.")
            else:
                plot_hit_ratio_vs_emat(lru_res, fifo_res)

        else:
            print("  Invalid option. Try again.")


# ═══════════════════════════════════════════════════════════════════
#  Entry point
# ═══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    if "--cli" in sys.argv:
        # ── Terminal menu mode ────────────────────────────────
        cli_menu()
    else:
        # ── GUI mode ──────────────────────────────────────────
        app = TLBAnalyzerGUI()
        app.mainloop()
