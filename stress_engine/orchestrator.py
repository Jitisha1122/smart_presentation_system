"""
stress_engine/orchestrator.py
==============================
Central orchestration engine.

Key behaviours fixed in this version:
  1. CONTINUOUS stress monitoring — re-evaluates every 2 s
  2. AUTO-EXIT engagement when stress drops back to normal
  3. Timed answer reveal — sends "reveal_answer" event after reveal_delay seconds
  4. Smooth real-time state transitions: PRESENTING ↔ ENGAGEMENT_MODE
"""

import logging
import threading
import queue
import time
from enum import Enum, auto
from typing import Optional, Callable, Dict, Any, List
from dataclasses import dataclass, field

from heartbeat_model import HeartbeatModel, StressDetector
from ppt_module import PPTController
from quiz_generator import AIQuizGenerator, QuizQuestion

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# States & Events
# ─────────────────────────────────────────────────────────────────────────────

class SystemState(Enum):
    IDLE             = auto()
    PRESENTING       = auto()   # PPT running, silent monitoring
    STRESS_DETECTED  = auto()   # transitioning into engagement
    ENGAGEMENT_MODE  = auto()   # quizzes active
    RESUMING         = auto()   # transitioning back to PPT


@dataclass
class SystemEvent:
    event_type: str
    payload:    Dict[str, Any] = field(default_factory=dict)
    timestamp:  float          = field(default_factory=time.time)


# ─────────────────────────────────────────────────────────────────────────────
# Orchestrator
# ─────────────────────────────────────────────────────────────────────────────

class PresentationOrchestrator:
    """
    Ties together heartbeat model, PPT controller, and quiz generator.

    Stress monitoring loop runs every 2 seconds:
      - stress HIGH  → enter / stay in ENGAGEMENT_MODE
      - stress NORMAL→ exit ENGAGEMENT_MODE, resume PPT automatically
    """

    def __init__(
        self,
        pptx_path:      str,
        dataset_path:   str  = None,
        api_key:        str  = None,
        output_dir:     str  = "/tmp/presentation_assistant",
        poll_interval:  float = 2.0,    # seconds between stress re-checks
    ):
        self._stop_event        = threading.Event()
        self._engagement_stop   = threading.Event()  # manual stop by user
        self._state_lock        = threading.Lock()
        self._event_queue: queue.Queue[SystemEvent] = queue.Queue()

        self.state              = SystemState.IDLE
        self._poll_interval     = poll_interval
        self._slide_advance_sec = 10.0

        # ── Heartbeat model (from provided codebase) ──
        logger.info("Training integrated HeartbeatModel …")
        self.heartbeat_model = HeartbeatModel(dataset_path=dataset_path)
        self.heartbeat_model.train()

        self.stress_detector = StressDetector(self.heartbeat_model)
        self.stress_detector.register_stress_callback(self._on_stress_callback)

        # ── PPT controller ──
        self.ppt_controller = PPTController(pptx_path, output_dir=output_dir)

        # ── Quiz generator ──
        self.quiz_generator = AIQuizGenerator(api_key=api_key)

        # ── Internal tracking ──
        self._current_stress_detected = False   # live flag, updated every poll
        self._engagement_session      = 0
        self._current_quizzes: List[QuizQuestion] = []

        # Manual-stop cooldown: when user presses Stop button,
        # block re-entry into engagement for this many seconds
        # even if stress remains high.
        self._manual_stop_active      = False
        self._manual_stop_until       = 0.0    # epoch time
        self._manual_stop_duration    = 30.0   # seconds of cooldown

        # ── UI callbacks ──
        self._callbacks: Dict[str, List[Callable]] = {
            "heartbeat_update":  [],
            "stress_update":     [],   # stress just went HIGH
            "stress_cleared":    [],   # stress just went NORMAL
            "slide_change":      [],
            "quiz_ready":        [],   # new question to display
            "reveal_answer":     [],   # time to show the answer
            "state_change":      [],
        }

        logger.info(
            f"Orchestrator ready — {self.ppt_controller.total_slides} slides"
        )

    # ─────────────────────────────────────────────────────────────────────────
    # Public API
    # ─────────────────────────────────────────────────────────────────────────

    def start(self, initial_slide: int = 0):
        self.ppt_controller.go_to_slide(initial_slide)
        self._set_state(SystemState.PRESENTING)
        self._stop_event.clear()

        # Three background threads
        threading.Thread(
            target=self._event_loop, daemon=True, name="EventLoop"
        ).start()
        threading.Thread(
            target=self._presentation_loop, daemon=True, name="PresentLoop"
        ).start()
        threading.Thread(
            target=self._stress_monitor_loop, daemon=True, name="StressMonitor"
        ).start()

        logger.info("Orchestrator started.")

    def stop(self):
        self._stop_event.set()
        self._engagement_stop.set()
        self.ppt_controller.cleanup_engagement_slides()
        logger.info("Orchestrator stopped.")

    def feed_heartbeat(self, reading: dict):
        """
        Main entry point for physiological data.
        Called every ~1.5 s by the simulation / real sensor.
        """
        result = self.stress_detector.process_reading(reading)
        self._current_stress_detected = result["stress_detected"]

        self._fire("heartbeat_update", {
            "reading":        reading,
            "stress_detected": result["stress_detected"],
            "stress_label":   result["stress_label"],
            "risk_index":     result["risk_index"],
            "risk_range":     result["risk_range"],
        })

    def stop_engagement(self):
        """
        User manually pressed Stop.
        1. Immediately exits engagement mode.
        2. Sets a cooldown that blocks re-entry for 30 s even if stress stays high.
           This prevents the loop where quizzes restart because slider is still at 9.
        """
        logger.info("Manual stop_engagement called — setting 30s cooldown.")
        self._manual_stop_active = True
        self._manual_stop_until  = time.time() + self._manual_stop_duration
        self._engagement_stop.set()
        # Also push stress-cleared signal immediately so UI resets
        self._fire("stress_cleared", {"reason": "manual_stop"})

    def register_ui_callback(self, event_type: str, fn: Callable):
        if event_type in self._callbacks:
            self._callbacks[event_type].append(fn)

    def set_slide_advance_interval(self, seconds: float):
        self._slide_advance_sec = max(1.0, seconds)

    def get_status(self) -> dict:
        slide = self.ppt_controller.get_current_slide()
        ss    = self.stress_detector.get_current_status()
        return {
            "state":            self.state.name,
            "slide_number":     slide.slide_number if slide else 0,
            "slide_title":      slide.title        if slide else "",
            "total_slides":     self.ppt_controller.total_slides,
            "stress_detected":  ss["stress_detected"],
            "stress_label":     ss["stress_label"],
            "risk_index":       ss["risk_index"],
            "risk_range":       ss["risk_range"],
            "engagement_session": self._engagement_session,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # State machine
    # ─────────────────────────────────────────────────────────────────────────

    def _set_state(self, new: SystemState):
        with self._state_lock:
            old = self.state
            self.state = new
        if old != new:
            logger.info(f"State: {old.name} → {new.name}")
            self._fire("state_change", {"old": old.name, "new": new.name})

    # ─────────────────────────────────────────────────────────────────────────
    # Stress monitor loop  ← KEY FIX: continuous re-evaluation
    # ─────────────────────────────────────────────────────────────────────────

    def _stress_monitor_loop(self):
        """
        Runs every poll_interval seconds.
        Decides whether to enter or EXIT engagement mode
        based on the CURRENT live stress value.
        """
        while not self._stop_event.is_set():
            time.sleep(self._poll_interval)

            if self._stop_event.is_set():
                break

            stressed = self._current_stress_detected

            # ── Check if manual-stop cooldown has expired ──────────────────
            if self._manual_stop_active:
                if time.time() >= self._manual_stop_until:
                    self._manual_stop_active = False
                    logger.info("Manual-stop cooldown expired — monitoring resumes")
                else:
                    remaining = int(self._manual_stop_until - time.time())
                    logger.debug(f"Manual-stop cooldown active ({remaining}s left)")
                    continue   # skip stress checks during cooldown

            # ── Stress just became HIGH → enter engagement ──────────────────
            if stressed and self.state == SystemState.PRESENTING:
                logger.info("Stress HIGH — entering engagement mode")
                self._engagement_stop.clear()
                self._fire("stress_update", self.stress_detector.get_current_status())
                threading.Thread(
                    target=self._engagement_loop,
                    daemon=True,
                    name="EngagementLoop"
                ).start()

            # ── Stress returned to NORMAL while in engagement → auto-exit ──
            elif not stressed and self.state == SystemState.ENGAGEMENT_MODE:
                logger.info("Stress NORMAL — auto-exiting engagement mode")
                self._engagement_stop.set()   # signal the engagement loop to stop

    # ─────────────────────────────────────────────────────────────────────────
    # Engagement loop
    # ─────────────────────────────────────────────────────────────────────────

    def _engagement_loop(self):
        """
        Generates questions continuously while stress is HIGH.
        Exits automatically when:
          a) stress drops back to normal  (_engagement_stop set by monitor)
          b) user clicks Stop             (_engagement_stop set by stop_engagement)
        """
        self._set_state(SystemState.ENGAGEMENT_MODE)
        self.ppt_controller.pause()
        self._engagement_session += 1
        session = self._engagement_session

        logger.info(f"Engagement session #{session} started")

        # Collect slide context at the moment of pause
        with self.ppt_controller._lock:
            ctx_idx      = max(0, self.ppt_controller.current_slide_index - 1)
            slides_so_far = self.ppt_controller.reader.get_slides_up_to(ctx_idx)

        context      = self.ppt_controller.reader.get_context_text(ctx_idx)
        slide_titles = [s.title for s in slides_so_far if s.title]

        logger.info(
            f"Quiz context: {len(slides_so_far)} slides, "
            f"{len(context)} chars, titles={slide_titles}"
        )

        while not self._engagement_stop.is_set():
            # Generate a batch of 3 questions
            try:
                questions = self.quiz_generator.generate_batch(
                    slide_context=context,
                    slide_titles=slide_titles,
                    count=8,   # 8 questions per batch for richer engagement
                )
            except Exception as e:
                logger.error(f"Quiz generation error: {e}")
                self._engagement_stop.wait(timeout=3.0)
                continue

            if not questions:
                self._engagement_stop.wait(timeout=4.0)
                continue

            for q in questions:
                if self._engagement_stop.is_set():
                    break

                # ── Show question ──────────────────────────────────────────
                self._fire("quiz_ready", {
                    "question":     q.to_dict(),
                    "display_text": q.to_display_text(),
                    "session":      session,
                })

                reveal_delay = max(0, q.reveal_delay)

                if reveal_delay > 0 and q.correct_answer:
                    # ── Countdown then reveal ──────────────────────────────
                    for remaining in range(reveal_delay, 0, -1):
                        if self._engagement_stop.is_set():
                            break
                        self._fire("reveal_answer", {
                            "phase":           "countdown",
                            "seconds_left":    remaining,
                            "correct_answer":  q.correct_answer,
                            "explanation":     q.explanation or "",
                            "question_type":   q.question_type,
                        })
                        time.sleep(1.0)

                    if not self._engagement_stop.is_set():
                        # ── Reveal answer ──────────────────────────────────
                        self._fire("reveal_answer", {
                            "phase":          "reveal",
                            "seconds_left":   0,
                            "correct_answer": q.correct_answer,
                            "explanation":    q.explanation or "",
                            "question_type":  q.question_type,
                        })

                    # Show answer for 8 seconds before next question
                    self._engagement_stop.wait(timeout=10.0)

                else:
                    # Poll — no answer to reveal, just wait
                    self._engagement_stop.wait(timeout=12.0)

            # Brief pause between batches
            if not self._engagement_stop.is_set():
                self._engagement_stop.wait(timeout=2.0)

        # ── Exit engagement ────────────────────────────────────────────────
        self._resume_presentation()

    # ─────────────────────────────────────────────────────────────────────────
    # Resume
    # ─────────────────────────────────────────────────────────────────────────

    def _resume_presentation(self):
        self._set_state(SystemState.RESUMING)
        self.ppt_controller.cleanup_engagement_slides()
        self.ppt_controller.resume()
        self._current_quizzes.clear()

        paused_slide = self.ppt_controller.get_current_slide()
        logger.info(
            f"PPT resumed at slide "
            f"{paused_slide.slide_number if paused_slide else '?'}"
        )

        self._fire("stress_cleared", {})
        self._set_state(SystemState.PRESENTING)

        if paused_slide:
            self._fire("slide_change", {
                "slide_number": paused_slide.slide_number,
                "title":        paused_slide.title,
                "body":         paused_slide.body[:300],
            })

    # ─────────────────────────────────────────────────────────────────────────
    # Stress callback (from StressDetector — fires on NEW stress detection)
    # ─────────────────────────────────────────────────────────────────────────

    def _on_stress_callback(self, result: dict):
        # The monitor loop handles the actual state transition;
        # this callback just logs for traceability.
        logger.warning(
            f"StressDetector callback: {result['stress_label']} "
            f"| risk={result['risk_range']}"
        )

    # ─────────────────────────────────────────────────────────────────────────
    # Event loop
    # ─────────────────────────────────────────────────────────────────────────

    def _event_loop(self):
        while not self._stop_event.is_set():
            try:
                event = self._event_queue.get(timeout=0.5)
                self._dispatch(event)
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Event loop error: {e}")

    def _dispatch(self, event: SystemEvent):
        for cb in self._callbacks.get(event.event_type, []):
            try:
                cb(event.payload)
            except Exception as e:
                logger.warning(f"Callback error ({event.event_type}): {e}")

    def _fire(self, event_type: str, payload: dict):
        self._event_queue.put(SystemEvent(event_type, payload))

    # ─────────────────────────────────────────────────────────────────────────
    # Presentation auto-advance loop
    # ─────────────────────────────────────────────────────────────────────────

    def _presentation_loop(self):
        while not self._stop_event.is_set():
            if (self.state == SystemState.PRESENTING
                    and not self.ppt_controller.is_paused):

                current = self.ppt_controller.get_current_slide()
                if current:
                    self._fire("slide_change", {
                        "slide_number": current.slide_number,
                        "title":        current.title,
                        "body":         current.body[:300],
                    })

                # Wait for slide duration (interruptible)
                for _ in range(int(self._slide_advance_sec * 10)):
                    if (self._stop_event.is_set()
                            or self.ppt_controller.is_paused
                            or self.state != SystemState.PRESENTING):
                        break
                    time.sleep(0.1)

                if (self.state == SystemState.PRESENTING
                        and not self.ppt_controller.is_paused):
                    next_slide = self.ppt_controller.advance_slide()
                    if next_slide is None:
                        logger.info("Presentation complete.")
                        self._set_state(SystemState.IDLE)
                        break
            else:
                time.sleep(0.3)
