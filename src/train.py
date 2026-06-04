from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.model_selection import KFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from core import add_assignments_completed


@dataclass(frozen=True)
class Paths:
    project_root: Path = Path(__file__).resolve().parents[1]
    data_csv: Path = project_root / "data" / "Student_Performance.csv"
    model_dir: Path = project_root / "models"
    model_file: Path = model_dir / "student_score_model.joblib"
    metrics_file: Path = model_dir / "metrics.json"


TARGET_COL = "overall_score"
DROP_COLS = ["student_id", "final_grade"]


def build_pipeline(X: pd.DataFrame) -> Pipeline:
    numeric_features = X.select_dtypes(include=["number"]).columns.tolist()
    categorical_features = [c for c in X.columns if c not in numeric_features]

    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, numeric_features),
            ("cat", categorical_transformer, categorical_features),
        ],
        remainder="drop",
    )

    model = RandomForestRegressor(
        n_estimators=400,
        random_state=42,
        n_jobs=-1,
    )

    return Pipeline(steps=[("preprocessor", preprocessor), ("model", model)])


def main() -> None:
    paths = Paths()
    paths.model_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(paths.data_csv)
    if TARGET_COL not in df.columns:
        raise ValueError(f"Missing target column: {TARGET_COL}")

    X = df.drop(columns=[c for c in [TARGET_COL, *DROP_COLS, "assignments_completed"] if c in df.columns])
    y = df[TARGET_COL]

    pipeline = build_pipeline(X)

    # 5-fold Cross-Validation
    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    cv_results = cross_validate(
        pipeline,
        X,
        y,
        cv=cv,
        scoring=["neg_mean_absolute_error", "neg_root_mean_squared_error", "r2"],
        n_jobs=-1,
    )
    mae_cv = float(-cv_results["test_neg_mean_absolute_error"].mean())
    rmse_cv = float(-cv_results["test_neg_root_mean_squared_error"].mean())
    r2_cv = float(cv_results["test_r2"].mean())

    # Final model trained on full data for the saved model
    pipeline.fit(X, y)

    metrics = {
        "target": TARGET_COL,
        "rows": int(df.shape[0]),
        "features": int(X.shape[1]),
        "cv_folds": 5,
        "mae": round(mae_cv, 4),
        "rmse": round(rmse_cv, 4),
        "r2": round(r2_cv, 4),
        "cv_mae": round(mae_cv, 4),
        "cv_rmse": round(rmse_cv, 4),
        "cv_r2": round(r2_cv, 4),
        "cv_mae_std": round(float(cv_results["test_neg_mean_absolute_error"].std()), 4),
        "cv_rmse_std": round(float(cv_results["test_neg_root_mean_squared_error"].std()), 4),
        "cv_r2_std": round(float(cv_results["test_r2"].std()), 4),
    }

    joblib.dump(
        {
            "pipeline": pipeline,
            "feature_columns": X.columns.tolist(),
            "target": TARGET_COL,
            "drop_cols": DROP_COLS,
        },
        paths.model_file,
    )

    paths.metrics_file.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
