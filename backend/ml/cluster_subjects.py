import os
import joblib
import numpy as np
from backend.config import Config

class SubjectClusterer:
    def __init__(self, model_path=Config.CLUSTERING_MODEL_PATH):
        self.model_path = model_path
        self.model = None
        self.tier_mapping = None
        self._load_model()

    def _load_model(self):
        if os.path.exists(self.model_path):
            try:
                bundle = joblib.load(self.model_path)
                self.model = bundle["model"]
                self.tier_mapping = bundle["tier_mapping"]
            except Exception as e:
                print(f"Error loading Clustering model: {e}")
                self.model = None

    def analyze_subjects(self, subjects):
        """
        Clusters actual student subjects using K-Means into:
        - Strong Performance
        - Average Performance
        - Needs Improvement
        """
        if not self.model or not self.tier_mapping:
            self._load_model()
            if not self.model:
                return {
                    "has_clusters": False,
                    "reason": "Clustering model is not initialized."
                }

        if not subjects:
            return {
                "has_clusters": False,
                "reason": "No enrolled subjects found in your academic records. Enter marks to view performance clusters."
            }

        clusters = {
            "Strong Performance": [],
            "Average Performance": [],
            "Needs Improvement": []
        }

        import pandas as pd
        # Feature matrix for existing subjects (Pure academic marks, zero attendance)
        for sub in subjects:
            pct = (sub.total_marks / sub.max_marks * 100) if sub.max_marks > 0 else 0.0
            grade_pts = sub.grade_points if sub.grade_points > 0 else (pct / 10.0)

            features = pd.DataFrame([{
                "total_marks_pct": pct,
                "grade_points": grade_pts
            }])
            cluster_id = int(self.model.predict(features)[0])
            tier = self.tier_mapping.get(cluster_id, "Average Performance")

            sub_info = sub.to_dict()
            sub_info["cluster_tier"] = tier
            clusters[tier].append(sub_info)

        return {
            "has_clusters": True,
            "clusters": clusters,
            "summary": {
                "strong_count": len(clusters["Strong Performance"]),
                "average_count": len(clusters["Average Performance"]),
                "needs_improvement_count": len(clusters["Needs Improvement"]),
                "total_analyzed": len(subjects)
            }
        }

clusterer = SubjectClusterer()
