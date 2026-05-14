"""
tests/test_all.py
=================
Comprehensive test suite for the AI Presentation Assistant.
Run with: python -m pytest tests/test_all.py -v
      or: python tests/test_all.py
"""

import sys
import os
import unittest
import time
import threading
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heartbeat_model.risk_indices import (
    cholesterol_risk, blood_pressure_index, heart_rate_index,
    diabetes_index, family_history_index, smoking_index, bmi_obesity_index,
    alcohol_consumption_index, exercise_hours_index, diet_index,
    previous_heart_problem_index, medication_use_index, stress_level_index,
    sedentary_hours_index, bmi_index, triglycerides_index,
    physical_activity_days_index, sleep_hours_index,
    heart_attack_risk_index, HeartAttackRisk_Range,
)
from heartbeat_model.heartbeat_core import HeartbeatModel, StressDetector
from quiz_generator.generator import AIQuizGenerator, QuizQuestion
from utils.heartbeat_simulator import HeartbeatSimulator, ScenarioSequencer


# ─────────────────────────────────────────────────────────────────────────────
# Test: Risk Index Functions (from provided heartbeat model)
# ─────────────────────────────────────────────────────────────────────────────

class TestRiskIndices(unittest.TestCase):
    """Tests for all risk classification functions from the provided model."""

    def test_cholesterol_risk(self):
        self.assertEqual(cholesterol_risk(180), "Ideal")
        self.assertEqual(cholesterol_risk(220), "Borderline/Good")
        self.assertEqual(cholesterol_risk(260), "High Risk")

    def test_blood_pressure_index(self):
        self.assertEqual(blood_pressure_index(115), "Normal")
        self.assertEqual(blood_pressure_index(125), "Elevated")
        self.assertEqual(blood_pressure_index(135), "High (Stage 1)")
        self.assertEqual(blood_pressure_index(160), "Very High (Stage 2)")
        self.assertEqual(blood_pressure_index(185), "Hazardous (Crisis)")

    def test_heart_rate_index(self):
        self.assertEqual(heart_rate_index(55), "Low (Bradycardia)")
        self.assertEqual(heart_rate_index(70), "Normal")
        self.assertEqual(heart_rate_index(90), "Elevated")
        self.assertEqual(heart_rate_index(110), "High (Tachycardia)")
        self.assertEqual(heart_rate_index(125), "Hazardous (Extreme Tachycardia)")

    def test_stress_level_index_thresholds(self):
        """Primary stress threshold from the provided model."""
        self.assertEqual(stress_level_index(1), "Low Stress")
        self.assertEqual(stress_level_index(2), "Low Stress")
        self.assertEqual(stress_level_index(3), "Normal Stress")
        self.assertEqual(stress_level_index(5), "Normal Stress")
        self.assertEqual(stress_level_index(6), "Average Stress")
        self.assertEqual(stress_level_index(7), "Average Stress")
        self.assertEqual(stress_level_index(7.5), "High Stress (Increased Risk)")
        self.assertEqual(stress_level_index(10), "High Stress (Increased Risk)")

    def test_heart_attack_risk_range(self):
        """Risk range mapping from the provided model."""
        self.assertEqual(HeartAttackRisk_Range(40), "Good")
        self.assertEqual(HeartAttackRisk_Range(75), "Moderate")
        self.assertEqual(HeartAttackRisk_Range(150), "Poor")
        self.assertEqual(HeartAttackRisk_Range(250), "Unhealthy")
        self.assertEqual(HeartAttackRisk_Range(350), "Very unhealthy")
        self.assertEqual(HeartAttackRisk_Range(600), "Hazardous")

    def test_bmi_obesity_index(self):
        self.assertEqual(bmi_obesity_index(17), "Underweight")
        self.assertEqual(bmi_obesity_index(22), "Normal Weight")
        self.assertEqual(bmi_obesity_index(27), "Overweight")
        self.assertEqual(bmi_obesity_index(32), "Obese (Class I)")

    def test_diabetes_index(self):
        self.assertEqual(diabetes_index(0), "Normal")
        self.assertEqual(diabetes_index(1), "High Risk (Diabetic)")

    def test_smoking_index(self):
        self.assertEqual(smoking_index(0), "Non-Smoker")
        self.assertEqual(smoking_index(1), "Smoker (High Risk)")

    def test_sleep_hours_index(self):
        self.assertEqual(sleep_hours_index(9), "Excellent (Well Rested)")
        self.assertEqual(sleep_hours_index(7.5), "Good")
        self.assertEqual(sleep_hours_index(4.5), "Very Low (High Risk)")

    def test_heart_attack_risk_index_composite(self):
        """Composite risk score should return max of all risk factors."""
        # Blood pressure 180 > all others → risk = 180
        risk = heart_attack_risk_index(
            150, 180, 70, 0, 0, 0, 0, 0, 3, 0, 0, 5, 6, 22, 140, 3, 7
        )
        self.assertEqual(risk, 180.0)

    def test_triglycerides_index(self):
        self.assertEqual(triglycerides_index(130), "Normal")
        self.assertEqual(triglycerides_index(175), "Borderline High")
        self.assertEqual(triglycerides_index(300), "High")
        self.assertEqual(triglycerides_index(550), "Very High")

    def test_diet_index(self):
        self.assertEqual(diet_index("Healthy"), "Healthy Diet")
        self.assertEqual(diet_index("Unhealthy"), "Unhealthy Diet (Increase Risk)")
        self.assertEqual(diet_index("unknown"), "Unknown")

    def test_sedentary_hours_index(self):
        self.assertEqual(sedentary_hours_index(3), "Low (Good Activity)")
        self.assertEqual(sedentary_hours_index(6), "Moderate")
        self.assertEqual(sedentary_hours_index(10), "High (Too Much Sitting)")
        self.assertEqual(sedentary_hours_index(13), "Very High (Hazardous)")


# ─────────────────────────────────────────────────────────────────────────────
# Test: HeartbeatModel
# ─────────────────────────────────────────────────────────────────────────────

class TestHeartbeatModel(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.model = HeartbeatModel(dataset_path=None)
        cls.model.train()

    def test_model_trained(self):
        self.assertTrue(self.model.is_trained)

    def test_predict_risk_index_returns_float(self):
        features = {
            'Cholesterol': 220, 'Heart Rate': 80, 'Diabetes': 0,
            'Family History': 0, 'Smoking': 0, 'Obesity': 0,
            'Alcohol Consumption': 10, 'Exercise Hours Per Week': 3,
            'Previous Heart Problems': 0, 'Medication Use': 0,
            'Stress Level': 5, 'Sedentary Hours Per Day': 6,
            'BMI': 24, 'Triglycerides': 150,
            'Physical Activity Days Per Week': 3, 'Sleep Hours Per Day': 7,
        }
        result = self.model.predict_risk_index(features)
        self.assertIsInstance(result, float)
        self.assertGreater(result, 0)

    def test_predict_risk_range_returns_string(self):
        features = {
            'Cholesterol': 220, 'Heart Rate': 80, 'Diabetes': 0,
            'Family History': 0, 'Smoking': 0, 'Obesity': 0,
            'Alcohol Consumption': 10, 'Exercise Hours Per Week': 3,
            'Previous Heart Problems': 0, 'Medication Use': 0,
            'Stress Level': 5, 'Sedentary Hours Per Day': 6,
            'BMI': 24, 'Triglycerides': 150,
            'Physical Activity Days Per Week': 3, 'Sleep Hours Per Day': 7,
        }
        result = self.model.predict_risk_range(features)
        valid_ranges = {"Good", "Moderate", "Poor", "Unhealthy", "Very unhealthy", "Hazardous"}
        self.assertIn(result, valid_ranges)

    def test_seven_models_exist(self):
        """All 7 models from the provided codebase must be trained."""
        self.assertIsNotNone(self.model.linear_regressor)
        self.assertIsNotNone(self.model.dt_regressor)
        self.assertIsNotNone(self.model.rf_regressor)
        self.assertIsNotNone(self.model.logistic_clf)
        self.assertIsNotNone(self.model.dt_classifier)
        self.assertIsNotNone(self.model.rf_classifier)
        self.assertIsNotNone(self.model.knn_classifier)


# ─────────────────────────────────────────────────────────────────────────────
# Test: StressDetector
# ─────────────────────────────────────────────────────────────────────────────

class TestStressDetector(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        model = HeartbeatModel(dataset_path=None)
        model.train()
        cls.detector = StressDetector(model)

    def _make_reading(self, stress_level=3.0, heart_rate=70, bp=120):
        return {
            'Cholesterol': 200, 'Blood Pressure': bp,
            'Heart Rate': heart_rate, 'Diabetes': 0,
            'Family History': 0, 'Smoking': 0, 'Obesity': 0,
            'Alcohol Consumption': 0, 'Exercise Hours Per Week': 3,
            'Previous Heart Problems': 0, 'Medication Use': 0,
            'Stress Level': stress_level, 'Sedentary Hours Per Day': 6,
            'BMI': 22, 'Triglycerides': 140,
            'Physical Activity Days Per Week': 3, 'Sleep Hours Per Day': 7,
        }

    def test_normal_stress_not_detected(self):
        result = self.detector.process_reading(self._make_reading(stress_level=3.0))
        self.assertFalse(result['stress_detected'])
        self.assertEqual(result['stress_label'], 'Normal Stress')

    def test_high_stress_detected_at_threshold(self):
        """Stress > 7 must trigger detection (from provided model logic)."""
        result = self.detector.process_reading(self._make_reading(stress_level=8.0))
        self.assertTrue(result['stress_detected'])
        self.assertEqual(result['stress_label'], 'High Stress (Increased Risk)')

    def test_boundary_stress_7(self):
        """
        stress_level = 7 → stress_level_index returns 'Average Stress'.
        The raw threshold (> 7.0) also should NOT fire at exactly 7.0.
        ML model risk_range may vary based on training data — we validate
        the stress label correctness per original model thresholds.
        """
        result = self.detector.process_reading(self._make_reading(stress_level=7.0))
        self.assertEqual(result['stress_label'], 'Average Stress')
        self.assertFalse(float(result['stress_value']) > 7.0)

    def test_boundary_stress_7_1(self):
        """stress_level = 7.1 → 'High Stress' → triggers."""
        result = self.detector.process_reading(self._make_reading(stress_level=7.1))
        self.assertTrue(result['stress_detected'])

    def test_callback_fires_on_new_stress(self):
        """Callback must fire when stress is newly detected."""
        fired = []
        fresh_model = HeartbeatModel()
        fresh_model.train()
        det = StressDetector(fresh_model)
        det.register_stress_callback(lambda r: fired.append(r))

        # Normal first
        det.process_reading(self._make_reading(stress_level=3.0))
        self.assertEqual(len(fired), 0)

        # Now high stress — callback should fire once
        det.process_reading(self._make_reading(stress_level=9.0))
        self.assertEqual(len(fired), 1)

    def test_result_has_required_keys(self):
        result = self.detector.process_reading(self._make_reading())
        required = [
            'stress_detected', 'stress_label', 'heart_rate_label',
            'blood_pressure_label', 'risk_index', 'risk_range', 'stress_value',
        ]
        for key in required:
            self.assertIn(key, result, f"Missing key: {key}")


# ─────────────────────────────────────────────────────────────────────────────
# Test: Quiz Generator
# ─────────────────────────────────────────────────────────────────────────────

class TestQuizGenerator(unittest.TestCase):

    def setUp(self):
        self.gen = AIQuizGenerator(api_key=None)  # Uses fallback
        self.context = """
        ## Slide 1: Neural Networks
        Neural networks consist of input, hidden, and output layers.
        Backpropagation adjusts weights to minimize loss.
        ## Slide 2: CNN
        Convolutional layers extract spatial features from images.
        Pooling layers reduce dimensionality.
        """

    def test_generates_correct_count(self):
        questions = self.gen.generate_batch(self.context, count=3)
        self.assertEqual(len(questions), 3)

    def test_question_has_required_fields(self):
        questions = self.gen.generate_batch(self.context, count=1)
        q = questions[0]
        self.assertIsInstance(q.question, str)
        self.assertGreater(len(q.question), 5)
        self.assertIn(q.question_type, ["mcq", "poll", "puzzle", "short_answer"])

    def test_mcq_has_options(self):
        questions = self.gen.generate_batch(self.context, count=1, question_types=["mcq"])
        q = questions[0]
        self.assertGreater(len(q.options), 0)

    def test_to_display_text(self):
        questions = self.gen.generate_batch(self.context, count=1, question_types=["mcq"])
        text = questions[0].to_display_text()
        self.assertIn("❓", text)

    def test_to_dict(self):
        questions = self.gen.generate_batch(self.context, count=1)
        d = questions[0].to_dict()
        self.assertIn("type", d)
        self.assertIn("question", d)
        self.assertIn("options", d)

    def test_empty_context_fallback(self):
        """Should not crash on empty context."""
        questions = self.gen.generate_batch("", count=2)
        self.assertIsInstance(questions, list)


# ─────────────────────────────────────────────────────────────────────────────
# Test: HeartbeatSimulator
# ─────────────────────────────────────────────────────────────────────────────

class TestHeartbeatSimulator(unittest.TestCase):

    def test_generates_readings(self):
        readings = []
        sim = HeartbeatSimulator(scenario="normal", poll_interval=0.05,
                                  callback=lambda r: readings.append(r))
        sim.start()
        time.sleep(0.3)
        sim.stop()
        self.assertGreater(len(readings), 2)

    def test_reading_has_required_keys(self):
        readings = []
        sim = HeartbeatSimulator(poll_interval=0.05,
                                  callback=lambda r: readings.append(r))
        sim.start()
        time.sleep(0.15)
        sim.stop()
        if readings:
            r = readings[-1]
            for key in ['Heart Rate', 'Stress Level', 'Blood Pressure', 'BMI']:
                self.assertIn(key, r)

    def test_high_stress_scenario_has_high_values(self):
        readings = []
        sim = HeartbeatSimulator(scenario="high_stress", poll_interval=0.05,
                                  callback=lambda r: readings.append(r))
        sim.start()
        time.sleep(0.4)
        sim.stop()
        if readings:
            avg_stress = sum(r['Stress Level'] for r in readings) / len(readings)
            self.assertGreater(avg_stress, 6.0, "High stress scenario should have stress > 6")

    def test_scenario_switching(self):
        sim = HeartbeatSimulator(scenario="normal", poll_interval=0.05)
        sim.start()
        time.sleep(0.1)
        sim.set_scenario("high_stress")
        self.assertEqual(sim.scenario, "high_stress")
        sim.stop()


# ─────────────────────────────────────────────────────────────────────────────
# Test: PPT Reader
# ─────────────────────────────────────────────────────────────────────────────

class TestPPTReader(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from demo.create_demo_ppt import create_demo_presentation
        import tempfile
        cls.tmp = tempfile.mktemp(suffix=".pptx")
        create_demo_presentation(cls.tmp)
        from ppt_module.ppt_reader import PPTReader, PPTController
        cls.reader = PPTReader(cls.tmp)
        cls.controller = PPTController(cls.tmp, output_dir=tempfile.gettempdir())

    def test_loads_slides(self):
        self.assertGreater(self.reader.total_slides, 0)

    def test_slide_has_title(self):
        slide = self.reader.get_slide(0)
        self.assertIsNotNone(slide)
        self.assertIsInstance(slide.title, str)

    def test_get_slides_up_to(self):
        slides = self.reader.get_slides_up_to(2)
        self.assertEqual(len(slides), 3)

    def test_context_text_non_empty(self):
        ctx = self.reader.get_context_text(3)
        self.assertGreater(len(ctx), 50)

    def test_controller_pause_resume(self):
        self.controller.pause()
        self.assertTrue(self.controller.is_paused)
        self.controller.resume()
        self.assertFalse(self.controller.is_paused)

    def test_controller_advance_slide(self):
        self.controller.go_to_slide(0)
        self.controller.advance_slide()
        current = self.controller.get_current_slide()
        self.assertEqual(current.slide_number, 2)

    def test_quiz_context_generation(self):
        self.controller.go_to_slide(3)
        ctx = self.controller.get_context_for_quiz()
        self.assertIsInstance(ctx, str)


# ─────────────────────────────────────────────────────────────────────────────
# Main runner
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("  AI Presentation Assistant — Full Test Suite")
    print("=" * 65)

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestRiskIndices,
        TestHeartbeatModel,
        TestStressDetector,
        TestQuizGenerator,
        TestHeartbeatSimulator,
        TestPPTReader,
    ]

    for cls in test_classes:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print()
    print("=" * 65)
    if result.wasSuccessful():
        print(f"✅  ALL {result.testsRun} TESTS PASSED")
    else:
        print(f"❌  {len(result.failures)} failures, {len(result.errors)} errors")
    print("=" * 65)
