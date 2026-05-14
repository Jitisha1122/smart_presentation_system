"""
utils/heartbeat_simulator.py
============================
Simulates real-time physiological input streams for demo and testing.
Provides realistic BPM, stress, and other readings that match
the heartbeat model's expected input schema.
"""

import time
import math
import random
import threading
import logging
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class HeartbeatSimulator:
    """
    Generates a realistic stream of physiological readings.
    Simulates normal, elevated, and high-stress states over time.
    Used for demo when no real sensor is connected.

    The reading dict keys match the heartbeat model's feature columns:
      - Heart Rate, Stress Level, Blood Pressure, BMI, Cholesterol, etc.
    """

    SCENARIOS = {
        "normal": {
            "Stress Level": (2.0, 4.0),
            "Heart Rate": (65, 80),
            "Blood Pressure": (110, 130),
        },
        "elevated": {
            "Stress Level": (5.0, 7.0),
            "Heart Rate": (80, 100),
            "Blood Pressure": (130, 150),
        },
        "high_stress": {
            "Stress Level": (7.5, 10.0),
            "Heart Rate": (100, 120),
            "Blood Pressure": (145, 175),
        },
    }

    def __init__(
        self,
        scenario: str = "normal",
        poll_interval: float = 1.5,
        callback: Optional[Callable] = None,
    ):
        """
        Args:
            scenario: "normal", "elevated", or "high_stress"
            poll_interval: Seconds between readings
            callback: Function to call with each reading dict
        """
        self.scenario = scenario
        self.poll_interval = poll_interval
        self.callback = callback
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._t = 0  # Time counter for waveform simulation

        # Static patient profile (randomized once)
        self._profile = {
            "Cholesterol": random.randint(180, 250),
            "Diabetes": random.choice([0, 0, 0, 1]),
            "Family History": random.choice([0, 1]),
            "Smoking": 0,
            "Obesity": 0,
            "Alcohol Consumption": random.randint(0, 30),
            "Exercise Hours Per Week": round(random.uniform(1, 6), 1),
            "Previous Heart Problems": 0,
            "Medication Use": 0,
            "Sedentary Hours Per Day": round(random.uniform(4, 10), 1),
            "BMI": round(random.uniform(20, 30), 1),
            "Triglycerides": random.randint(100, 250),
            "Physical Activity Days Per Week": random.randint(2, 5),
            "Sleep Hours Per Day": round(random.uniform(5.5, 8.5), 1),
        }

    def start(self):
        """Start the simulation loop in a background thread."""
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True, name="HBSimulator")
        self._thread.start()
        logger.info(f"HeartbeatSimulator started. Scenario: {self.scenario}")

    def stop(self):
        """Stop the simulation loop."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)
        logger.info("HeartbeatSimulator stopped.")

    def set_scenario(self, scenario: str):
        """Switch to a different stress scenario mid-run."""
        if scenario in self.SCENARIOS:
            self.scenario = scenario
            logger.info(f"Scenario changed to: {scenario}")

    def generate_reading(self) -> dict:
        """Generate a single physiological reading."""
        self._t += self.poll_interval
        ranges = self.SCENARIOS.get(self.scenario, self.SCENARIOS["normal"])

        # Add natural oscillation to simulate real HRV
        wave = math.sin(self._t * 0.2) * 2

        stress_min, stress_max = ranges["Stress Level"]
        hr_min, hr_max = ranges["Heart Rate"]
        bp_min, bp_max = ranges["Blood Pressure"]

        stress = round(
            random.uniform(stress_min, stress_max) + wave * 0.3, 1
        )
        stress = max(1.0, min(10.0, stress))

        heart_rate = int(random.uniform(hr_min, hr_max) + wave)
        blood_pressure = round(random.uniform(bp_min, bp_max) + wave, 1)

        reading = {
            **self._profile,
            "Heart Rate": heart_rate,
            "Stress Level": stress,
            "Blood Pressure": blood_pressure,
        }
        return reading

    def _loop(self):
        """Background simulation loop."""
        while self._running:
            reading = self.generate_reading()
            if self.callback:
                try:
                    self.callback(reading)
                except Exception as e:
                    logger.error(f"Simulator callback error: {e}")
            time.sleep(self.poll_interval)


class ScenarioSequencer:
    """
    Sequences through scenarios automatically for demo purposes.
    Starts normal, escalates to high stress, then returns to normal.
    """

    def __init__(self, simulator: HeartbeatSimulator):
        self.simulator = simulator
        self._sequence = [
            ("normal", 20),       # Normal for 20s
            ("elevated", 15),     # Elevated for 15s
            ("high_stress", 30),  # High stress for 30s (triggers engagement)
            ("normal", 25),       # Returns to normal
        ]

    def run_demo_sequence(self):
        """Run the full demo scenario sequence in a background thread."""
        def _run():
            for scenario, duration in self._sequence:
                logger.info(f"[Demo] Scenario: {scenario} ({duration}s)")
                self.simulator.set_scenario(scenario)
                time.sleep(duration)
            logger.info("[Demo] Sequence complete.")

        threading.Thread(target=_run, daemon=True, name="ScenarioSequencer").start()
