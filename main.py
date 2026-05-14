#!/usr/bin/env python3
"""
main.py
=======
Entry point for the AI Presentation Assistant.

WORKFLOW (enforced in order):
  Step 1 — User uploads a PPT/PPTX file
  Step 2 — System loads slides and begins monitoring physiological inputs
  Step 3 — If stress is NORMAL/LOW  PPT continues, AI monitors silently
  Step 4 — If stress DETECTED       PPT pauses, quizzes generated from slides
  Step 5 — Engagement continues until user presses S / Stop button
  Step 6 — PPT resumes from exact slide where it was paused

Usage:
    python main.py
    python main.py --dataset path/to/heart_attack_prediction_dataset.csv
    python main.py --api-key YOUR_ANTHROPIC_KEY
"""

import sys
import os
import argparse
import logging
import tkinter as tk
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import load_config_from_env
from ui.dashboard import DashboardApp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("main")


def parse_args():
    parser = argparse.ArgumentParser(
        description="AI Presentation Assistant — Stress-Adaptive System"
    )
    parser.add_argument(
        "--dataset", type=str, default=None,
        help="Path to heart_attack_prediction_dataset.csv (optional)"
    )
    parser.add_argument(
        "--api-key", type=str, default=None,
        help="Anthropic API key for AI quiz generation"
    )
    parser.add_argument(
        "--slide-interval", type=float, default=10.0,
        help="Seconds per slide during auto-advance (default: 10)"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    config = load_config_from_env()

    api_key = args.api_key or os.environ.get("ANTHROPIC_API_KEY")
    dataset_path = args.dataset or config.heartbeat.dataset_path

    # Dashboard handles PPT selection in Step 1 before anything else starts
    root = tk.Tk()
    app = DashboardApp(
        root=root,
        api_key=api_key,
        dataset_path=dataset_path,
        slide_interval=args.slide_interval,
    )

    logger.info("Launching AI Presentation Assistant...")
    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        if app.orchestrator:
            app.orchestrator.stop()
        logger.info("Application exited.")


if __name__ == "__main__":
    main()
