"""
config/settings.py
==================
Centralized configuration for the AI Presentation Assistant.
All thresholds, model settings, and system parameters live here.
"""

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class HeartbeatConfig:
    """Configuration for the integrated heartbeat model."""
    # Path to the heart_attack_prediction_dataset.csv
    # Leave None to use synthetic demo data
    dataset_path: Optional[str] = None

    # Stress detection thresholds (from the provided model's stress_level_index logic)
    stress_high_threshold: float = 7.0          # stress_level > 7 → "High Stress"
    stress_critical_threshold: float = 9.0      # stress_level > 9 → critical alert
    polling_interval_seconds: float = 1.0       # How often to read physiological inputs


@dataclass
class PPTConfig:
    """Configuration for PowerPoint handling."""
    slide_advance_interval_seconds: float = 10.0   # Auto-advance interval
    output_dir: str = "/tmp/presentation_assistant"  # Temp file directory


@dataclass
class QuizConfig:
    """Configuration for quiz generation."""
    anthropic_api_key: Optional[str] = None          # Claude API key
    model: str = "claude-sonnet-4-20250514"          # Claude model to use
    questions_per_batch: int = 3                     # Questions generated per engagement
    question_types: list = field(
        default_factory=lambda: ["mcq", "poll", "puzzle"]
    )
    inter_question_delay_seconds: float = 15.0       # Time between questions
    inter_batch_delay_seconds: float = 5.0           # Time between batches


@dataclass
class AppConfig:
    """Top-level application configuration."""
    heartbeat: HeartbeatConfig = field(default_factory=HeartbeatConfig)
    ppt: PPTConfig = field(default_factory=PPTConfig)
    quiz: QuizConfig = field(default_factory=QuizConfig)
    log_level: str = "INFO"
    dashboard_theme: str = "dark"


def load_config_from_env() -> AppConfig:
    """Load configuration from environment variables."""
    config = AppConfig()
    config.heartbeat.dataset_path = os.environ.get("HEARTBEAT_DATASET_PATH")
    config.quiz.anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY")
    if interval := os.environ.get("SLIDE_INTERVAL_SECONDS"):
        config.ppt.slide_advance_interval_seconds = float(interval)
    if threshold := os.environ.get("STRESS_THRESHOLD"):
        config.heartbeat.stress_high_threshold = float(threshold)
    return config


# Default singleton config
DEFAULT_CONFIG = load_config_from_env()
