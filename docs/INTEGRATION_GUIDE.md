# Heartbeat Model Integration Guide

## How the Provided Model is Integrated

The provided heartbeat/heart-attack-prediction codebase is split into
two focused modules within this system:

---

## 1. `heartbeat_model/risk_indices.py` — All Original Functions

Every function from the original notebook is preserved **unchanged**:

| Original Function | Preserved In | Used By |
|---|---|---|
| `cholesterol_risk()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `blood_pressure_index()` | `risk_indices.py` | `StressDetector.process_reading()` |
| `heart_rate_index()` | `risk_indices.py` | `StressDetector.process_reading()` |
| `diabetes_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `family_history_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `smoking_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `bmi_obesity_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `alcohol_consumption_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `exercise_hours_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `diet_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `previous_heart_problem_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `medication_use_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `stress_level_index()` | `risk_indices.py` | **`StressDetector`** — primary trigger |
| `sedentary_hours_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `bmi_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `triglycerides_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `physical_activity_days_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `sleep_hours_index()` | `risk_indices.py` | `HeartbeatModel.load_and_prepare_data()` |
| `heart_attack_risk_index()` | `risk_indices.py` | **`StressDetector`** — fallback compute |
| `HeartAttackRisk_Range()` | `risk_indices.py` | **`StressDetector`** — risk category trigger |

---

## 2. `heartbeat_model/heartbeat_core.py` — ML Pipeline

The ML models from the original codebase are trained inside `HeartbeatModel.train()`:

### Regression Models (on `HeartAttackRiskIndex`):
```python
self.linear_regressor = LinearRegression()          # model = LinearRegression()
self.dt_regressor = DecisionTreeRegressor()         # DT = DecisionTreeRegressor()
self.rf_regressor = RandomForestRegressor()         # RF = RandomForestRegressor()
```

### Classification Models (on `HeartAttackRiskRange`):
```python
self.logistic_clf = LogisticRegression()            # log_reg = LogisticRegression()
self.dt_classifier = DecisionTreeClassifier()       # DT2 = DecisionTreeClassifier()
self.rf_classifier = RandomForestClassifier()       # RF2 = RandomForestClassifier()
self.knn_classifier = KNeighborsClassifier()        # KNN = KNeighborsClassifier()
```

Same train/test split strategy: `test_size=0.2, random_state=70` (regressors)
and `test_size=0.33, random_state=70` (classifiers), matching the original.

---

## 3. Stress Detection Logic

The `StressDetector.process_reading()` method uses these thresholds directly from
the original model:

```python
# From stress_level_index(): stress > 7 → "High Stress (Increased Risk)"
HIGH_STRESS_THRESHOLD = 7.0

# From HeartAttackRisk_Range(): risk categories that trigger engagement
RISK_RANGE_TRIGGER = {"Poor", "Unhealthy", "Very unhealthy", "Hazardous"}

stress_detected = (
    stress_level_index(stress_val) == "High Stress (Increased Risk)"
    OR HeartAttackRisk_Range(risk_index) in RISK_RANGE_TRIGGER
    OR stress_val > 7.0
)
```

---

## 4. Data Flow

```
Real sensor / simulator
        │
        ▼
orchestrator.feed_heartbeat(reading: dict)
        │
        ▼
StressDetector.process_reading(reading)
        │
        ├─→ heart_rate_index(hr)          ← from original model
        ├─→ blood_pressure_index(bp)      ← from original model
        ├─→ stress_level_index(stress)    ← from original model (PRIMARY)
        │
        ├─→ HeartbeatModel.predict_risk_index(reading)    ← RF Regressor
        ├─→ HeartbeatModel.predict_risk_range(reading)    ← RF Classifier
        │
        └─→ HeartAttackRisk_Range(risk_index)  ← from original model
                │
                ▼
        stress_detected = True/False
                │
                ▼  (if True)
        [PAUSE PPT → ENGAGEMENT MODE → GENERATE QUIZZES → WAIT FOR STOP → RESUME]
```

---

## 5. Using Your Dataset

If you have `heart_attack_prediction_dataset.csv`:

```bash
python main.py --pptx slides.pptx --dataset heart_attack_prediction_dataset.csv
```

Or set environment variable:
```bash
export HEARTBEAT_DATASET_PATH=/path/to/heart_attack_prediction_dataset.csv
python main.py --pptx slides.pptx
```

The system will:
1. Load your CSV
2. Apply all risk index functions
3. Compute `HeartAttackRiskIndex` and `HeartAttackRiskRange`
4. Train all 7 models on your real data
5. Use trained models for real-time predictions

Without the CSV, it generates synthetic demo data with the same schema.
