
from pathlib import Path

import joblib
from sklearn.ensemble import IsolationForest
import pandas as pd
from data_preprocessor import prepare_data, FEATURE_NAMES


MODEL_PATH = Path(__file__).parent / "isolation_forest.pkl"

MIN_WINDOWS = 10


def train_model():
    print("Preparing training data...", flush=True)

    dataset = prepare_data(mode="training")
    dataset = dataset[1:]

    if len(dataset) < MIN_WINDOWS:
        print(
            f"Not enough training data: {len(dataset)} windows. "
            f"Need at least {MIN_WINDOWS}."
        )
        return

    X = [
        [row[feature] for feature in FEATURE_NAMES]
        for row in dataset
    ]

    print("Training Isolation Forest...", flush=True)

    model = IsolationForest(
        n_estimators=100,
        contamination=0.05 ,
        random_state=42
    )
    print(pd.DataFrame(X, columns=FEATURE_NAMES).describe().to_string())
    model.fit(X)

    X_df = pd.DataFrame(X, columns=FEATURE_NAMES)

    baseline = X_df.median().to_dict()
    mad = (X_df - X_df.median()).abs().median().to_dict()

    joblib.dump(
        {
            "model": model,
            "features": FEATURE_NAMES,
            "window_minutes": 1,
            "baseline": baseline,
            "mad": mad,
        },MODEL_PATH)

    print("Model trained successfully!")
    print("Training windows:", len(X))
    print("Model saved to:", MODEL_PATH)


if __name__ == "__main__":
    train_model()
