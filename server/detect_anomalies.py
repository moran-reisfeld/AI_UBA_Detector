
from pathlib import Path

import joblib

from data_preprocessor import (
    prepare_data,
    FEATURE_NAMES,
    WINDOW_MINUTES
)

FEATURE_FAMILIES = {
    "process_count": "PROCESS ACTIVITY",
    "new_process_count": "PROCESS ACTIVITY",
    "file_operations": "FILE ACTIVITY",
    "network_bytes": "NETWORK ACTIVITY",
    "unique_ips": "NETWORK ACTIVITY",
}

FEATURE_UNITS = {
    "process_count": "processes",
    "new_process_count": "new processes",
    "file_operations": "operations",
    "network_bytes": "bytes",
    "unique_ips": "IPs",
}


MODEL_PATH = Path(__file__).parent / "isolation_forest.pkl"


class AnomalyDetector:

    def __init__(self):
        saved = joblib.load(MODEL_PATH)

        self.model = saved["model"]
        self.feature_names = saved["features"]
        self.last_window = None
        self.baseline = saved["baseline"]
        self.mad = saved["mad"]


        if self.feature_names != FEATURE_NAMES:
            raise ValueError("Model feature names do not match")

        model_window = saved.get("window_minutes")

        if model_window is not None and model_window != WINDOW_MINUTES:
            raise ValueError(
                "Training and detection window sizes do not match"
            )

    def detect_new_windows(self):
        dataset = prepare_data(mode="detection")

        for row in dataset:
            window = row["window"]

            if self.last_window is not None and window <= self.last_window:
                continue

            X = [[
                row[feature]
                for feature in self.feature_names
            ]]

            prediction = self.model.predict(X)[0]
            score = self.model.decision_function(X)[0]

            status = ("NORMAL" if prediction == 1
                else "ANOMALY")

            print("\n---------------------------")
            print("Window:", window)
            print("Status:", status)
            print("Score:", round(float(score), 4))
            if status == "ANOMALY":
                print()
                self.explain_anomaly(dict(zip(self.feature_names, X[0])))
            print("---------------------------\n")

            self.last_window = window

    def explain_anomaly(self, window):
        deviations = {}

        for feature, median in self.baseline.items():
            observed = float(window[feature])
            median = float(median)
            mad = float(self.mad[feature])

            if mad > 0:
                deviation = abs(observed - median) / mad
            else:
                deviation = abs(observed - median) / max(abs(median), 1.0)

            deviations[feature] = deviation

        unusual_feature = max(deviations, key=deviations.get)

        family = FEATURE_FAMILIES[unusual_feature]
        unit = FEATURE_UNITS[unusual_feature]

        observed = window[unusual_feature]
        baseline = self.baseline[unusual_feature]

        print(f"Suspected family: {family}")
        print(f"Unusual feature: {unusual_feature}")
        print()
        print(f"Observed: {observed:g} {unit}")
        print(f"Training baseline: {baseline:g} {unit}")
