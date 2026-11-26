"""
GradeWise AI: Machine Learning Training Pipeline
Trains:
1. Linear Regression Model for Next-Semester SGPA Prediction
2. K-Means Clustering Model for Subject Performance Segmentation
"""

import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.cluster import KMeans
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from backend.config import Config

def generate_academic_training_dataset(n_samples=600, random_seed=42):
    """
    Generates a structured, mathematically sound academic dataset modeling
    LPU B.Tech student academic trajectories across engineering coursework.
    Strict rule: Zero attendance dependency.
    """
    np.random.seed(random_seed)

    # Features:
    # 1. previous_sgpa: between 5.0 and 9.8
    previous_sgpa = np.random.uniform(5.2, 9.8, n_samples)
    
    # 2. current_cgpa: correlated with previous sgpa + slight noise
    current_cgpa = np.clip(0.85 * previous_sgpa + np.random.normal(0, 0.4, n_samples), 5.0, 10.0)
    
    # 3. internal_ca_pct: Continuous Assessment percentage (0 - 100)
    internal_ca_pct = np.clip(10 * current_cgpa + np.random.normal(0, 6, n_samples), 40.0, 98.0)
    
    # 4. credit_load: enrolled credits (18.0 to 26.0)
    credit_load = np.random.choice([18.0, 19.0, 22.0, 24.0, 25.0, 26.0], size=n_samples)

    # Realistic Ground Truth Next SGPA formulation (pure academic features):
    next_sgpa = (
        0.42 * previous_sgpa +
        0.36 * current_cgpa +
        0.024 * internal_ca_pct -
        0.015 * (credit_load - 20) +
        np.random.normal(0, 0.22, n_samples)
    )
    next_sgpa = np.clip(next_sgpa, 4.0, 10.0)

    df = pd.DataFrame({
        "previous_sgpa": previous_sgpa,
        "current_cgpa": current_cgpa,
        "internal_ca_pct": internal_ca_pct,
        "credit_load": credit_load,
        "next_sgpa": next_sgpa
    })

    return df

def generate_subject_clustering_dataset(n_samples=500, random_seed=42):
    """
    Generates realistic subject performance records for K-Means clustering.
    Features: [total_marks_pct, grade_points] (No attendance)
    """
    np.random.seed(random_seed)

    # 1. Strong performance tier (~35%)
    n_strong = int(n_samples * 0.35)
    strong_marks = np.random.uniform(80, 98, n_strong)
    strong_points = np.where(strong_marks >= 90, 10.0, 9.0)

    # 2. Average performance tier (~45%)
    n_avg = int(n_samples * 0.45)
    avg_marks = np.random.uniform(60, 79.9, n_avg)
    avg_points = np.where(avg_marks >= 70, 8.0, 7.0)

    # 3. Needs Improvement tier (~20%)
    n_weak = n_samples - n_strong - n_avg
    weak_marks = np.random.uniform(40, 59.9, n_weak)
    weak_points = np.where(weak_marks >= 50, 6.0, 5.0)

    marks = np.concatenate([strong_marks, avg_marks, weak_marks])
    points = np.concatenate([strong_points, avg_points, weak_points])

    df = pd.DataFrame({
        "total_marks_pct": marks,
        "grade_points": points
    })

    return df

def train_and_save_all_models():
    """
    Executes training, evaluation, and saving for both models without attendance.
    """
    os.makedirs(Config.ML_MODEL_DIR, exist_ok=True)
    results = {}

    # ==========================================
    # 1. Train Linear Regression SGPA Model
    # ==========================================
    print("--- Training Linear Regression SGPA Prediction Model (No Attendance) ---")
    data_sgpa = generate_academic_training_dataset()
    X = data_sgpa[["previous_sgpa", "current_cgpa", "internal_ca_pct", "credit_load"]]
    y = data_sgpa["next_sgpa"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    reg_model = LinearRegression()
    reg_model.fit(X_train, y_train)

    y_pred = reg_model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)

    print(f"Regression Metrics -> MAE: {mae:.4f}, RMSE: {rmse:.4f}, R²: {r2:.4f}")

    joblib.dump(reg_model, Config.SGPA_MODEL_PATH)
    print(f"Saved Regression Model to: {Config.SGPA_MODEL_PATH}")

    results["regression"] = {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "coefficients": reg_model.coef_.tolist(),
        "intercept": round(float(reg_model.intercept_), 4)
    }

    # ==========================================
    # 2. Train K-Means Clustering Model (No Attendance)
    # ==========================================
    print("\n--- Training K-Means Subject Clustering Model (No Attendance) ---")
    data_cluster = generate_subject_clustering_dataset()
    X_cluster = data_cluster[["total_marks_pct", "grade_points"]]

    kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
    kmeans.fit(X_cluster)

    centroids = kmeans.cluster_centers_
    sorted_cluster_order = np.argsort(centroids[:, 0]) # lowest marks to highest marks
    tier_mapping = {
        sorted_cluster_order[0]: "Needs Improvement",
        sorted_cluster_order[1]: "Average Performance",
        sorted_cluster_order[2]: "Strong Performance"
    }

    cluster_bundle = {
        "model": kmeans,
        "tier_mapping": tier_mapping,
        "feature_names": ["total_marks_pct", "grade_points"]
    }

    joblib.dump(cluster_bundle, Config.CLUSTERING_MODEL_PATH)
    print(f"Saved Clustering Model to: {Config.CLUSTERING_MODEL_PATH}")

    results["clustering"] = {
        "n_clusters": 3,
        "tier_mapping": {int(k): v for k, v in tier_mapping.items()}
    }

    return results

if __name__ == "__main__":
    train_and_save_all_models()
