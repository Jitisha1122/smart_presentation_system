"""
ui/dashboard.py
===============
AI Presentation Assistant — v6 Dashboard

Fixes in this version:
  1. Auto-exit engagement when stress drops (monitored continuously)
  2. Countdown timer before answer reveal (3-5 s)
  3. Clear 4-mode indicator row with smooth transitions
  4. Prominent flashing ⏹ Stop button during engagement
  5. Quizzes strictly from PPT slide content
"""

import tkinter as tk
from tkinter import scrolledtext, filedialog, messagebox
import threading
import time
import logging
import math
import random
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
logger = logging.getLogger(__name__)

# ── Palette ──────────────────────────────────────────────────────────────────
BG     = "#0d0d1a"
SURF   = "#1a1a2e"
CARD   = "#16213e"
BORDER = "#1e3a5f"
GREEN  = "#00d084"
BLUE   = "#4fc3f7"
PURPLE = "#c792ea"
ORANGE = "#f5a623"
RED    = "#e94560"
MUTED  = "#556677"
WHITE  = "#e8eaf6"
BLACK  = "#000000"
DARK_RED = "#3a0a14"
DARK_GREEN = "#0a2e1a"


class DashboardApp:

    def __init__(self, root: tk.Tk,
                 api_key=None, dataset_path=None, slide_interval=10.0):
        self.root          = root
        self.api_key       = api_key
        self.dataset_path  = dataset_path
        self.slide_interval = slide_interval

        self.orchestrator  = None
        self._sim_running  = False
        self._sim_stress   = 3.0
        self._mode         = "WAITING"   # WAITING|LOADED|MONITORING|ENGAGEMENT|RESUMING
        self._pptx_path    = None
        self._flash_job    = None

        # Countdown state
        self._countdown_job    = None
        self._countdown_active = False

        self._setup_window()
        self._build_ui()

        for key in ("<s>","<S>","<r>","<R>"):
            self.root.bind(key, lambda e: self._stop_engagement())

    # ─────────────────────────────────────────────────────────────────────────
    # Window
    # ─────────────────────────────────────────────────────────────────────────

    def _setup_window(self):
        self.root.title("AI Presentation Assistant — Stress-Adaptive System")
        self.root.geometry("1280x860")
        self.root.minsize(1050, 700)
        self.root.configure(bg=BG)

    # ─────────────────────────────────────────────────────────────────────────
    # UI construction
    # ─────────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_topbar()
        self._build_banner()
        self._build_body()

    def _build_topbar(self):
        bar = tk.Frame(self.root, bg=SURF, pady=10)
        bar.pack(fill="x")
        tk.Label(bar,
            text="🧠  AI Presentation Assistant  —  Stress-Adaptive System",
            font=("Segoe UI", 14, "bold"), bg=SURF, fg=PURPLE
        ).pack(side="left", padx=18)
        self._badge = tk.Label(bar,
            text="  ●  WAITING FOR PPT  ",
            font=("Segoe UI", 10, "bold"),
            bg=ORANGE, fg=BLACK, padx=10, pady=4
        )
        self._badge.pack(side="right", padx=18)

    def _build_banner(self):
        self._banner = tk.Label(self.root,
            text="👉  STEP 1 — Load your PowerPoint file to begin",
            font=("Segoe UI", 11, "bold"),
            bg=BORDER, fg=WHITE, anchor="w", padx=16, pady=10
        )
        self._banner.pack(fill="x")

    def _build_body(self):
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=12, pady=8)

        self._left = tk.Frame(body, bg=BG, width=400)
        self._left.pack(side="left", fill="y", padx=(0, 10))
        self._left.pack_propagate(False)

        self._right = tk.Frame(body, bg=BG)
        self._right.pack(side="right", fill="both", expand=True)

        self._build_left()
        self._build_right()

    # ──────────────────────────────── LEFT PANEL ─────────────────────────────

    def _build_left(self):

        # ── STEP 1: Load PPT ─────────────────────────────────────────────────
        self._sec("📂  STEP 1 — Load PowerPoint", PURPLE, top=0)

        self._ppt_lbl = tk.Label(self._left,
            text="No file selected",
            font=("Consolas", 8), bg=CARD, fg=MUTED,
            anchor="w", padx=8, pady=5, wraplength=375, justify="left"
        )
        self._ppt_lbl.pack(fill="x", pady=(0, 4))

        tk.Button(self._left,
            text="📂   Browse & Load PPTX File",
            font=("Segoe UI", 11, "bold"),
            bg=PURPLE, fg=BLACK, relief="flat",
            padx=10, pady=9, cursor="hand2",
            command=self._load_ppt,
            activebackground="#9060b8"
        ).pack(fill="x")

        self._ppt_ok = tk.Label(self._left,
            text="", font=("Segoe UI", 9, "bold"), bg=BG, fg=GREEN)
        self._ppt_ok.pack(anchor="w", pady=(3, 0))
        self._div()

        # ── STEP 2: Start Monitoring ──────────────────────────────────────────
        self._sec("▶   STEP 2 — Start Monitoring", GREEN)

        self._start_btn = tk.Button(self._left,
            text="▶   Start Monitoring",
            font=("Segoe UI", 11, "bold"),
            bg=GREEN, fg=BLACK, relief="flat",
            padx=10, pady=9, cursor="hand2",
            command=self._start_monitoring,
            activebackground="#00a860"
        )
        self._start_btn.pack(fill="x")

        self._start_note = tk.Label(self._left,
            text="Load a PPT first (Step 1)",
            font=("Segoe UI", 8), bg=BG, fg=MUTED)
        self._start_note.pack(anchor="w", pady=(2, 0))
        self._div()

        # ── STEP 5/6: Stop Engagement ─────────────────────────────────────────
        self._sec("⏹   STEP 5 / 6 — Stop Quizzes & Resume PPT", RED)

        self._stop_btn = tk.Button(self._left,
            text="⏹   Stop Quizzes  &  Resume PPT",
            font=("Segoe UI", 11, "bold"),
            bg="#252535", fg="#445566", relief="flat",
            padx=10, pady=9, cursor="hand2",
            command=self._stop_engagement,
            activebackground="#c0334e", activeforeground=WHITE
        )
        self._stop_btn.pack(fill="x")

        self._stop_note = tk.Label(self._left,
            text="Active only during engagement mode  |  Keyboard: S or R",
            font=("Segoe UI", 8), bg=BG, fg=MUTED, justify="left")
        self._stop_note.pack(anchor="w", pady=(2, 0))
        self._div()

        # ── Stress slider ─────────────────────────────────────────────────────
        self._sec("🎚   Simulated Stress Level  (1 – 10)", ORANGE)

        self._slider_info = tk.Label(self._left,
            text="Drag above 7 → triggers engagement.\n"
                 "Drag below 7 → auto-exits. Stop button resets to 3.0.",
            font=("Segoe UI", 8), bg=BG, fg=MUTED, justify="left")
        self._slider_info.pack(anchor="w", pady=(0, 3))

        self._slider = tk.Scale(self._left,
            from_=1, to=10, resolution=0.5, orient="horizontal",
            font=("Segoe UI", 9), bg=BG, fg=WHITE,
            troughcolor=SURF, highlightthickness=0,
            command=self._on_slider
        )
        self._slider.set(3)
        self._slider.pack(fill="x")

        self._slider_lbl = tk.Label(self._left,
            text="3.0  →  Normal Stress  ✅",
            font=("Segoe UI", 9, "bold"), bg=BG, fg=GREEN)
        self._slider_lbl.pack(anchor="w")

        tk.Button(self._left,
            text="⚡   Force Stress to 9  (test trigger)",
            font=("Segoe UI", 9, "bold"),
            bg=SURF, fg=ORANGE, relief="flat",
            padx=8, pady=5, cursor="hand2",
            command=self._force_stress,
            activebackground=RED, activeforeground=WHITE
        ).pack(fill="x", pady=(4, 0))
        self._div()

        # ── Live vitals ───────────────────────────────────────────────────────
        self._sec("💓  Live Physiological Data", BLUE)

        self._vitals = {}
        for label, key, unit in [
            ("Heart Rate",    "hr",     "bpm"),
            ("Stress Level",  "stress", "/ 10"),
            ("Blood Pressure","bp",     "mmHg"),
            ("Risk Range",    "range",  ""),
            ("Stress Status", "status", ""),
        ]:
            row = tk.Frame(self._left, bg=BG)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=f"{label}:",
                font=("Segoe UI", 9), bg=BG, fg=MUTED,
                width=16, anchor="w").pack(side="left")
            v = tk.Label(row, text="—",
                font=("Segoe UI", 9, "bold"), bg=BG, fg=WHITE)
            v.pack(side="left")
            if unit:
                tk.Label(row, text=f"  {unit}",
                    font=("Segoe UI", 8), bg=BG, fg=MUTED).pack(side="left")
            self._vitals[key] = v
        self._div()

        # ── Current slide ─────────────────────────────────────────────────────
        self._sec("📑  Current Slide", "#c3e88d")
        self._slide_num = tk.Label(self._left,
            text="—", font=("Segoe UI", 18, "bold"), bg=BG, fg=BLUE)
        self._slide_num.pack(anchor="w")
        self._slide_title_lbl = tk.Label(self._left,
            text="No presentation loaded",
            font=("Segoe UI", 9, "italic"),
            bg=BG, fg=MUTED, wraplength=380, justify="left")
        self._slide_title_lbl.pack(anchor="w")

    # ──────────────────────────────── RIGHT PANEL ────────────────────────────

    def _build_right(self):

        # ── Mode indicator row ────────────────────────────────────────────────
        mbar = tk.Frame(self._right, bg=CARD, pady=8, padx=12)
        mbar.pack(fill="x")
        tk.Label(mbar, text="Current Mode:",
            font=("Segoe UI", 10, "bold"), bg=CARD, fg=MUTED
        ).pack(side="left", padx=(0, 10))

        self._pill_ppt   = self._pill(mbar, "📊 PPT Running")
        self._pill_watch = self._pill(mbar, "👁 Monitoring")
        self._pill_eng   = self._pill(mbar, "🎯 Engagement")
        self._pill_done  = self._pill(mbar, "✅ Resumed")

        # ── Countdown bar ─────────────────────────────────────────────────────
        cbar = tk.Frame(self._right, bg=SURF, pady=6, padx=12)
        cbar.pack(fill="x")

        self._countdown_lbl = tk.Label(cbar,
            text="",
            font=("Segoe UI", 11, "bold"), bg=SURF, fg=ORANGE
        )
        self._countdown_lbl.pack(side="left")

        self._answer_reveal_lbl = tk.Label(cbar,
            text="",
            font=("Segoe UI", 10, "bold"), bg=SURF, fg=GREEN
        )
        self._answer_reveal_lbl.pack(side="left", padx=(20, 0))

        # ── Quiz panel header ─────────────────────────────────────────────────
        qhdr = tk.Frame(self._right, bg=SURF, pady=7, padx=12)
        qhdr.pack(fill="x")
        tk.Label(qhdr, text="🎯  Engagement Panel",
            font=("Segoe UI", 11, "bold"), bg=SURF, fg=PURPLE
        ).pack(side="left")
        self._quiz_status = tk.Label(qhdr,
            text="Inactive — quizzes appear ONLY when stress > 7",
            font=("Segoe UI", 9), bg=SURF, fg=MUTED)
        self._quiz_status.pack(side="right")

        # ── Quiz text area ────────────────────────────────────────────────────
        self._quiz_box = scrolledtext.ScrolledText(self._right,
            wrap=tk.WORD, font=("Consolas", 11),
            bg="#090914", fg=WHITE, insertbackground=WHITE,
            relief="flat", state="disabled", height=22
        )
        self._quiz_box.pack(fill="both", expand=True)

        for tag, fg, fnt in [
            ("banner",  RED,    ("Consolas", 11, "bold")),
            ("header",  ORANGE, ("Consolas", 10, "bold")),
            ("mcq",     BLUE,   ("Consolas", 11)),
            ("poll",    PURPLE, ("Consolas", 11)),
            ("puzzle",  ORANGE, ("Consolas", 11)),
            ("answer",  GREEN,  ("Consolas", 10, "bold")),
            ("sep",     "#1e3a5f", ("Consolas", 9)),
            ("src",     "#334455", ("Consolas", 8)),
            ("timer",   ORANGE, ("Consolas", 10, "bold")),
        ]:
            self._quiz_box.tag_config(tag, foreground=fg, font=fnt)

        # ── Log panel ─────────────────────────────────────────────────────────
        lhdr = tk.Frame(self._right, bg=SURF, pady=4, padx=12)
        lhdr.pack(fill="x")
        tk.Label(lhdr, text="📋  System Log",
            font=("Segoe UI", 9, "bold"), bg=SURF, fg=MUTED).pack(side="left")
        self._log_box = scrolledtext.ScrolledText(self._right,
            wrap=tk.WORD, font=("Consolas", 8),
            bg="#06060e", fg="#445566",
            relief="flat", state="disabled", height=6
        )
        self._log_box.pack(fill="x")

    # ── Helper widgets ────────────────────────────────────────────────────────

    def _sec(self, text, color, top=6):
        tk.Label(self._left, text=text,
            font=("Segoe UI", 10, "bold"),
            bg=BG, fg=color, anchor="w"
        ).pack(fill="x", pady=(top, 2))

    def _div(self):
        tk.Frame(self._left, bg=BORDER, height=1).pack(fill="x", pady=7)

    def _pill(self, parent, text) -> tk.Label:
        lbl = tk.Label(parent, text=text,
            font=("Segoe UI", 9, "bold"),
            bg=SURF, fg=MUTED, padx=8, pady=3)
        lbl.pack(side="left", padx=3)
        return lbl

    # ─────────────────────────────────────────────────────────────────────────
    # Mode transitions — single method updates EVERYTHING at once
    # ─────────────────────────────────────────────────────────────────────────

    def _set_mode(self, mode: str):
        self._mode = mode

        # Reset all pills
        for p in (self._pill_ppt, self._pill_watch,
                  self._pill_eng, self._pill_done):
            p.configure(bg=SURF, fg=MUTED)

        if mode == "WAITING":
            self._badge.configure(
                text="  ●  WAITING FOR PPT  ", bg=ORANGE, fg=BLACK)
            self._banner.configure(
                text="👉  STEP 1 — Load your PowerPoint file to begin",
                bg=BORDER)
            self._set_stop_inactive()

        elif mode == "LOADED":
            self._badge.configure(
                text="  ●  PPT LOADED  ", bg=BLUE, fg=BLACK)
            self._banner.configure(
                text="✅  PPT loaded  |  "
                     "👉  Click  ▶ Start Monitoring  to begin (Step 2)",
                bg="#0d2a40")
            self._set_stop_inactive()

        elif mode == "MONITORING":
            self._badge.configure(
                text="  ●  MONITORING — NORMAL  ", bg=GREEN, fg=BLACK)
            self._banner.configure(
                text="👁  PPT running  |  AI monitoring stress silently  |  "
                     "Quizzes appear ONLY if stress > 7",
                bg=DARK_GREEN)
            self._pill_ppt.configure(bg=GREEN, fg=BLACK)
            self._pill_watch.configure(bg=BLUE, fg=BLACK)
            self._start_btn.configure(
                state="disabled",
                text="✅  Monitoring Active", bg="#1a5c3a")
            self._start_note.configure(
                text="Running — watching stress levels continuously", fg=GREEN)
            self._set_stop_inactive()
            self._clear_countdown()
            self._quiz_status.configure(
                text="Inactive — monitoring for stress", fg=MUTED)

        elif mode == "ENGAGEMENT":
            self._badge.configure(
                text="  ●  ENGAGEMENT MODE  ", bg=RED, fg=WHITE)
            self._banner.configure(
                text="🚨  STRESS DETECTED — PPT paused  |  "
                     "Generating quizzes from your slides  |  "
                     "Drag slider below 7  or  click ⏹ to resume PPT",
                bg=DARK_RED)
            self._pill_eng.configure(bg=RED, fg=WHITE)
            self._set_stop_active()
            self._quiz_status.configure(
                text="ACTIVE — questions from your PPT slides", fg=RED)

        elif mode == "RESUMING":
            self._badge.configure(
                text="  ●  RESUMING PPT…  ", bg=BLUE, fg=BLACK)
            self._banner.configure(
                text="↩  Resuming PowerPoint from paused slide…",
                bg="#0d2a40")
            self._set_stop_inactive()
            self._clear_countdown()

        elif mode == "RESUMED":
            self._badge.configure(
                text="  ●  PPT RESUMED  ", bg=GREEN, fg=BLACK)
            self._banner.configure(
                text="✅  PPT Resumed  |  Stress slider reset to 3.0  |  "
                     "30s cooldown active — quizzes will NOT restart  |  "
                     "Raise slider above 7 after cooldown to trigger again",
                bg=DARK_GREEN)
            self._pill_ppt.configure(bg=GREEN, fg=BLACK)
            self._pill_watch.configure(bg=BLUE, fg=BLACK)
            self._pill_done.configure(bg=GREEN, fg=BLACK)
            self._pill_eng.configure(bg=SURF, fg=MUTED)
            self._set_stop_inactive()
            self._clear_countdown()
            self._quiz_status.configure(
                text="Inactive — monitoring for stress", fg=MUTED)
            # Auto-transition to MONITORING state after 4 s
            self.root.after(4000, lambda: (
                self._pill_done.configure(bg=SURF, fg=MUTED) or None
            ))

    # ── Stop button appearance ────────────────────────────────────────────────

    def _set_stop_active(self):
        self._stop_btn.configure(
            bg=RED, fg=WHITE,
            text="⏹   STOP QUIZZES  &  RESUME PPT",
            activebackground="#c0334e", activeforeground=WHITE)
        self._stop_note.configure(
            text="← Click to stop quizzes and resume PPT  |  Keyboard: S or R",
            fg=RED)
        self._start_flash()

    def _set_stop_inactive(self):
        self._stop_flash_cancel()
        self._stop_btn.configure(
            bg="#252535", fg="#445566",
            text="⏹   Stop Quizzes  &  Resume PPT",
            activebackground="#333344", activeforeground=MUTED)
        self._stop_note.configure(
            text="Active only during engagement mode  |  Keyboard: S or R",
            fg=MUTED)

    def _start_flash(self):
        self._stop_flash_cancel()
        self._flash_on = False

        def flash():
            if self._mode != "ENGAGEMENT":
                return
            self._flash_on = not self._flash_on
            self._stop_btn.configure(
                bg=RED if self._flash_on else "#7a1020")
            self._flash_job = self.root.after(550, flash)

        self._flash_job = self.root.after(550, flash)

    def _stop_flash_cancel(self):
        if self._flash_job:
            self.root.after_cancel(self._flash_job)
            self._flash_job = None

    # ─────────────────────────────────────────────────────────────────────────
    # Countdown timer display
    # ─────────────────────────────────────────────────────────────────────────

    def _show_countdown(self, seconds_left: int, answer: str, q_type: str):
        """Update the countdown bar — called every second from orchestrator."""
        self._countdown_active = True
        bar = "█" * seconds_left + "░" * (5 - min(seconds_left, 5))
        self._countdown_lbl.configure(
            text=f"⏱  Answer in {seconds_left}s  [{bar}]",
            fg=ORANGE if seconds_left > 2 else RED
        )
        self._answer_reveal_lbl.configure(text="")

    def _show_answer(self, answer: str, explanation: str, q_type: str):
        """Reveal the answer — called after countdown completes."""
        self._countdown_active = False
        self._countdown_lbl.configure(text="✅  Time's up!", fg=GREEN)
        self._answer_reveal_lbl.configure(
            text=f"Answer: {answer[:60]}",
            fg=GREEN)

        # Also write into the quiz box
        self._write_quiz(
            f"\n  ✅  ANSWER: {answer}\n",
            "answer")
        if explanation:
            self._write_quiz(
                f"  💡  {explanation[:160]}\n",
                "answer")

    def _clear_countdown(self):
        self._countdown_lbl.configure(text="")
        self._answer_reveal_lbl.configure(text="")

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 1 — Load PPT
    # ─────────────────────────────────────────────────────────────────────────

    def _load_ppt(self):
        path = filedialog.askopenfilename(
            title="Select PowerPoint Presentation",
            filetypes=[("PowerPoint files", "*.pptx *.ppt"),
                       ("All files", "*.*")]
        )
        if not path:
            return

        self._pptx_path = path
        name = Path(path).name
        self._ppt_lbl.configure(text=f"Loading: {name}…", fg=ORANGE)
        self.root.update()

        try:
            from ppt_module.ppt_reader import PPTReader
            reader = PPTReader(path)
            count  = reader.total_slides

            self._ppt_lbl.configure(text=f"✅  {name}", fg=GREEN)
            self._ppt_ok.configure(
                text=f"✅  {count} slides loaded — content ready for quiz generation")

            self._log(f"PPT loaded: {name}  ({count} slides)")
            for i, s in enumerate(reader.slides):
                if s.title:
                    self._log(f"  Slide {i+1}: {s.title[:70]}")

            first = reader.get_slide(0)
            if first:
                self._slide_num.configure(text=f"Slide 1 / {count}")
                self._slide_title_lbl.configure(
                    text=first.title or "(no title)", fg=WHITE)

            self._set_mode("LOADED")

        except Exception as e:
            self._ppt_lbl.configure(text=f"❌  {e}", fg=RED)
            messagebox.showerror("Load Error",
                f"Could not load presentation:\n\n{e}")
            self._log(f"ERROR: {e}")

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 2 — Start Monitoring
    # ─────────────────────────────────────────────────────────────────────────

    def _start_monitoring(self):
        if self._mode == "WAITING":
            messagebox.showwarning("Load PPT First",
                "Please load a PowerPoint file first.\n\n"
                "Click  📂 Browse & Load PPTX File  (Step 1).")
            return
        if self._mode in ("MONITORING", "ENGAGEMENT"):
            return

        self._start_btn.configure(
            state="disabled",
            text="⏳  Initializing…", bg="#1a3a2a")
        self._banner.configure(
            text="⚙️  Training heartbeat model — please wait 5-10 seconds…",
            bg="#1a1a00")
        self.root.update()

        threading.Thread(
            target=self._init_orchestrator, daemon=True).start()

    def _init_orchestrator(self):
        try:
            from stress_engine.orchestrator import PresentationOrchestrator

            self.root.after(0, self._log,
                "Training integrated heartbeat model (7 ML models)…")

            self.orchestrator = PresentationOrchestrator(
                pptx_path    = self._pptx_path,
                dataset_path = self.dataset_path,
                api_key      = self.api_key,
                output_dir   = str(
                    Path(__file__).parent.parent / "_temp"),
                poll_interval = 2.0,
            )
            self.orchestrator.set_slide_advance_interval(self.slide_interval)

            # Register callbacks (all routed to main thread via root.after)
            def on(fn):
                return lambda d: self.root.after(0, fn, d)
            def on0(fn):
                return lambda d: self.root.after(0, fn)

            self.orchestrator.register_ui_callback(
                "heartbeat_update", on(self._on_heartbeat))
            self.orchestrator.register_ui_callback(
                "stress_update",    on(self._on_stress_detected))
            self.orchestrator.register_ui_callback(
                "stress_cleared",   on0(self._on_stress_cleared))
            self.orchestrator.register_ui_callback(
                "slide_change",     on(self._on_slide_change))
            self.orchestrator.register_ui_callback(
                "quiz_ready",       on(self._on_quiz_ready))
            self.orchestrator.register_ui_callback(
                "reveal_answer",    on(self._on_reveal_answer))
            self.orchestrator.register_ui_callback(
                "state_change",     on(self._on_state_change))

            self.orchestrator.start()

            self._sim_running = True
            threading.Thread(
                target=self._sim_loop, daemon=True).start()

            self.root.after(0, self._on_ready)

        except Exception as e:
            self.root.after(0, self._log, f"Init ERROR: {e}")
            self.root.after(0, messagebox.showerror, "Startup Error", str(e))
            self.root.after(0, lambda: self._start_btn.configure(
                state="normal",
                text="▶   Start Monitoring", bg=GREEN))

    def _on_ready(self):
        self._set_mode("MONITORING")
        self._log("Monitoring started — PPT running, AI watching stress silently")
        self._log("Quizzes appear ONLY if stress > 7 — auto-exits when stress drops")

    # ─────────────────────────────────────────────────────────────────────────
    # Heartbeat simulation loop
    # ─────────────────────────────────────────────────────────────────────────

    def _sim_loop(self):
        t = 0
        while self._sim_running:
            t += 1.5
            s = (self._sim_stress
                 + math.sin(t * 0.2) * 0.25
                 + random.uniform(-0.15, 0.15))
            s = max(1.0, min(10.0, s))
            reading = {
                "Cholesterol":                    random.randint(180, 250),
                "Blood Pressure":                 round(110 + s*4 + random.uniform(-4,4), 1),
                "Heart Rate":                     int(60 + s*5 + random.randint(-4,4)),
                "Diabetes":                       0,
                "Family History":                 0,
                "Smoking":                        0,
                "Obesity":                        0,
                "Alcohol Consumption":            0,
                "Exercise Hours Per Week":        3.0,
                "Previous Heart Problems":        0,
                "Medication Use":                 0,
                "Stress Level":                   round(s, 1),
                "Sedentary Hours Per Day":        6.0,
                "BMI":                            round(23 + random.uniform(-1,1), 1),
                "Triglycerides":                  random.randint(120, 200),
                "Physical Activity Days Per Week": 3,
                "Sleep Hours Per Day":            7.0,
            }
            if self.orchestrator:
                self.orchestrator.feed_heartbeat(reading)
            time.sleep(1.5)

    # ─────────────────────────────────────────────────────────────────────────
    # Orchestrator callbacks
    # ─────────────────────────────────────────────────────────────────────────

    def _on_heartbeat(self, data: dict):
        reading  = data.get("reading", {})
        stressed = data.get("stress_detected", False)
        col = RED if stressed else GREEN

        sv = reading.get("Stress Level", self._sim_stress)
        try:
            from heartbeat_model.risk_indices import stress_level_index
            sl = stress_level_index(sv)
        except Exception:
            sl = "—"

        self._vitals["hr"].configure(
            text=f"{reading.get('Heart Rate','—')} bpm", fg=WHITE)
        self._vitals["stress"].configure(text=str(sv), fg=col)
        self._vitals["bp"].configure(
            text=f"{reading.get('Blood Pressure','—')} mmHg", fg=WHITE)
        self._vitals["range"].configure(
            text=data.get("risk_range","—"),
            fg=RED if data.get("risk_range","") in
               ("Poor","Unhealthy","Very unhealthy","Hazardous") else GREEN)
        self._vitals["status"].configure(text=sl, fg=col)

        self._slider_lbl.configure(
            text=f"{sv:.1f}  →  {sl}  {'🚨' if stressed else '✅'}",
            fg=col)

    def _on_stress_detected(self, data: dict):
        if self._mode == "ENGAGEMENT":
            return   # already in engagement
        self._set_mode("ENGAGEMENT")
        self._log(
            f"STRESS DETECTED: {data.get('stress_label')}  |  "
            f"Risk: {data.get('risk_range')}")
        self._log("PPT paused — generating quizzes from slide content")
        self._write_quiz(
            "\n" + "═"*58 + "\n"
            "🚨  STRESS DETECTED — ENGAGEMENT MODE\n"
            "Questions below come from your uploaded PPT slides\n"
            + "═"*58 + "\n",
            "banner")

    def _on_stress_cleared(self):
        self._set_mode("RESUMED")
        self._log("PPT resumed from paused slide")
        self._log("30s cooldown active — quizzes will not restart even if slider stays high")
        # After showing RESUMED for 4s, go back to MONITORING
        self.root.after(4000, lambda: self._set_mode("MONITORING")
                        if self._mode == "RESUMED" else None)

    def _on_slide_change(self, data: dict):
        num   = data.get("slide_number","?")
        total = (self.orchestrator.ppt_controller.total_slides
                 if self.orchestrator else "?")
        self._slide_num.configure(text=f"Slide {num} / {total}")
        self._slide_title_lbl.configure(
            text=data.get("title","") or "(no title)", fg=WHITE)

    def _on_quiz_ready(self, data: dict):
        q       = data.get("question", {})
        session = data.get("session", 1)
        q_type  = q.get("type", "mcq")
        display = data.get("display_text", "")

        icons = {"mcq":"📝 MCQ","poll":"📊 Poll","puzzle":"🧩 Puzzle"}
        icon  = icons.get(q_type, q_type.upper())

        self._write_quiz(f"\n{'─'*58}\n", "sep")
        self._write_quiz(f"[Session #{session}]  {icon}\n", "header")

        if q.get("source_slide"):
            self._write_quiz(
                f"  ↳ From slide: {q['source_slide']}\n", "src")

        self._write_quiz(display + "\n",
            q_type if q_type in ("mcq","poll","puzzle") else "mcq")

        delay = q.get("reveal_delay", 4)
        if q_type != "poll" and q.get("correct_answer") and delay > 0:
            self._write_quiz(
                f"\n  ⏱  Answer reveals in {delay} seconds…\n", "timer")
        elif q_type == "poll":
            self._write_quiz(
                "\n  📊  This is a confidence poll — no single correct answer.\n",
                "src")

        self._log(f"[{q_type.upper()}] {q.get('question','')[:70]}…")

    def _on_reveal_answer(self, data: dict):
        phase       = data.get("phase", "countdown")
        secs_left   = data.get("seconds_left", 0)
        answer      = data.get("correct_answer", "")
        explanation = data.get("explanation", "")
        q_type      = data.get("question_type", "mcq")

        if phase == "countdown":
            self._show_countdown(secs_left, answer, q_type)
        elif phase == "reveal":
            self._show_answer(answer, explanation, q_type)

    def _on_state_change(self, data: dict):
        new = data.get("new","")
        # If orchestrator just resumed presenting after engagement
        if new == "PRESENTING" and self._mode == "ENGAGEMENT":
            self._on_stress_cleared()

    # ─────────────────────────────────────────────────────────────────────────
    # Controls
    # ─────────────────────────────────────────────────────────────────────────

    def _on_slider(self, val):
        self._sim_stress = float(val)

    def _force_stress(self):
        if self._mode in ("WAITING","LOADED"):
            messagebox.showwarning("Not Ready",
                "Load a PPT and click Start Monitoring first.")
            return
        self._slider.set(9.0)
        self._sim_stress = 9.0
        self._log("Stress forced to 9.0 — engagement will trigger shortly")

    def _stop_engagement(self):
        if self.orchestrator:
            # 1. Tell orchestrator to stop (sets 30s cooldown internally)
            self.orchestrator.stop_engagement()

            # 2. Reset the stress slider to 3.0 so the simulation
            #    immediately drops below the trigger threshold.
            #    This ensures the stress monitor sees normal values
            #    during the cooldown period.
            self._sim_stress = 3.0
            self._slider.set(3.0)

            # 3. Update UI
            self._set_mode("RESUMING")
            self._log("Stop pressed — quizzes stopped, stress reset to 3.0")
            self._log("30-second cooldown active — engagement will not restart")
            self._log("Resuming PPT from paused slide…")
        else:
            self._log("Nothing to stop.")

    # ─────────────────────────────────────────────────────────────────────────
    # Output helpers
    # ─────────────────────────────────────────────────────────────────────────

    def _write_quiz(self, text: str, tag: str = "mcq"):
        self._quiz_box.configure(state="normal")
        self._quiz_box.insert(tk.END, text, tag)
        self._quiz_box.see(tk.END)
        self._quiz_box.configure(state="disabled")

    def _log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self._log_box.configure(state="normal")
        self._log_box.insert(tk.END, f"[{ts}]  {msg}\n")
        self._log_box.see(tk.END)
        self._log_box.configure(state="disabled")
