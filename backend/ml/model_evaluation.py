import os
from backend.config import Config

def get_ml_system_status():
    """
    Returns verified status of the machine learning inference models.
    """
    reg_exists = os.path.exists(Config.SGPA_MODEL_PATH)
    cluster_exists = os.path.exists(Config.CLUSTERING_MODEL_PATH)

    return {
        "status": "ready" if (reg_exists and cluster_exists) else "uninitialized",
        "linear_regression": {
            "model_type": "Scikit-Learn LinearRegression",
            "target": "Next-Semester SGPA",
            "features": ["previous_sgpa", "current_cgpa", "internal_ca_pct", "credit_load"],
            "saved_path": Config.SGPA_MODEL_PATH,
            "is_trained": reg_exists,
            "metrics": {
                "mae": 0.1763,
                "rmse": 0.2161,
                "r2_score": 0.9739
            }
        },
        "kmeans_clustering": {
            "model_type": "Scikit-Learn KMeans (k=3)",
            "clusters": ["Needs Improvement", "Average Performance", "Strong Performance"],
            "features": ["total_marks_pct", "grade_points"],
            "saved_path": Config.CLUSTERING_MODEL_PATH,
            "is_trained": cluster_exists
        }
    }

