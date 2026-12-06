"""Desktop control and interactive simulator for the FIFO Digital Design Lab.

Run with: python app.py
Uses only Python standard-library Tkinter.
"""

from __future__ import annotations

import csv
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

from src.fifo import SynchronousFIFO, CycleResult
from src.verification import run_all_suites, run_suite_by_name, SUITE_FUNCTIONS, SuiteResult
from src.reporting import export_campaign


ROOT = Path(__file__).resolve().parent
REPORT_DIR = ROOT / "reports"
EXPORT_DIR = REPORT_DIR / "power_bi_exports"

BG = "#0B1220"
PANEL = "#121E2D"
PANEL_ALT = "#172638"
PANEL_SOFT = "#1C3045"
TEXT = "#ECF3FA"
MUTED = "#9AAEC2"
CYAN = "#36B9D6"
GREEN = "#26B47D"
RED = "#E15D67"
AMBER = "#E9AE4B"
PURPLE = "#9A85E8"


class FIFODigitalDesignLab:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Synchronous FIFO | Digital Design & Verification Lab")
        self.root.geometry("1260x800")
        self.root.minsize(1080, 700)
        self.root.configure(bg=BG)

        self.fifo = SynchronousFIFO(width=8, depth=8)
        self.last_cycle_result: CycleResult | None = None
        self.last_controls = {"wr": False, "rd": False, "reset": False, "data": None}
        self.manual_trace: list[dict] = []
        self.event_queue: queue.Queue = queue.Queue()
        self.busy = False
        self.latest_results: list[SuiteResult] = []
        self.latest_export: dict | None = None
        self.suite_row_ids: dict[str, str] = {}
        self.flag_value_labels: dict[str, tk.Label] = {}
        self.register_value_labels: dict[str, tk.Label] = {}
        self.signal_value_labels: dict[str, tk.Label] = {}

        self._setup_style()
        self._build_shell()
        self._build_simulator_tab()
        self._build_architecture_tab()
        self._build_verification_tab()
        self._build_reports_tab()
        self._refresh_all()
        self.root.after(100, self._process_events)

    # ------------------------------------------------------------------
    # Styling and shell
    # ------------------------------------------------------------------
    def _setup_style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure(
            "TNotebook.Tab", background=PANEL_ALT, foreground=MUTED,
            padding=(18, 10), font=("Segoe UI", 10, "bold")
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", CYAN)],
            foreground=[("selected", "#07121D")]
        )
        style.configure(
            "Treeview", background=PANEL, fieldbackground=PANEL,
            foreground=TEXT, rowheight=28, borderwidth=0,
            font=("Consolas", 9)
        )
        style.configure(
            "Treeview.Heading", background=PANEL_SOFT,
            foreground=TEXT, font=("Segoe UI", 9, "bold"), relief="flat"
        )
        style.map("Treeview", background=[("selected", "#245B78")])
        style.configure(
            "Vertical.TScrollbar", background=PANEL_ALT,
            troughcolor=BG, bordercolor=BG, arrowcolor=TEXT
        )
        style.configure(
            "Horizontal.TProgressbar", troughcolor=PANEL_ALT,
            background=GREEN, bordercolor=PANEL_ALT,
            lightcolor=GREEN, darkcolor=GREEN
        )

    def _build_shell(self) -> None:
        header = tk.Frame(self.root, bg="#101C2B", height=82)
        header.pack(fill="x")
        header.pack_propagate(False)

        title_frame = tk.Frame(header, bg="#101C2B")
        title_frame.pack(side="left", fill="y", padx=24, pady=13)
        tk.Label(
            title_frame, text="SYNCHRONOUS FIFO",
            bg="#101C2B", fg=TEXT, font=("Segoe UI", 21, "bold")
        ).pack(anchor="w")
        tk.Label(
            title_frame, text="DIGITAL DESIGN  •  CYCLE SIMULATION  •  VERIFICATION LAB",
            bg="#101C2B", fg=CYAN, font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", pady=(2, 0))

        self.header_status = tk.Label(
            header, text="MODEL READY", bg="#173A34", fg="#8AE0B7",
            font=("Segoe UI", 9, "bold"), padx=15, pady=8
        )
        self.header_status.pack(side="right", padx=24, pady=22)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=15, pady=(12, 8))

        self.sim_tab = tk.Frame(self.notebook, bg=BG)
        self.arch_tab = tk.Frame(self.notebook, bg=BG)
        self.verify_tab = tk.Frame(self.notebook, bg=BG)
        self.reports_tab = tk.Frame(self.notebook, bg=BG)

        self.notebook.add(self.sim_tab, text="  FIFO SIMULATOR  ")
        self.notebook.add(self.arch_tab, text="  ARCHITECTURE & SIGNALS  ")
        self.notebook.add(self.verify_tab, text="  VERIFICATION LAB  ")
        self.notebook.add(self.reports_tab, text="  PERFORMANCE & REPORTS  ")

        self.footer = tk.Label(
            self.root, text="READY  |  Python behavioral model",
            bg="#101C2B", fg=MUTED, anchor="w",
            padx=20, pady=7, font=("Segoe UI", 9)
        )
        self.footer.pack(fill="x")

    # ------------------------------------------------------------------
    # Reusable widgets
    # ------------------------------------------------------------------
    def _section(self, parent, title: str, subtitle: str | None = None) -> tk.Frame:
        frame = tk.Frame(parent, bg=PANEL, highlightbackground="#263B50", highlightthickness=1)
        heading = tk.Frame(frame, bg=PANEL)
        heading.pack(fill="x", padx=13, pady=(10, 7))
        tk.Label(
            heading, text=title.upper(), bg=PANEL, fg=TEXT,
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")
        if subtitle:
            tk.Label(
                heading, text=subtitle, bg=PANEL, fg=MUTED,
                font=("Segoe UI", 8)
            ).pack(anchor="w", pady=(2, 0))
        return frame

    def _button(self, parent, text: str, command, color: str = CYAN, fg: str = "#07121D") -> tk.Button:
        return tk.Button(
            parent, text=text, command=command, bg=color, fg=fg,
            activebackground="#5CC9E0", activeforeground="#07121D",
            relief="flat", bd=0, cursor="hand2",
            font=("Segoe UI", 9, "bold"), padx=12, pady=9
        )

    def _signal_card(self, parent, label: str, value: str = "0", color: str = TEXT) -> tk.Label:
        card = tk.Frame(parent, bg=PANEL_ALT, highlightbackground="#2C4155", highlightthickness=1)
        card.pack(side="left", fill="both", expand=True, padx=4, pady=3)
        tk.Label(card, text=label, bg=PANEL_ALT, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(7, 0))
        value_label = tk.Label(card, text=value, bg=PANEL_ALT, fg=color, font=("Consolas", 16, "bold"))
        value_label.pack(anchor="w", padx=10, pady=(1, 7))
        return value_label

    def _log(self, widget: tk.Text, message: str) -> None:
        widget.configure(state="normal")
        widget.insert("end", message)
        widget.see("end")
        widget.configure(state="disabled")

    # ------------------------------------------------------------------
    # FIFO Simulator tab
    # ------------------------------------------------------------------
    def _build_simulator_tab(self) -> None:
        outer = tk.Frame(self.sim_tab, bg=BG)
        outer.pack(fill="both", expand=True, padx=8, pady=8)
        outer.columnconfigure(0, weight=0, minsize=315)
        outer.columnconfigure(1, weight=1)
        outer.rowconfigure(0, weight=1)

        controls = self._section(outer, "Input & Clock Controls", "Choose the FIFO configuration and drive its input signals.")
        controls.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        view = tk.Frame(outer, bg=BG)
        view.grid(row=0, column=1, sticky="nsew")
        view.columnconfigure(0, weight=1)
        view.rowconfigure(2, weight=1)

        # Configuration
        tk.Label(controls, text="DATA WIDTH", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=14, pady=(7, 3))
        self.width_var = tk.StringVar(value="8")
        self.width_combo = ttk.Combobox(controls, textvariable=self.width_var, values=["4", "8", "16", "32"], state="readonly", width=25)
        self.width_combo.pack(fill="x", padx=14)

        tk.Label(controls, text="FIFO DEPTH (1–64)", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=14, pady=(12, 3))
        self.depth_var = tk.StringVar(value="8")
        self.depth_entry = tk.Entry(controls, textvariable=self.depth_var, bg="#0C1724", fg=TEXT, insertbackground=TEXT, relief="flat", font=("Consolas", 11))
        self.depth_entry.pack(fill="x", padx=14, ipady=7)

        self._button(controls, "APPLY CONFIGURATION / RESET", self._apply_configuration, PURPLE, "#0B1020").pack(fill="x", padx=14, pady=(12, 14))
        self._separator(controls)

        tk.Label(controls, text="DATA_IN (DECIMAL OR HEX)", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=14, pady=(12, 3))
        self.data_var = tk.StringVar(value="25")
        self.data_entry = tk.Entry(controls, textvariable=self.data_var, bg="#0C1724", fg=TEXT, insertbackground=TEXT, relief="flat", font=("Consolas", 13))
        self.data_entry.pack(fill="x", padx=14, ipady=8)
        self.input_range_label = tk.Label(controls, text="Valid range: 0 to 255", bg=PANEL, fg=MUTED, font=("Segoe UI", 8))
        self.input_range_label.pack(anchor="w", padx=14, pady=(3, 8))

        enables = tk.Frame(controls, bg=PANEL)
        enables.pack(fill="x", padx=14, pady=4)
        self.wr_var = tk.BooleanVar(value=True)
        self.rd_var = tk.BooleanVar(value=False)
        self.reset_var = tk.BooleanVar(value=False)
        self.wr_check = tk.Checkbutton(enables, text="WR_EN", variable=self.wr_var, bg=PANEL, fg=GREEN, selectcolor="#0C1724", activebackground=PANEL, activeforeground=GREEN, font=("Segoe UI", 10, "bold"))
        self.wr_check.pack(side="left", padx=(0, 15))
        self.rd_check = tk.Checkbutton(enables, text="RD_EN", variable=self.rd_var, bg=PANEL, fg=CYAN, selectcolor="#0C1724", activebackground=PANEL, activeforeground=CYAN, font=("Segoe UI", 10, "bold"))
        self.rd_check.pack(side="left", padx=(0, 15))
        self.reset_check = tk.Checkbutton(enables, text="RESET", variable=self.reset_var, bg=PANEL, fg=AMBER, selectcolor="#0C1724", activebackground=PANEL, activeforeground=AMBER, font=("Segoe UI", 10, "bold"))
        self.reset_check.pack(side="left")

        self._button(controls, "APPLY RISING CLOCK EDGE  ↑", self._apply_clock, GREEN).pack(fill="x", padx=14, pady=(12, 5))
        action_row = tk.Frame(controls, bg=PANEL)
        action_row.pack(fill="x", padx=10, pady=4)
        self._button(action_row, "WRITE ONE EDGE", lambda: self._perform_edge(write=True, read=False), "#245B83", TEXT).pack(side="left", fill="x", expand=True, padx=4)
        self._button(action_row, "READ ONE EDGE", lambda: self._perform_edge(write=False, read=True), "#7256A9", TEXT).pack(side="left", fill="x", expand=True, padx=4)
        self._button(controls, "SYNCHRONOUS RESET", self._reset_fifo, RED, "#FFFFFF").pack(fill="x", padx=14, pady=(5, 8))
        self._button(controls, "CLEAR MANUAL HISTORY", self._clear_manual_history, PANEL_SOFT, TEXT).pack(fill="x", padx=14, pady=(0, 14))

        # Top signal monitor
        signal_section = self._section(view, "Live Input / Output Signals", "Values shown here update after each simulated rising clock edge.")
        signal_section.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        signal_row = tk.Frame(signal_section, bg=PANEL)
        signal_row.pack(fill="x", padx=8, pady=(0, 8))
        for key, label, initial in [
            ("clk", "CLOCK", "IDLE"), ("wr", "WR_EN", "0"), ("rd", "RD_EN", "0"),
            ("reset", "RESET", "0"), ("din", "DATA_IN", "25"), ("dout", "DATA_OUT", "—")
        ]:
            self.signal_value_labels[key] = self._signal_card(signal_row, label, initial, CYAN)

        # Middle memory and state panels
        middle = tk.Frame(view, bg=BG)
        middle.grid(row=1, column=0, sticky="nsew", pady=(0, 8))
        middle.columnconfigure(0, weight=3)
        middle.columnconfigure(1, weight=2)

        memory_section = self._section(middle, "FIFO Memory Array", "Each row is one storage address; RP and WP mark the active pointers.")
        memory_section.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        mem_frame = tk.Frame(memory_section, bg=PANEL)
        mem_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.memory_tree = ttk.Treeview(mem_frame, columns=("address", "data", "hex", "pointer"), show="headings", height=9)
        for col, title, width in [("address", "ADDRESS", 65), ("data", "DATA (DEC)", 85), ("hex", "DATA (HEX)", 85), ("pointer", "POINTER", 78)]:
            self.memory_tree.heading(col, text=title)
            self.memory_tree.column(col, width=width, anchor="center")
        self.memory_tree.pack(side="left", fill="both", expand=True)
        mem_scroll = ttk.Scrollbar(mem_frame, orient="vertical", command=self.memory_tree.yview)
        mem_scroll.pack(side="right", fill="y")
        self.memory_tree.configure(yscrollcommand=mem_scroll.set)
        self.memory_tree.tag_configure("read", foreground=CYAN)
        self.memory_tree.tag_configure("write", foreground=GREEN)
        self.memory_tree.tag_configure("both", foreground=AMBER)
        self.memory_tree.tag_configure("occupied", foreground=TEXT)
        self.memory_tree.tag_configure("empty", foreground="#71849A")

        state_section = self._section(middle, "Internal Registers & Flags", "Live state after the most recent simulated edge.")
        state_section.grid(row=0, column=1, sticky="nsew")
        registers = tk.Frame(state_section, bg=PANEL)
        registers.pack(fill="x", padx=8, pady=(0, 8))
        for key, title in [("count", "COUNT"), ("wp", "WRITE PTR"), ("rp", "READ PTR")]:
            self.register_value_labels[key] = self._signal_card(registers, title, "0", TEXT)
        flags = tk.Frame(state_section, bg=PANEL)
        flags.pack(fill="x", padx=8, pady=5)
        for index, (key, title) in enumerate([
            ("full", "FULL"), ("empty", "EMPTY"),
            ("overflow", "OVERFLOW"), ("underflow", "UNDERFLOW")
        ]):
            card = tk.Frame(flags, bg=PANEL_ALT, highlightbackground="#2C4155", highlightthickness=1)
            card.grid(row=index // 2, column=index % 2, sticky="ew", padx=3, pady=3)
            tk.Label(card, text=title, bg=PANEL_ALT, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=9, pady=(6, 0))
            value_label = tk.Label(card, text="0  CLEAR", bg=PANEL_ALT, fg=MUTED, font=("Consolas", 12, "bold"))
            value_label.pack(anchor="w", padx=9, pady=(1, 6))
            self.flag_value_labels[key] = value_label
        flags.columnconfigure(0, weight=1)
        flags.columnconfigure(1, weight=1)
        self.status_summary = tk.Label(state_section, text="FIFO EMPTY  |  COUNT = 0", bg="#0C1724", fg=CYAN, font=("Segoe UI", 9, "bold"), padx=10, pady=10)
        self.status_summary.pack(fill="x", padx=10, pady=(5, 10))

        history_section = self._section(view, "Clock Edge History", "Most recent manual simulator operations.")
        history_section.grid(row=2, column=0, sticky="nsew")
        hist_frame = tk.Frame(history_section, bg=PANEL)
        hist_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        hist_columns = ("cycle", "wr", "rd", "reset", "din", "dout", "count", "flags", "result")
        self.history_tree = ttk.Treeview(hist_frame, columns=hist_columns, show="headings", height=7)
        hist_titles = {"cycle": "EDGE", "wr": "WR_EN", "rd": "RD_EN", "reset": "RESET", "din": "DATA_IN", "dout": "DATA_OUT", "count": "COUNT", "flags": "FULL/EMPTY", "result": "EVENT"}
        widths = {"cycle": 60, "wr": 60, "rd": 60, "reset": 65, "din": 80, "dout": 85, "count": 65, "flags": 105, "result": 180}
        for col in hist_columns:
            self.history_tree.heading(col, text=hist_titles[col])
            self.history_tree.column(col, width=widths[col], anchor="center")
        self.history_tree.pack(fill="both", expand=True)

    def _separator(self, parent: tk.Widget) -> None:
        tk.Frame(parent, bg="#2A4054", height=1).pack(fill="x", padx=14, pady=2)

    def _parse_data(self) -> int | None:
        raw = self.data_var.get().strip()
        if not raw:
            return None
        try:
            return int(raw, 0)
        except ValueError as exc:
            raise ValueError("DATA_IN must be a decimal value (25) or hexadecimal value (0x19).") from exc

    def _apply_configuration(self) -> None:
        try:
            width = int(self.width_var.get())
            depth = int(self.depth_var.get())
            new_fifo = SynchronousFIFO(width, depth)
        except (ValueError, TypeError) as exc:
            messagebox.showerror("Invalid FIFO Configuration", str(exc))
            return
        self.fifo = new_fifo
        self.manual_trace.clear()
        self.last_cycle_result = None
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        self.last_controls = {"wr": False, "rd": False, "reset": True, "data": None}
        self.signal_value_labels["dout"].config(text="—")
        self.footer.config(text=f"CONFIGURATION APPLIED  |  WIDTH={width}  |  DEPTH={depth}")
        self.header_status.config(text="SIMULATOR READY", bg="#173A34", fg="#8AE0B7")
        self._refresh_all()

    def _reset_fifo(self) -> None:
        result = self.fifo.clock(reset=True)
        self.last_cycle_result = result
        self.last_controls = {"wr": False, "rd": False, "reset": True, "data": None}
        self._record_manual_result(result, None, False, False, True)
        self._refresh_all()
        self.footer.config(text=f"SYNCHRONOUS RESET APPLIED AT EDGE {result.cycle}")

    def _apply_clock(self) -> None:
        self._perform_edge()

    def _perform_edge(self, write: bool | None = None, read: bool | None = None) -> None:
        wr = self.wr_var.get() if write is None else write
        rd = self.rd_var.get() if read is None else read
        rst = self.reset_var.get()
        try:
            data = self._parse_data()
            if wr and data is None and not rst:
                raise ValueError("Enter DATA_IN before asserting WR_EN.")
            result = self.fifo.clock(write_en=wr, read_en=rd, data_in=data, reset=rst)
        except (ValueError, TypeError, RuntimeError) as exc:
            messagebox.showerror("Invalid Input / Simulation Error", str(exc))
            return
        self.last_cycle_result = result
        self.last_controls = {"wr": wr, "rd": rd, "reset": rst, "data": data}
        self._record_manual_result(result, data, wr, rd, rst)
        self._refresh_all()
        if rst:
            description = "RESET PRIORITY — READ/WRITE NOT ACCEPTED"
        elif result.overflow:
            description = "OVERFLOW — WRITE REJECTED (FIFO WAS FULL)"
        elif result.underflow:
            description = "UNDERFLOW — READ REJECTED (FIFO WAS EMPTY)"
        elif result.write_accepted and result.read_accepted:
            description = "SIMULTANEOUS READ + WRITE ACCEPTED"
        elif result.write_accepted:
            description = "WRITE ACCEPTED"
        elif result.read_accepted:
            description = "READ ACCEPTED"
        else:
            description = "NO OPERATION"
        self.footer.config(text=f"RISING EDGE {result.cycle}  |  {description}")

    def _record_manual_result(self, result: CycleResult, data: int | None, wr: bool, rd: bool, reset: bool) -> None:
        row = {
            "Cycle": result.cycle,
            "Clock_Edge": "RISING",
            "WR_EN": int(wr),
            "RD_EN": int(rd),
            "RESET": int(reset),
            "DATA_IN": data,
            "Write_Accepted": int(result.write_accepted),
            "Read_Accepted": int(result.read_accepted),
            "DATA_OUT": result.data_out,
            "DATA_OUT_VALID": int(result.data_out_valid),
            "WRITE_POINTER": self.fifo.write_pointer,
            "READ_POINTER": self.fifo.read_pointer,
            "COUNT": self.fifo.count,
            "FULL": int(self.fifo.full),
            "EMPTY": int(self.fifo.empty),
            "OVERFLOW": int(self.fifo.overflow),
            "UNDERFLOW": int(self.fifo.underflow),
        }
        self.manual_trace.append(row)
        event = "RESET" if reset else (
            "OVERFLOW" if result.overflow else "UNDERFLOW" if result.underflow else
            "READ + WRITE" if result.write_accepted and result.read_accepted else
            "WRITE" if result.write_accepted else "READ" if result.read_accepted else "IDLE"
        )
        display_out = result.data_out if result.data_out_valid else (self.fifo.data_out if self.fifo.data_out is not None else "—")
        values = (
            result.cycle, int(wr), int(rd), int(reset),
            data if data is not None else "—", display_out,
            self.fifo.count, f"{int(self.fifo.full)}/{int(self.fifo.empty)}", event
        )
        self.history_tree.insert("", 0, values=values)
        children = self.history_tree.get_children()
        for child in children[100:]:
            self.history_tree.delete(child)

    def _clear_manual_history(self) -> None:
        self.manual_trace.clear()
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        self.footer.config(text="MANUAL CLOCK HISTORY CLEARED; FIFO STATE UNCHANGED")

    def _refresh_all(self) -> None:
        self._refresh_simulator()
        self._draw_architecture()
        self._refresh_reports()

    def _refresh_simulator(self) -> None:
        state = self.fifo.snapshot()
        controls = self.last_controls
        self.input_range_label.config(text=f"Valid range: 0 to {state['max_data']:,}  |  {state['width']}-bit bus")
        self.signal_value_labels["clk"].config(text=f"↑ EDGE {state['cycle_count']}", fg=GREEN)
        self.signal_value_labels["wr"].config(text=str(int(controls["wr"])), fg=GREEN if controls["wr"] else MUTED)
        self.signal_value_labels["rd"].config(text=str(int(controls["rd"])), fg=CYAN if controls["rd"] else MUTED)
        self.signal_value_labels["reset"].config(text=str(int(controls["reset"])), fg=AMBER if controls["reset"] else MUTED)
        self.signal_value_labels["din"].config(text="—" if controls["data"] is None else str(controls["data"]), fg=TEXT)
        self.signal_value_labels["dout"].config(text="—" if state["data_out"] is None else str(state["data_out"]), fg=CYAN)

        self.register_value_labels["count"].config(text=str(state["count"]))
        self.register_value_labels["wp"].config(text=str(state["write_pointer"]))
        self.register_value_labels["rp"].config(text=str(state["read_pointer"]))

        flag_info = {
            "full": (state["full"], RED),
            "empty": (state["empty"], AMBER),
            "overflow": (state["overflow"], RED),
            "underflow": (state["underflow"], RED),
        }
        for name, (active, active_color) in flag_info.items():
            self.flag_value_labels[name].config(text="1  ASSERTED" if active else "0  CLEAR", fg=active_color if active else MUTED)

        if state["full"]:
            summary = "FIFO FULL  |  NO FREE STORAGE LOCATIONS"
            color = RED
        elif state["empty"]:
            summary = "FIFO EMPTY  |  NO VALID DATA STORED"
            color = AMBER
        else:
            summary = f"FIFO ACTIVE  |  {state['count']} OF {state['depth']} LOCATIONS OCCUPIED"
            color = GREEN
        self.status_summary.config(text=summary, fg=color)

        for item in self.memory_tree.get_children():
            self.memory_tree.delete(item)
        for address, value in enumerate(state["memory"]):
            is_rp = address == state["read_pointer"]
            is_wp = address == state["write_pointer"]
            pointer = "RP / WP" if is_rp and is_wp else "RP" if is_rp else "WP" if is_wp else "—"
            tag = "both" if is_rp and is_wp else "read" if is_rp else "write" if is_wp else "occupied" if value is not None else "empty"
            data_text = "EMPTY" if value is None else str(value)
            hex_text = "—" if value is None else f"0x{value:0{max(2, (state['width'] + 3) // 4)}X}"
            self.memory_tree.insert("", "end", values=(f"[{address}]", data_text, hex_text, pointer), tags=(tag,))

    # ------------------------------------------------------------------
    # Architecture tab
    # ------------------------------------------------------------------
    def _build_architecture_tab(self) -> None:
        outer = tk.Frame(self.arch_tab, bg=BG)
        outer.pack(fill="both", expand=True, padx=10, pady=10)
        title = tk.Label(outer, text="SYNCHRONOUS FIFO — INTERNAL ARCHITECTURE", bg=BG, fg=TEXT, font=("Segoe UI", 15, "bold"))
        title.pack(anchor="w", pady=(0, 4))
        tk.Label(outer, text="Conceptual block diagram linked to the live Python model state.", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 10))

        self.arch_canvas = tk.Canvas(outer, bg="#0E1926", highlightthickness=1, highlightbackground="#294258", height=430, width=1200)
        self.arch_canvas.pack(fill="x", expand=False)
        self.arch_canvas.bind("<Configure>", lambda _event: self._draw_architecture())
        self._draw_architecture()

        bottom = tk.Frame(outer, bg=BG)
        bottom.pack(fill="both", expand=True, pady=(12, 0))
        explanations = [
            ("WRITE POINTER", "Address of the next accepted write. It advances only when a write is accepted."),
            ("READ POINTER", "Address of the oldest stored item. It advances only when a read is accepted."),
            ("OCCUPANCY COUNT", "Number of entries currently stored. It changes by accepted writes minus accepted reads."),
            ("FULL / EMPTY", "FULL is true at COUNT = DEPTH. EMPTY is true at COUNT = 0."),
            ("OVERFLOW / UNDERFLOW", "One-edge event indicators for write requests while full and read requests while empty."),
        ]
        for i, (heading, body) in enumerate(explanations):
            card = tk.Frame(bottom, bg=PANEL, highlightbackground="#263B50", highlightthickness=1)
            card.grid(row=i // 3, column=i % 3, sticky="nsew", padx=4, pady=4)
            tk.Label(card, text=heading, bg=PANEL, fg=CYAN, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(8, 3))
            tk.Label(card, text=body, bg=PANEL, fg=TEXT, justify="left", wraplength=300, font=("Segoe UI", 9)).pack(anchor="w", padx=10, pady=(0, 9))
        for col in range(3):
            bottom.columnconfigure(col, weight=1)

    def _draw_architecture(self) -> None:
        if not hasattr(self, "arch_canvas"):
            return
        canvas = self.arch_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 1000)
        height = max(canvas.winfo_height(), 420)
        canvas.configure(scrollregion=(0, 0, width, height))
        state = self.fifo.snapshot()

        def block(x1, y1, x2, y2, title, subtitle, color):
            canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#78BBD1", width=2)
            canvas.create_text((x1 + x2) / 2, y1 + 25, text=title, fill="white", font=("Segoe UI", 12, "bold"))
            canvas.create_text((x1 + x2) / 2, y1 + 58, text=subtitle, fill="#D7E6F0", font=("Segoe UI", 9), justify="center")

        def arrow(x1, y1, x2, y2, text):
            canvas.create_line(x1, y1, x2, y2, fill=CYAN, width=3, arrow=tk.LAST)
            canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2 - 13, text=text, fill=CYAN, font=("Consolas", 9, "bold"))

        block(35, 135, 205, 245, "INPUT BUS", f"DATA_IN  [{state['width']}-bit]\nWR_EN / RD_EN / RESET", "#204C68")
        block(270, 70, 490, 160, "WRITE CONTROL", f"WRITE PTR = {state['write_pointer']}\nAccept if COUNT < DEPTH", "#205A4B")
        block(270, 220, 490, 310, "READ CONTROL", f"READ PTR = {state['read_pointer']}\nAccept if COUNT > 0", "#55457E")
        block(565, 115, 830, 280, "FIFO MEMORY ARRAY", f"DEPTH = {state['depth']} LOCATIONS\nOCCUPANCY = {state['count']} / {state['depth']}\nFULL = {int(state['full'])}   EMPTY = {int(state['empty'])}", "#244A6E")
        block(900, 135, 1120, 245, "OUTPUT BUS", f"DATA_OUT = {state['data_out'] if state['data_out'] is not None else '—'}\nDATA_OUT_VALID = {int(self.last_cycle_result.data_out_valid) if self.last_cycle_result else 0}", "#6B4A32")
        arrow(205, 165, 270, 120, "control")
        arrow(205, 210, 270, 265, "control")
        arrow(490, 120, 565, 155, "write data")
        arrow(565, 240, 490, 265, "read data")
        arrow(830, 195, 900, 195, "DATA_OUT")
        canvas.create_text(560, 35, text="ONE COMMON SIMULATED CLOCK EDGE CONTROLS BOTH OPERATIONS", fill=AMBER, font=("Segoe UI", 10, "bold"))
        canvas.create_text(560, 355, text=f"EDGE COUNT: {state['cycle_count']}     |     OVERFLOW: {int(state['overflow'])}     |     UNDERFLOW: {int(state['underflow'])}", fill=TEXT, font=("Consolas", 11, "bold"))
        canvas.create_text(560, 390, text="Pointer movement and flag updates are calculated by the Python behavioral FIFO model.", fill=MUTED, font=("Segoe UI", 9))

    # ------------------------------------------------------------------
    # Verification tab
    # ------------------------------------------------------------------
    def _build_verification_tab(self) -> None:
        outer = tk.Frame(self.verify_tab, bg=BG)
        outer.pack(fill="both", expand=True, padx=9, pady=9)
        top = tk.Frame(outer, bg=BG)
        top.pack(fill="x", pady=(0, 8))
        tk.Label(top, text="VERIFICATION CAMPAIGN", bg=BG, fg=TEXT, font=("Segoe UI", 15, "bold")).pack(side="left")
        self.verify_status = tk.Label(top, text="READY", bg="#173A34", fg="#8AE0B7", padx=12, pady=6, font=("Segoe UI", 9, "bold"))
        self.verify_status.pack(side="right")

        controls = tk.Frame(outer, bg=PANEL, highlightbackground="#263B50", highlightthickness=1)
        controls.pack(fill="x", pady=(0, 9))
        self.run_all_button = self._button(controls, "RUN ALL 7 VERIFICATION SUITES", self._run_all_verification, GREEN)
        self.run_all_button.pack(side="left", padx=10, pady=9)
        self.run_selected_button = self._button(controls, "RUN SELECTED SUITE", self._run_selected_verification, "#245B83", TEXT)
        self.run_selected_button.pack(side="left", padx=5, pady=9)
        self.progress = ttk.Progressbar(controls, mode="determinate", maximum=7)
        self.progress.pack(side="left", fill="x", expand=True, padx=15, pady=10)

        table_frame = self._section(outer, "Suite Results", "Select a row to run one suite, or run the full campaign.")
        table_frame.pack(fill="x", pady=(0, 9))
        self.verify_tree = ttk.Treeview(table_frame, columns=("status", "checks", "passed", "failed", "duration"), show="tree headings", height=7)
        self.verify_tree.heading("#0", text="VERIFICATION MODULE")
        for col, title in [("status", "STATUS"), ("checks", "CHECKS"), ("passed", "PASSED"), ("failed", "FAILED"), ("duration", "TIME (s)")]:
            self.verify_tree.heading(col, text=title)
            self.verify_tree.column(col, width=105, anchor="center")
        self.verify_tree.column("#0", width=330)
        self.verify_tree.pack(fill="x", padx=10, pady=(0, 10))
        self.verify_tree.tag_configure("PASS", foreground=GREEN)
        self.verify_tree.tag_configure("FAIL", foreground=RED)
        for name, _function in SUITE_FUNCTIONS:
            self.verify_tree.insert("", "end", iid=name, text=name, values=("NOT RUN", "—", "—", "—", "—"))

        log_section = self._section(outer, "Verification Execution Log", "Reference scoreboard and invariant results from the Python verification model.")
        log_section.pack(fill="both", expand=True)
        log_frame = tk.Frame(log_section, bg="#08111C")
        log_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.verify_log = tk.Text(log_frame, bg="#08111C", fg="#BFE7D4", insertbackground=TEXT, font=("Consolas", 9), relief="flat", wrap="word", height=12)
        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.verify_log.yview)
        self.verify_log.configure(yscrollcommand=scroll.set, state="disabled")
        self.verify_log.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self._log(self.verify_log, "Verification lab ready. Run a suite to see check counts and detailed outcomes.\n")

    def _set_busy(self, busy: bool) -> None:
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.run_all_button.config(state=state)
        self.run_selected_button.config(state=state)
        if busy:
            self.header_status.config(text="VERIFICATION RUNNING", bg="#4B3C1C", fg="#F6D28B")
            self.verify_status.config(text="RUNNING", bg="#4B3C1C", fg="#F6D28B")
        else:
            self.header_status.config(text="MODEL READY", bg="#173A34", fg="#8AE0B7")
            self.verify_status.config(text="READY", bg="#173A34", fg="#8AE0B7")

    def _run_all_verification(self) -> None:
        if self.busy:
            return
        self._set_busy(True)
        self.progress.configure(value=0)
        for name, _function in SUITE_FUNCTIONS:
            self.verify_tree.item(name, values=("RUNNING", "—", "—", "—", "—"))
        self._log(self.verify_log, "\n" + "=" * 75 + "\nSTARTING ALL SEVEN VERIFICATION SUITES\n" + "=" * 75 + "\n")
        threading.Thread(target=self._verification_worker, daemon=True).start()

    def _verification_worker(self) -> None:
        try:
            results = run_all_suites(
                lambda name, result: self.event_queue.put(("suite_progress", name, result))
            )
            export_info = export_campaign(results, REPORT_DIR)
            self.event_queue.put(("campaign_done", results, export_info))
        except Exception as exc:
            self.event_queue.put(("worker_error", str(exc)))

    def _run_selected_verification(self) -> None:
        if self.busy:
            return
        selection = self.verify_tree.selection()
        if not selection:
            messagebox.showinfo("Select a Suite", "Select one verification module first.")
            return
        name = selection[0]
        self._set_busy(True)
        self._log(self.verify_log, f"\nRUNNING SELECTED SUITE: {name}\n")
        threading.Thread(target=self._single_suite_worker, args=(name,), daemon=True).start()

    def _single_suite_worker(self, name: str) -> None:
        try:
            result = run_suite_by_name(name)
            self.event_queue.put(("single_done", result))
        except Exception as exc:
            self.event_queue.put(("worker_error", str(exc)))

    def _process_events(self) -> None:
        try:
            while True:
                event = self.event_queue.get_nowait()
                kind = event[0]
                if kind == "suite_progress":
                    _kind, name, result = event
                    self._update_suite_row(result)
                    self._log(self.verify_log, f"{result.status:4}  {name}  |  {result.passed}/{result.checks} passed  |  {result.duration_seconds:.4f}s\n")
                    self.progress.step(1)
                elif kind == "campaign_done":
                    _kind, results, export_info = event
                    self.latest_results = results
                    self.latest_export = export_info
                    self._set_busy(False)
                    self._refresh_reports()
                    failures = sum(r.failed for r in results)
                    self.verify_status.config(text="ALL PASSED" if failures == 0 else "FAILURES DETECTED", bg="#173A34" if failures == 0 else "#4A2028", fg="#8AE0B7" if failures == 0 else "#FFB3B8")
                    self._log(self.verify_log, "\nCAMPAIGN COMPLETE\n")
                    self._log(self.verify_log, f"Suites: {len(results)}  |  Passed: {sum(r.status == 'PASS' for r in results)}  |  Failed checks: {failures}\n")
                    self._log(self.verify_log, f"Power BI exports: {export_info['export_dir']}\n")
                    self.footer.config(text="VERIFICATION CAMPAIGN COMPLETE  |  REPORTS UPDATED")
                    self.header_status.config(text="CAMPAIGN COMPLETE", bg="#173A34", fg="#8AE0B7" if failures == 0 else "#FFB3B8")
                elif kind == "single_done":
                    _kind, result = event
                    self._update_suite_row(result)
                    self._set_busy(False)
                    self._log(self.verify_log, f"\n{result.status}: {result.name} — {result.passed}/{result.checks} checks, {result.failed} failed, {result.duration_seconds:.5f}s\n")
                    self.footer.config(text=f"SINGLE SUITE COMPLETE  |  {result.name}  |  {result.status}")
                elif kind == "worker_error":
                    self._set_busy(False)
                    self._log(self.verify_log, "\nERROR: " + event[1] + "\n")
                    messagebox.showerror("Verification Error", event[1])
        except queue.Empty:
            pass
        self.root.after(100, self._process_events)

    def _update_suite_row(self, result: SuiteResult) -> None:
        self.verify_tree.item(
            result.name,
            values=(result.status, result.checks, result.passed, result.failed, f"{result.duration_seconds:.4f}"),
            tags=(result.status,),
        )

    # ------------------------------------------------------------------
    # Performance and Reports tab
    # ------------------------------------------------------------------
    def _build_reports_tab(self) -> None:
        outer = tk.Frame(self.reports_tab, bg=BG)
        outer.pack(fill="both", expand=True, padx=10, pady=10)
        tk.Label(outer, text="PERFORMANCE & REPORT CENTER", bg=BG, fg=TEXT, font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(outer, text="Metrics are measured by the Python behavioral model; they are not FPGA timing or silicon measurements.", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 12))

        cards = tk.Frame(outer, bg=BG)
        cards.pack(fill="x", pady=(0, 12))
        self.report_card_labels = {}
        for key, title in [
            ("cycles", "SIMULATED CYCLES"), ("occupancy", "AVERAGE OCCUPANCY"),
            ("throughput", "COMBINED OPS / CYCLE"), ("latency", "AVERAGE READ LATENCY"),
            ("suite", "SUITES PASSED"),
        ]:
            self.report_card_labels[key] = self._signal_card(cards, title, "—", CYAN)

        actions = tk.Frame(outer, bg=PANEL, highlightbackground="#263B50", highlightthickness=1)
        actions.pack(fill="x", pady=(0, 12))
        self._button(actions, "OPEN REPORTS FOLDER", self._open_reports, "#245B83", TEXT).pack(side="left", padx=8, pady=9)
        self._button(actions, "OPEN POWER BI EXPORTS", self._open_exports, PURPLE, "#0B1020").pack(side="left", padx=8, pady=9)
        self._button(actions, "EXPORT MANUAL SIMULATION TRACE", self._export_manual_trace, GREEN).pack(side="left", padx=8, pady=9)

        report_section = self._section(outer, "Generated Datasets", "CSV files are created after a complete verification campaign.")
        report_section.pack(fill="both", expand=True)
        self.report_tree = ttk.Treeview(report_section, columns=("purpose", "location"), show="tree headings", height=12)
        self.report_tree.heading("#0", text="DATASET")
        self.report_tree.heading("purpose", text="PURPOSE")
        self.report_tree.heading("location", text="LOCATION")
        self.report_tree.column("#0", width=265)
        self.report_tree.column("purpose", width=510)
        self.report_tree.column("location", width=260)
        self.report_tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._refresh_reports()

    def _refresh_reports(self) -> None:
        if not hasattr(self, "report_card_labels"):
            return
        perf = next((r for r in self.latest_results if r.name == "FIFO Performance Analysis"), None)
        suites_passed = sum(r.status == "PASS" for r in self.latest_results)
        if perf:
            metrics = perf.metrics
            self.report_card_labels["cycles"].config(text=f"{metrics.get('total_cycles', '—'):,}")
            self.report_card_labels["occupancy"].config(text=str(metrics.get("average_occupancy", "—")))
            self.report_card_labels["throughput"].config(text=str(metrics.get("combined_throughput_per_cycle", "—")))
            self.report_card_labels["latency"].config(text=str(metrics.get("average_read_latency_cycles", "—")))
            self.report_card_labels["suite"].config(text=f"{suites_passed}/{len(self.latest_results)}" if self.latest_results else "—")
        else:
            for label in self.report_card_labels.values():
                label.config(text="—")

        if hasattr(self, "report_tree"):
            for item in self.report_tree.get_children():
                self.report_tree.delete(item)
            datasets = [
                ("dashboard_kpis.csv", "Long-form KPI values for dashboard cards", "power_bi_exports"),
                ("suite_summary.csv", "PASS/FAIL, check counts and suite runtime", "power_bi_exports"),
                ("all_cycle_trace.csv", "Combined cycle-level FIFO signals", "power_bi_exports"),
                ("randomized_cycle_data.csv", "Randomized clock-by-clock behavior", "power_bi_exports"),
                ("functional_coverage.csv", "Selected functional scenarios exercised", "power_bi_exports"),
                ("parameter_results.csv", "Width/depth configuration comparison", "power_bi_exports"),
                ("stress_results.csv", "Per-seed stress-test results", "power_bi_exports"),
                ("performance_summary.csv", "Throughput, occupancy and latency", "power_bi_exports"),
                ("performance_trace.csv", "Cycle-level performance workload", "power_bi_exports"),
                ("corner_case_results.csv", "Corner-case and reset-priority tests", "power_bi_exports"),
            ]
            for filename, purpose, location in datasets:
                status = "READY" if (EXPORT_DIR / filename).exists() else "NOT GENERATED"
                self.report_tree.insert("", "end", text=f"{filename}  [{status}]", values=(purpose, location))

    def _open_reports(self) -> None:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        self._open_path(REPORT_DIR)

    def _open_exports(self) -> None:
        if not EXPORT_DIR.exists() or not any(EXPORT_DIR.glob("*.csv")):
            messagebox.showinfo("Exports Not Generated", "Run all seven verification suites first.")
            return
        self._open_path(EXPORT_DIR)

    def _export_manual_trace(self) -> None:
        if not self.manual_trace:
            messagebox.showinfo("No Manual Trace", "Apply at least one clock edge in the FIFO Simulator tab first.")
            return
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        path = REPORT_DIR / "manual_simulation_trace.csv"
        with path.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(self.manual_trace[0].keys()))
            writer.writeheader()
            writer.writerows(self.manual_trace)
        EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        export_path = EXPORT_DIR / "manual_simulation_trace.csv"
        with export_path.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(self.manual_trace[0].keys()))
            writer.writeheader()
            writer.writerows(self.manual_trace)
        messagebox.showinfo("Trace Exported", f"Manual simulation trace saved to:\n{path}")
        self._refresh_reports()

    @staticmethod
    def _open_path(path: Path) -> None:
        try:
            if os.name == "nt":
                os.startfile(str(path))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except Exception as exc:
            messagebox.showerror("Open Folder Error", str(exc))


if __name__ == "__main__":
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    app = FIFODigitalDesignLab(root)
    root.mainloop()
