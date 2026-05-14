"""
risk_indices.py
===============
All risk classification functions extracted DIRECTLY from the provided
heartbeat/heart-attack-prediction model. These functions are preserved
exactly as written — thresholds, labels, and logic are untouched.
"""

import pandas as pd
import numpy as np


# ─────────────────────────────────────────────────────────────────────────────
# ORIGINAL FUNCTIONS FROM PROVIDED HEARTBEAT MODEL (no changes)
# ─────────────────────────────────────────────────────────────────────────────

def cholesterol_risk(total_chol):
    """From provided heartbeat model: classify cholesterol risk."""
    if total_chol < 200:
        chol_risk = "Ideal"
    elif total_chol >= 200 and total_chol < 240:
        chol_risk = "Borderline/Good"
    else:
        chol_risk = "High Risk"
    return chol_risk


def blood_pressure_index(bp):
    """From provided heartbeat model: classify blood pressure risk."""
    if bp < 120:
        bp_risk = "Normal"
    elif bp >= 120 and bp < 130:
        bp_risk = "Elevated"
    elif bp >= 130 and bp < 140:
        bp_risk = "High (Stage 1)"
    elif bp >= 140 and bp < 180:
        bp_risk = "Very High (Stage 2)"
    else:
        bp_risk = "Hazardous (Crisis)"
    return bp_risk


def heart_rate_index(hr):
    """From provided heartbeat model: classify heart rate risk."""
    if hr < 60:
        hr_risk = "Low (Bradycardia)"
    elif hr >= 60 and hr < 80:
        hr_risk = "Normal"
    elif hr >= 80 and hr < 100:
        hr_risk = "Elevated"
    elif hr >= 100 and hr < 120:
        hr_risk = "High (Tachycardia)"
    else:
        hr_risk = "Hazardous (Extreme Tachycardia)"
    return hr_risk


def diabetes_index(diabetes):
    """From provided heartbeat model: classify diabetes risk."""
    if diabetes == 0:
        diabetes_risk = "Normal"
    elif diabetes == 1:
        diabetes_risk = "High Risk (Diabetic)"
    else:
        diabetes_risk = "Unknown"
    return diabetes_risk


def family_history_index(famhist):
    """From provided heartbeat model: classify family history risk."""
    if famhist == 0:
        fam_risk = "No Family History"
    elif famhist == 1:
        fam_risk = "Positive Family History (Higher Risk)"
    else:
        fam_risk = "Unknown"
    return fam_risk


def smoking_index(smoking):
    """From provided heartbeat model: classify smoking risk."""
    if smoking == 0:
        smoking_risk = "Non-Smoker"
    elif smoking == 1:
        smoking_risk = "Smoker (High Risk)"
    else:
        smoking_risk = "Unknown"
    return smoking_risk


def bmi_obesity_index(bmi):
    """From provided heartbeat model: classify BMI/obesity risk."""
    if bmi < 18.5:
        obesity_risk = "Underweight"
    elif bmi >= 18.5 and bmi < 25:
        obesity_risk = "Normal Weight"
    elif bmi >= 25 and bmi < 30:
        obesity_risk = "Overweight"
    elif bmi >= 30 and bmi < 35:
        obesity_risk = "Obese (Class I)"
    elif bmi >= 35 and bmi < 40:
        obesity_risk = "Obese (Class II)"
    else:
        obesity_risk = "Obese (Class III - Severe)"
    return obesity_risk


def alcohol_consumption_index(alcohol_g_per_day):
    """From provided heartbeat model: classify alcohol consumption risk."""
    if alcohol_g_per_day == 0:
        alcohol_risk = "Non-Drinker"
    elif 0 < alcohol_g_per_day <= 20:
        alcohol_risk = "Low (May be protective)"
    elif 20 < alcohol_g_per_day <= 60:
        alcohol_risk = "Moderate (Slightly Increased Risk)"
    elif 60 < alcohol_g_per_day <= 100:
        alcohol_risk = "High (Increased Risk)"
    else:
        alcohol_risk = "Very High (Hazardous)"
    return alcohol_risk


def exercise_hours_index(exercise_hours):
    """From provided heartbeat model: classify exercise hours risk."""
    if exercise_hours >= 5:
        exercise_risk = "Very Good"
    elif exercise_hours >= 2.5:
        exercise_risk = "Good"
    elif exercise_hours > 0:
        exercise_risk = "Low (Should Increase)"
    elif exercise_hours == 0:
        exercise_risk = "No Exercise (High Risk)"
    else:
        exercise_risk = "Unknown"
    return exercise_risk


def diet_index(diet):
    """From provided heartbeat model: classify diet risk."""
    if isinstance(diet, str):
        diet_lower = diet.strip().lower()
        if diet_lower == "healthy":
            diet_risk = "Healthy Diet"
        elif diet_lower == "unhealthy":
            diet_risk = "Unhealthy Diet (Increase Risk)"
        else:
            diet_risk = "Unknown"
    else:
        diet_risk = "Unknown"
    return diet_risk


def previous_heart_problem_index(prev_heart_prob):
    """From provided heartbeat model: classify previous heart problem risk."""
    if prev_heart_prob == 0:
        heart_prob_risk = "No Previous Heart Problem"
    elif prev_heart_prob == 1:
        heart_prob_risk = "Previous Heart Problem (Higher Risk)"
    else:
        heart_prob_risk = "Unknown"
    return heart_prob_risk


def medication_use_index(medication):
    """From provided heartbeat model: classify medication use risk."""
    if medication == 0:
        medication_risk = "No Medication Use"
    elif medication == 1:
        medication_risk = "Using Medication"
    else:
        medication_risk = "Unknown"
    return medication_risk


def stress_level_index(stress):
    """
    From provided heartbeat model: classify stress level.
    THIS IS THE PRIMARY STRESS THRESHOLD USED BY THE SYSTEM.
    Returns: stress_risk label string
    """
    if pd.isna(stress):
        stress_risk = "Unknown"
    elif stress <= 2:
        stress_risk = "Low Stress"
    elif stress > 2 and stress <= 5:
        stress_risk = "Normal Stress"
    elif stress > 5 and stress <= 7:
        stress_risk = "Average Stress"
    elif stress > 7 and stress <= 10:
        stress_risk = "High Stress (Increased Risk)"
    else:
        stress_risk = "Invalid"
    return stress_risk


def sedentary_hours_index(hours_per_day):
    """From provided heartbeat model: classify sedentary hours risk."""
    if hours_per_day < 4:
        sedentary_risk = "Low (Good Activity)"
    elif hours_per_day < 8:
        sedentary_risk = "Moderate"
    elif hours_per_day < 12:
        sedentary_risk = "High (Too Much Sitting)"
    else:
        sedentary_risk = "Very High (Hazardous)"
    return sedentary_risk


def bmi_index(bmi):
    """From provided heartbeat model: classify BMI risk."""
    if bmi < 18.5:
        bmi_risk = "Underweight"
    elif bmi >= 18.5 and bmi < 25:
        bmi_risk = "Normal Weight"
    elif bmi >= 25 and bmi < 30:
        bmi_risk = "Overweight"
    elif bmi >= 30 and bmi < 35:
        bmi_risk = "Obese (Class I)"
    elif bmi >= 35 and bmi < 40:
        bmi_risk = "Obese (Class II)"
    elif bmi >= 40:
        bmi_risk = "Obese (Class III - Severe)"
    else:
        bmi_risk = "Unknown"
    return bmi_risk


def triglycerides_index(triglycerides):
    """From provided heartbeat model: classify triglycerides risk."""
    if triglycerides < 150:
        tg_risk = "Normal"
    elif triglycerides >= 150 and triglycerides < 200:
        tg_risk = "Borderline High"
    elif triglycerides >= 200 and triglycerides < 500:
        tg_risk = "High"
    elif triglycerides >= 500:
        tg_risk = "Very High"
    else:
        tg_risk = "Unknown"
    return tg_risk


def physical_activity_days_index(days_per_week):
    """From provided heartbeat model: classify physical activity days risk."""
    if pd.isna(days_per_week):
        activity_risk = "Unknown"
    elif days_per_week == 7:
        activity_risk = "Excellent"
    elif days_per_week >= 5:
        activity_risk = "Very Good"
    elif days_per_week >= 3:
        activity_risk = "Good"
    elif days_per_week >= 1:
        activity_risk = "Low (Should Increase)"
    elif days_per_week == 0:
        activity_risk = "No Activity (High Risk)"
    else:
        activity_risk = "Unknown"
    return activity_risk


def sleep_hours_index(sleep_hours):
    """From provided heartbeat model: classify sleep hours risk."""
    if pd.isna(sleep_hours):
        sleep_risk = "Unknown"
    elif sleep_hours >= 9:
        sleep_risk = "Excellent (Well Rested)"
    elif sleep_hours >= 8:
        sleep_risk = "Very Good"
    elif sleep_hours >= 7:
        sleep_risk = "Good"
    elif sleep_hours >= 6:
        sleep_risk = "Average"
    elif sleep_hours >= 5:
        sleep_risk = "Low (Should Increase)"
    elif sleep_hours >= 4:
        sleep_risk = "Very Low (High Risk)"
    else:
        sleep_risk = "Severely Low (Hazardous)"
    return sleep_risk


def heart_attack_risk_index(
    cholesterol, blood_pressure, heart_rate, diabetes, family_history,
    smoking, obesity, alcohol_consumption, exercise_hours, prev_heart_probs,
    medication_use, stress_level, sedentary_hours, bmi, triglycerides,
    phys_activity_days, sleep_hours
):
    """
    From provided heartbeat model: compute composite heart attack risk index.
    Preserves the original bubble-sort-style max-risk logic exactly.
    """
    risk = cholesterol  # Initial assignment

    if (blood_pressure > risk and blood_pressure > heart_rate and
            blood_pressure > diabetes and blood_pressure > family_history and
            blood_pressure > smoking and blood_pressure > obesity and
            blood_pressure > alcohol_consumption and blood_pressure > exercise_hours and
            blood_pressure > prev_heart_probs and
            blood_pressure > medication_use and blood_pressure > stress_level and
            blood_pressure > sedentary_hours and blood_pressure > bmi and
            blood_pressure > triglycerides and blood_pressure > phys_activity_days and
            blood_pressure > sleep_hours):
        risk = blood_pressure

    if (heart_rate > risk and heart_rate > diabetes and heart_rate > family_history and
            heart_rate > smoking and heart_rate > obesity and heart_rate > alcohol_consumption and
            heart_rate > exercise_hours and heart_rate > prev_heart_probs and
            heart_rate > medication_use and heart_rate > stress_level and heart_rate > sedentary_hours and
            heart_rate > bmi and heart_rate > triglycerides and heart_rate > phys_activity_days and
            heart_rate > sleep_hours):
        risk = heart_rate

    if (diabetes > risk and diabetes > family_history and diabetes > smoking and diabetes > obesity and
            diabetes > alcohol_consumption and diabetes > exercise_hours and
            diabetes > prev_heart_probs and diabetes > medication_use and diabetes > stress_level and
            diabetes > sedentary_hours and diabetes > bmi and diabetes > triglycerides and
            diabetes > phys_activity_days and diabetes > sleep_hours):
        risk = diabetes

    if (family_history > risk and family_history > smoking and family_history > obesity and
            family_history > alcohol_consumption and family_history > exercise_hours and
            family_history > prev_heart_probs and family_history > medication_use and
            family_history > stress_level and family_history > sedentary_hours and
            family_history > bmi and family_history > triglycerides and
            family_history > phys_activity_days and family_history > sleep_hours):
        risk = family_history

    if (smoking > risk and smoking > obesity and smoking > alcohol_consumption and
            smoking > exercise_hours and smoking > prev_heart_probs and
            smoking > medication_use and smoking > stress_level and
            smoking > sedentary_hours and smoking > bmi and smoking > triglycerides and
            smoking > phys_activity_days and smoking > sleep_hours):
        risk = smoking

    if (obesity > risk and obesity > alcohol_consumption and obesity > exercise_hours and
            obesity > prev_heart_probs and obesity > medication_use and obesity > stress_level and
            obesity > sedentary_hours and obesity > bmi and obesity > triglycerides and
            obesity > phys_activity_days and obesity > sleep_hours):
        risk = obesity

    if (alcohol_consumption > risk and alcohol_consumption > exercise_hours and
            alcohol_consumption > prev_heart_probs and alcohol_consumption > medication_use and
            alcohol_consumption > stress_level and alcohol_consumption > sedentary_hours and
            alcohol_consumption > bmi and alcohol_consumption > triglycerides and
            alcohol_consumption > phys_activity_days and alcohol_consumption > sleep_hours):
        risk = alcohol_consumption

    if (exercise_hours > risk and exercise_hours > prev_heart_probs and
            exercise_hours > medication_use and exercise_hours > stress_level and
            exercise_hours > sedentary_hours and exercise_hours > bmi and
            exercise_hours > triglycerides and exercise_hours > phys_activity_days and
            exercise_hours > sleep_hours):
        risk = exercise_hours

    if (prev_heart_probs > risk and prev_heart_probs > medication_use and
            prev_heart_probs > stress_level and prev_heart_probs > sedentary_hours and
            prev_heart_probs > bmi and prev_heart_probs > triglycerides and
            prev_heart_probs > phys_activity_days and prev_heart_probs > sleep_hours):
        risk = prev_heart_probs

    if (medication_use > risk and medication_use > stress_level and
            medication_use > sedentary_hours and medication_use > bmi and
            medication_use > triglycerides and medication_use > phys_activity_days and
            medication_use > sleep_hours):
        risk = medication_use

    if (stress_level > risk and stress_level > sedentary_hours and
            stress_level > bmi and stress_level > triglycerides and
            stress_level > phys_activity_days and stress_level > sleep_hours):
        risk = stress_level

    if (sedentary_hours > risk and sedentary_hours > bmi and
            sedentary_hours > triglycerides and sedentary_hours > phys_activity_days and
            sedentary_hours > sleep_hours):
        risk = sedentary_hours

    if bmi > risk and bmi > triglycerides and bmi > phys_activity_days and bmi > sleep_hours:
        risk = bmi

    if triglycerides > risk and triglycerides > phys_activity_days and triglycerides > sleep_hours:
        risk = triglycerides

    if phys_activity_days > risk and phys_activity_days > sleep_hours:
        risk = phys_activity_days

    if sleep_hours > risk:
        risk = sleep_hours

    return risk


def HeartAttackRisk_Range(x):
    """
    From provided heartbeat model: map numeric risk index to risk category label.
    THIS DETERMINES THE OVERALL RISK RANGE DISPLAYED IN THE DASHBOARD.
    """
    if x <= 50:
        return "Good"
    elif x > 50 and x <= 100:
        return "Moderate"
    elif x > 100 and x <= 200:
        return "Poor"
    elif x > 200 and x <= 300:
        return "Unhealthy"
    elif x > 300 and x <= 400:
        return "Very unhealthy"
    elif x > 400 and x <= 800:
        return "Hazardous"
    else:
        return "Unknown"
