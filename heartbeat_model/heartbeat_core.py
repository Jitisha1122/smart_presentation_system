"""
heartbeat_core.py
=================
Core heartbeat model class. Wraps the ML pipeline from the provided
heartbeat codebase (LinearRegression, DecisionTree, RandomForest,
LogisticRegression, KNN classifiers) and exposes a clean interface
for real-time stress detection.
"""

import os
import logging
import threading
import numpy as np
import pandas as pd
import warnings
warnings.filterwarnings("ignore")

from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.tree import DecisionTreeRegressor, DecisionTreeClassifier
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn import metrics

from .risk_indices import (
    cholesterol_risk, blood_pressure_index, heart_rate_index,
    diabetes_index, family_history_index, smoking_index, bmi_obesity_index,
    alcohol_consumption_index, exercise_hours_index, diet_index,
    previous_heart_problem_index, medication_use_index, stress_level_index,
    sedentary_hours_index, bmi_index, triglycerides_index,
    physical_activity_days_index, sleep_hours_index,
    heart_attack_risk_index, HeartAttackRisk_Range,
)

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# FEATURE COLUMNS — exactly as defined in the provided heartbeat model
# ─────────────────────────────────────────────────────────────────────────────
FEATURE_COLUMNS = [
    'Cholesterol', 'Heart Rate', 'Diabetes', 'Family History',
    'Smoking', 'Obesity', 'Alcohol Consumption', 'Exercise Hours Per Week',
    'Previous Heart Problems', 'Medication Use', 'Stress Level',
    'Sedentary Hours Per Day', 'BMI', 'Triglycerides',
    'Physical Activity Days Per Week', 'Sleep Hours Per Day',
]

# Stress detection thresholds from the model
# "High Stress (Increased Risk)" corresponds to stress_level > 7 
HIGH_STRESS_THRESHOLD = 7.0
RISK_RANGE_TRIGGER = {"Poor", "Unhealthy", "Very unhealthy", "Hazardous"}


class HeartbeatModel:
    """
    Wraps the full ML pipeline from the provided heartbeat/heart-attack
    prediction codebase. Trains regression and classification models,
    and exposes predict() for real-time physiological inputs.
    """

    def __init__(self, dataset_path: str = None):
        self.dataset_path = dataset_path
        self.is_trained = False
        self.df = None

        # Regressors (from provided model)
        self.linear_regressor = LinearRegression()
        self.dt_regressor = DecisionTreeRegressor()
        self.rf_regressor = RandomForestRegressor(n_estimators=50, random_state=42)

        # Classifiers (from provided model)
        self.logistic_clf = LogisticRegression(max_iter=500)
        self.dt_classifier = DecisionTreeClassifier()
        self.rf_classifier = RandomForestClassifier(n_estimators=50, random_state=42)
        self.knn_classifier = KNeighborsClassifier()

        # Training data splits (stored for reference)
        self.X_train = self.X_test = self.Y_train = self.Y_test = None
        self.X_train2 = self.X_test2 = self.Y_train2 = self.Y_test2 = None

    def load_and_prepare_data(self) -> pd.DataFrame:
        """
        Loads dataset and applies all risk index functions from the
        provided heartbeat model. Returns the enriched DataFrame.
        """
        if self.dataset_path and os.path.exists(self.dataset_path):
            df = pd.read_csv(self.dataset_path, encoding='unicode_escape')
        else:
            logger.warning("Dataset not found — using synthetic data for demo.")
            df = self._generate_synthetic_dataset(500)

        # Drop columns as in the original model
        cols_to_drop = ['Income', 'Country', 'Continent', 'Hemisphere']
        cols_exist = [c for c in cols_to_drop if c in df.columns]
        df.drop(cols_exist, axis=1, inplace=True)

        # Coerce numerics
        numeric_cols = [
            'Cholesterol', 'Blood Pressure', 'Heart Rate', 'Diabetes',
            'Family History', 'Smoking', 'Obesity', 'Alcohol Consumption',
            'Exercise Hours Per Week', 'Previous Heart Problems', 'Medication Use',
            'Stress Level', 'Sedentary Hours Per Day', 'BMI', 'Triglycerides',
            'Physical Activity Days Per Week', 'Sleep Hours Per Day',
        ]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        # Apply all risk index functions (from provided model)
        df['CholesterolRisk'] = df['Cholesterol'].apply(cholesterol_risk)
        df['BloodPressureIndex'] = df['Blood Pressure'].apply(blood_pressure_index)
        df['HeartRateIndex'] = df['Heart Rate'].apply(heart_rate_index)
        df['DiabetesIndex'] = df['Diabetes'].apply(diabetes_index)
        df['FamilyHistoryIndex'] = df['Family History'].apply(family_history_index)
        df['SmokingIndex'] = df['Smoking'].apply(smoking_index)
        df['BMIObesityIndex'] = df['BMI'].apply(bmi_obesity_index)
        df['AlcoholConsumptionIndex'] = df['Alcohol Consumption'].apply(alcohol_consumption_index)
        df['ExerciseHoursIndex'] = df['Exercise Hours Per Week'].apply(exercise_hours_index)
        if 'Diet' in df.columns:
            df['DietIndex'] = df['Diet'].apply(diet_index)
        df['PreviousHeartProblemIndex'] = df['Previous Heart Problems'].apply(previous_heart_problem_index)
        df['MedicationUseIndex'] = df['Medication Use'].apply(medication_use_index)
        df['StressLevelIndex'] = df['Stress Level'].apply(stress_level_index)
        df['SedentaryHoursIndex'] = df['Sedentary Hours Per Day'].apply(sedentary_hours_index)
        df['BMIIndex'] = df['BMI'].apply(bmi_index)
        df['TriglyceridesIndex'] = df['Triglycerides'].apply(triglycerides_index)
        df['PhysicalActivityDaysIndex'] = df['Physical Activity Days Per Week'].apply(physical_activity_days_index)
        df['SleepHoursIndex'] = df['Sleep Hours Per Day'].apply(sleep_hours_index)

        # Composite risk index (from provided model)
        df['HeartAttackRiskIndex'] = df.apply(
            lambda x: heart_attack_risk_index(
                x['Cholesterol'], x['Blood Pressure'], x['Heart Rate'],
                x['Diabetes'], x['Family History'], x['Smoking'],
                x['Obesity'], x['Alcohol Consumption'],
                x['Exercise Hours Per Week'], x['Previous Heart Problems'],
                x['Medication Use'], x['Stress Level'],
                x['Sedentary Hours Per Day'], x['BMI'], x['Triglycerides'],
                x['Physical Activity Days Per Week'], x['Sleep Hours Per Day']
            ), axis=1
        )
        df['HeartAttackRiskRange'] = df['HeartAttackRiskIndex'].apply(HeartAttackRisk_Range)
        self.df = df
        return df

    def train(self):
        """
        Trains all 7 models exactly as in the provided heartbeat codebase:
        3 regressors on HeartAttackRiskIndex
        4 classifiers on HeartAttackRiskRange
        """
        if self.df is None:
            self.load_and_prepare_data()

        df = self.df.dropna(subset=FEATURE_COLUMNS)

        X = df[FEATURE_COLUMNS]
        Y = df['HeartAttackRiskIndex']

        self.X_train, self.X_test, self.Y_train, self.Y_test = train_test_split(
            X, Y, test_size=0.2, random_state=70
        )

        # Train regressors
        self.linear_regressor.fit(self.X_train, self.Y_train)
        self.dt_regressor.fit(self.X_train, self.Y_train)
        self.rf_regressor.fit(self.X_train, self.Y_train)

        X2 = df[FEATURE_COLUMNS]
        Y2 = df['HeartAttackRiskRange']
        self.X_train2, self.X_test2, self.Y_train2, self.Y_test2 = train_test_split(
            X2, Y2, test_size=0.33, random_state=70
        )

        # Train classifiers
        self.logistic_clf.fit(self.X_train2, self.Y_train2)
        self.dt_classifier.fit(self.X_train2, self.Y_train2)
        self.rf_classifier.fit(self.X_train2, self.Y_train2)
        self.knn_classifier.fit(self.X_train2, self.Y_train2)

        self.is_trained = True
        logger.info("HeartbeatModel: All 7 models trained successfully.")

    def predict_risk_index(self, features: dict) -> float:
        """
        Predict numeric HeartAttackRiskIndex using RandomForestRegressor
        (best performer from the provided model benchmark).
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained. Call train() first.")
        row = self._features_to_array(features)
        return float(self.rf_regressor.predict(row)[0])

    def predict_risk_range(self, features: dict) -> str:
        """
        Predict risk category using RandomForestClassifier
        (best classifier from the provided model benchmark).
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained. Call train() first.")
        row = self._features_to_array(features)
        return str(self.rf_classifier.predict(row)[0])

    def _features_to_array(self, features: dict) -> np.ndarray:
        """Convert feature dict to model input array in correct column order."""
        row = [features.get(col, 0.0) for col in FEATURE_COLUMNS]
        return np.array(row).reshape(1, -1)

    def _generate_synthetic_dataset(self, n: int = 500) -> pd.DataFrame:
        """Generate synthetic dataset matching the expected schema for demo/testing."""
        rng = np.random.default_rng(42)
        data = {
            'Age': rng.integers(30, 80, n),
            'Cholesterol': rng.integers(150, 350, n),
            'Blood Pressure': rng.integers(90, 190, n).astype(float),
            'Heart Rate': rng.integers(50, 130, n),
            'Diabetes': rng.integers(0, 2, n),
            'Family History': rng.integers(0, 2, n),
            'Smoking': rng.integers(0, 2, n),
            'Obesity': rng.integers(0, 2, n),
            'Alcohol Consumption': rng.integers(0, 120, n).astype(float),
            'Exercise Hours Per Week': rng.uniform(0, 10, n),
            'Diet': rng.choice(['Healthy', 'Unhealthy'], n),
            'Previous Heart Problems': rng.integers(0, 2, n),
            'Medication Use': rng.integers(0, 2, n),
            'Stress Level': rng.integers(1, 11, n).astype(float),
            'Sedentary Hours Per Day': rng.uniform(1, 16, n),
            'BMI': rng.uniform(16, 45, n),
            'Triglycerides': rng.integers(80, 600, n).astype(float),
            'Physical Activity Days Per Week': rng.integers(0, 8, n).astype(float),
            'Sleep Hours Per Day': rng.uniform(4, 10, n),
        }
        return pd.DataFrame(data)


# ─────────────────────────────────────────────────────────────────────────────
# STRESS DETECTOR — uses thresholds from the provided model
# ─────────────────────────────────────────────────────────────────────────────

class StressDetector:
    """
    Real-time stress detection engine.
    Uses the heartbeat model's stress_level_index() thresholds directly.
    Triggers when: Stress Level > 7 (High Stress) OR Risk Range in danger set.
    """

    def __init__(self, heartbeat_model: HeartbeatModel):
        self.model = heartbeat_model
        self._lock = threading.Lock()
        self.current_reading = {}
        self.current_risk_index = 0.0
        self.current_risk_range = "Good"
        self.current_stress_label = "Unknown"
        self.stress_detected = False
        self._callbacks = []  # list of callables triggered on stress

    def register_stress_callback(self, fn):
        """Register a function to call when stress is detected."""
        self._callbacks.append(fn)

    def process_reading(self, reading: dict) -> dict:
        """
        Main entry point. Accepts a dict of physiological readings,
        runs them through the integrated heartbeat model, and returns
        a structured result including stress detection verdict.

        reading keys (matching heartbeat model features):
            Cholesterol, Heart Rate, Diabetes, Family History, Smoking,
            Obesity, Alcohol Consumption, Exercise Hours Per Week,
            Previous Heart Problems, Medication Use, Stress Level,
            Sedentary Hours Per Day, BMI, Triglycerides,
            Physical Activity Days Per Week, Sleep Hours Per Day
        """
        with self._lock:
            self.current_reading = reading.copy()

            # Apply individual risk classifiers (from the provided model)
            hr_label = heart_rate_index(reading.get('Heart Rate', 70))
            bp_label = blood_pressure_index(reading.get('Blood Pressure', 120))
            stress_val = reading.get('Stress Level', 0)
            stress_label = stress_level_index(stress_val)

            # Predict composite risk using ML model
            if self.model.is_trained:
                risk_index = self.model.predict_risk_index(reading)
                risk_range = self.model.predict_risk_range(reading)
            else:
                # Fallback: compute directly using the original function
                risk_index = heart_attack_risk_index(
                    reading.get('Cholesterol', 200),
                    reading.get('Blood Pressure', 120),
                    reading.get('Heart Rate', 70),
                    reading.get('Diabetes', 0),
                    reading.get('Family History', 0),
                    reading.get('Smoking', 0),
                    reading.get('Obesity', 0),
                    reading.get('Alcohol Consumption', 0),
                    reading.get('Exercise Hours Per Week', 3),
                    reading.get('Previous Heart Problems', 0),
                    reading.get('Medication Use', 0),
                    stress_val,
                    reading.get('Sedentary Hours Per Day', 6),
                    reading.get('BMI', 22),
                    reading.get('Triglycerides', 150),
                    reading.get('Physical Activity Days Per Week', 3),
                    reading.get('Sleep Hours Per Day', 7),
                )
                risk_range = HeartAttackRisk_Range(risk_index)

            self.current_risk_index = risk_index
            self.current_risk_range = risk_range
            self.current_stress_label = stress_label

            # ── STRESS DETECTION LOGIC (from provided model thresholds) ──
            # Condition 1: stress_level_index() returns "High Stress"  (PRIMARY)
            high_stress_by_label = stress_label == "High Stress (Increased Risk)"
            # Condition 2: Raw stress value exceeds the model's threshold (> 7)
            high_stress_by_value = float(stress_val) > HIGH_STRESS_THRESHOLD
            # Condition 3: HeartAttackRisk_Range() falls in danger categories
            # (only used as secondary signal — requires both risk_range AND elevated stress)
            high_risk_by_range = (
                risk_range in RISK_RANGE_TRIGGER and float(stress_val) > 5.0
            )

            was_stressed = self.stress_detected
            self.stress_detected = (
                high_stress_by_label or high_stress_by_value or high_risk_by_range
            )

            result = {
                "stress_detected": self.stress_detected,
                "stress_label": stress_label,
                "heart_rate_label": hr_label,
                "blood_pressure_label": bp_label,
                "risk_index": risk_index,
                "risk_range": risk_range,
                "stress_value": stress_val,
                "high_stress_by_label": high_stress_by_label,
                "high_risk_by_range": high_risk_by_range,
            }

            # Fire callbacks if stress newly detected
            if self.stress_detected and not was_stressed:
                for cb in self._callbacks:
                    try:
                        cb(result)
                    except Exception as e:
                        logger.error(f"Stress callback error: {e}")

            return result

    def get_current_status(self) -> dict:
        """Return the latest status snapshot."""
        with self._lock:
            return {
                "stress_detected": self.stress_detected,
                "stress_label": self.current_stress_label,
                "risk_index": self.current_risk_index,
                "risk_range": self.current_risk_range,
                "reading": self.current_reading.copy(),
            }
