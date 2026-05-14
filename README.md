# 🧠 AI Presentation Assistant — Stress-Adaptive System

A real-time adaptive AI presentation assistant that integrates a **heartbeat/stress detection model** to automatically pause presentations, generate context-aware quizzes and interactive engagement content when physiological stress is detected, and seamlessly resume afterward.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    AI Presentation Assistant                     │
│                                                                  │
│  ┌──────────────┐    ┌──────────────────────────────────────┐   │
│  │  PPT Input   │    │   Integrated Heartbeat Model         │   │
│  │  Module      │    │   (from provided codebase)           │   │
│  │              │    │                                      │   │
│  │ • Read PPTX  │    │ • risk_indices.py — ALL original     │   │
│  │ • Track slide│    │   functions preserved exactly        │   │
│  │ • Extract    │    │ • heartbeat_core.py — ML pipeline    │   │
│  │   slide text │    │   (7 models: LR, DT, RF regressors  │   │
│  │ • Build quiz │    │    + Logistic, DT, RF, KNN classif.) │   │
│  │   context    │    │ • stress_level_index() thresholds    │   │
│  └──────┬───────┘    │ • HeartAttackRisk_Range() labels     │   │
│         │            └──────────────┬───────────────────────┘   │
│         │                           │                            │
│         │            ┌──────────────▼───────────────────────┐   │
│         │            │   Stress Detection Engine            │   │
│         │            │   Triggers when:                     │   │
│         │            │   • Stress Level > 7 (model logic)   │   │
│         │            │   • Risk Range = Poor/Unhealthy/etc  │   │
│         │            └──────────────┬───────────────────────┘   │
│         │                           │ stress_detected            │
│         ▼                           ▼                            │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │             Orchestration Engine                         │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────────────┐ │   │
│  │  │ PPT        │  │ Engagement │  │  Quiz Generator    │ │   │
│  │  │ Controller │  │ Mode       │  │  (Claude API)      │ │   │
│  │  │ • Pause    │  │ • Loop     │  │  • MCQs, Polls     │ │   │
│  │  │ • Resume   │  │ • Generate │  │  • Puzzles         │ │   │
│  │  │ • Inject   │  │ • Until    │  │  • Based on slides │ │   │
│  │  │   slides   │  │   stopped  │  │                    │ │   │
│  │  └────────────┘  └────────────┘  └────────────────────┘ │   │
│  └──────────────────────────────────────────────────────────┘   │
│                           │                                      │
│  ┌────────────────────────▼─────────────────────────────────┐   │
│  │                   Tkinter Dashboard                       │   │
│  │  Live vitals • Stress meter • Slide info • Quiz panel    │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
presentation_assistant/
├── main.py                          # Entry point
├── requirements.txt
├── README.md
│
├── heartbeat_model/                 # ← Integrated from provided codebase
│   ├── __init__.py
│   ├── risk_indices.py              # ALL original risk functions (unchanged)
│   └── heartbeat_core.py           # ML pipeline (7 models) + StressDetector
│
├── ppt_module/                      # PowerPoint handling
│   ├── __init__.py
│   └── ppt_reader.py               # PPTReader, PPTController, SlideContent
│
├── stress_engine/                   # Main orchestration
│   ├── __init__.py
│   └── orchestrator.py             # PresentationOrchestrator (central hub)
│
├── quiz_generator/                  # AI quiz generation
│   ├── __init__.py
│   └── generator.py                # AIQuizGenerator (Claude API + fallback)
│
├── ui/                              # Dashboard
│   ├── __init__.py
│   └── dashboard.py                # DashboardApp (Tkinter)
│
├── utils/                           # Utilities
│   ├── __init__.py
│   └── heartbeat_simulator.py      # HeartbeatSimulator + ScenarioSequencer
│
├── config/                          # Configuration
│   ├── __init__.py
│   └── settings.py                 # AppConfig, thresholds, defaults
│
└── demo/                            # Demo files
    ├── create_demo_ppt.py           # Generates ML demo presentation
    └── demo_presentation.pptx      # Auto-generated (created on first run)
```

---

## Setup Instructions

### 1. Install Dependencies
```bash
cd presentation_assistant
python3 
pip install -r requirements.txt
```

### 2. Set API Key (for AI quiz generation)
```bash
export ANTHROPIC_API_KEY="your-key-here"
```

### 3. Run Demo Mode
```bash
python main.py --demo
```
This will:
- Auto-generate a demo ML presentation (9 slides)
- Start the heartbeat simulator
- Run a scenario sequence: Normal → Elevated → High Stress → Normal
- Open the dashboard

### 4. Run with Your Own PPT
```bash
python main.py --pptx path/to/your_presentation.pptx
```

### 5. Run with Your Dataset
```bash
python main.py --pptx slides.pptx --dataset heart_attack_prediction_dataset.csv
```

---

## Heartbeat Model Integration

The provided heartbeat/heart-attack-prediction model is integrated in:

### `heartbeat_model/risk_indices.py`
Contains **all original risk functions** from the provided codebase, preserved exactly:
- `cholesterol_risk()` — Ideal / Borderline / High Risk
- `blood_pressure_index()` — Normal / Elevated / High Stage 1-2 / Hazardous
- `heart_rate_index()` — Bradycardia / Normal / Elevated / Tachycardia
- `stress_level_index()` — **PRIMARY STRESS THRESHOLD** (> 7 = High Stress)
- `heart_attack_risk_index()` — composite risk score (original bubble-sort logic)
- `HeartAttackRisk_Range()` — **RISK CATEGORY** (Good / Moderate / Poor / Unhealthy...)
- And 12 more risk classification functions

### `heartbeat_model/heartbeat_core.py`
- `HeartbeatModel` — Trains all 7 models from provided codebase:
  - LinearRegression, DecisionTreeRegressor, RandomForestRegressor
  - LogisticRegression, DecisionTreeClassifier, RandomForestClassifier, KNNClassifier
- `StressDetector` — Real-time stress detection using the model's thresholds

### Stress Detection Criteria (from provided model):
```python
stress_detected = (
    stress_level_index(stress) == "High Stress (Increased Risk)"  # stress > 7
    OR HeartAttackRisk_Range(risk_index) in {"Poor", "Unhealthy", "Very unhealthy", "Hazardous"}
    OR stress_value > 7.0
)
```

---

## Physiological Inputs Required

The system accepts these inputs (matching the heartbeat model's feature schema):

| Feature | Description | Example |
|---------|-------------|---------|
| `Heart Rate` | BPM | 75 |
| `Stress Level` | 1–10 scale | 8.5 |
| `Blood Pressure` | mmHg | 140 |
| `Cholesterol` | mg/dL | 220 |
| `BMI` | Body Mass Index | 25.3 |
| `Diabetes` | 0 or 1 | 0 |
| `Family History` | 0 or 1 | 1 |
| `Smoking` | 0 or 1 | 0 |
| `Obesity` | 0 or 1 | 0 |
| `Alcohol Consumption` | g/day | 20 |
| `Exercise Hours Per Week` | hours | 3.5 |
| `Previous Heart Problems` | 0 or 1 | 0 |
| `Medication Use` | 0 or 1 | 0 |
| `Sedentary Hours Per Day` | hours | 7 |
| `Triglycerides` | mg/dL | 180 |
| `Physical Activity Days Per Week` | days | 3 |
| `Sleep Hours Per Day` | hours | 6.5 |

---

## Dashboard Controls

| Button | Action |
|--------|--------|
| ▶ Start | Start presentation + heartbeat simulation |
| ⏸ Stop Quiz | Stop engagement mode, queue resume |
| ↩ Resume PPT | Resume original presentation |
| ⚡ Trigger Stress | Force stress level to 9 for testing |
| Stress Slider | Adjust simulated stress (1–10) |
| ✕ Quit | Exit application |

**Keyboard shortcuts** (in main window):
- `R` → Resume PPT (same as ↩ button)
- `S` → Stop engagement (same as ⏸ button)

---

## Feeding Real Sensor Data

Replace the simulator with real data by calling:
```python
orchestrator.feed_heartbeat({
    "Heart Rate": 105,
    "Stress Level": 8.2,
    "Blood Pressure": 148,
    # ... other features
})
```

Call this from your sensor polling loop at 1–2 second intervals.

---

## Example Generated Quiz Output

```
─────────────────────────────────────────────────
[Session #1]
❓ Which type of ML algorithm is used when training data has labels?

  A) Unsupervised Learning
  B) Supervised Learning
  C) Reinforcement Learning
  D) Semi-supervised Learning

─────────────────────────────────────────────────
❓ How confident are you about the concept of neural networks?

  • Very confident
  • Somewhat confident
  • Unsure
  • Need more review

─────────────────────────────────────────────────
❓ Based on the slides, think of a real-world scenario where you would
   use a Random Forest instead of a single Decision Tree.
  [Think it through!]
```

---

## Configuration

Set via environment variables or edit `config/settings.py`:

| Variable | Default | Description |
|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | None | Claude API key |
| `HEARTBEAT_DATASET_PATH` | None | Path to CSV dataset |
| `SLIDE_INTERVAL_SECONDS` | 10.0 | Seconds per slide |
| `STRESS_THRESHOLD` | 7.0 | Stress detection threshold |

---

## Extending the System

### Add real sensor input:
```python
from stress_engine import PresentationOrchestrator
orch = PresentationOrchestrator("slides.pptx")
orch.start()

# In your sensor loop:
while True:
    reading = your_sensor.read()
    orch.feed_heartbeat(reading)
    time.sleep(1)
```

### Add pywin32 PPT control (Windows):
Replace `PPTController` with `win32com.client.Dispatch("PowerPoint.Application")`
for native Windows presentation control.
