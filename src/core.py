from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_FILE = PROJECT_ROOT / "models" / "student_score_model.joblib"
METRICS_FILE = PROJECT_ROOT / "models" / "metrics.json"
DATA_FILE = PROJECT_ROOT / "data" / "Student_Performance.csv"
REPORTS_DIR = PROJECT_ROOT / "reports"
STUDY_LOG_FILE = REPORTS_DIR / "study_log.csv"
PRED_HISTORY_FILE = REPORTS_DIR / "prediction_history.csv"

ASSIGNMENTS_COL = "assignments_completed"
MISSING_TEXT_TOKENS = {"", "na", "n/a", "nan", "none", "null", "unknown"}

APP_NAME = "StudentScore"
GRADE_SCALE: list[tuple[str, float, float, str]] = [
    ("A", 90.0, 100.0, "Xuất sắc"),
    ("B", 80.0, 89.99, "Giỏi"),
    ("C", 70.0, 79.99, "Khá"),
    ("D", 60.0, 69.99, "Trung bình"),
    ("E", 50.0, 59.99, "Yếu"),
    ("F", 0.0, 49.99, "Kém"),
]

COL_VI = {
    "timestamp": "Thời gian",
    "date": "Ngày",
    "note": "Ghi chú",
    "student_id": "Mã học sinh",
    "age": "Tuổi",
    "gender": "Giới tính",
    "school_type": "Loại trường",
    "parent_education": "Học vấn phụ huynh",
    "study_hours": "Thời gian học (giờ)",
    "attendance_percentage": "Chuyên cần (%)",
    "internet_access": "Có Internet",
    "travel_time": "Thời gian di chuyển",
    "extra_activities": "Hoạt động ngoại khóa",
    "study_method": "Phương pháp học",
    "math_score": "Điểm Toán (thang 100)",
    "science_score": "Điểm Khoa học (thang 100)",
    "english_score": "Điểm Tiếng Anh (thang 100)",
    "overall_score": "Điểm tổng (overall_score)",
    "final_grade": "Xếp loại",
    ASSIGNMENTS_COL: "Số bài tập hoàn thành",
    "predicted_overall_score": "Điểm tổng dự đoán",
}

VALUE_VI: dict[str, dict[str, str]] = {
    "gender": {"male": "Nam", "female": "Nữ", "other": "Khác"},
    "internet_access": {"yes": "Có", "no": "Không"},
    "extra_activities": {"yes": "Có", "no": "Không"},
    "school_type": {"public": "Công lập", "private": "Tư thục"},
    "study_method": {
        "notes": "Ghi chú",
        "textbook": "Sách giáo khoa",
        "group study": "Học nhóm",
        "coaching": "Học thêm",
        "mixed": "Kết hợp",
        "online videos": "Video online",
    },
    "parent_education": {
        "no formal": "Không chính quy",
        "high school": "THPT",
        "diploma": "Cao đẳng/Chứng chỉ",
        "graduate": "Đại học",
        "post graduate": "Sau đại học",
        "phd": "Tiến sĩ",
    },
    "travel_time": {
        "<15 min": "< 15 phút",
        "15-30 min": "15–30 phút",
        "30-60 min": "30–60 phút",
        ">60 min": "> 60 phút",
    },
    "final_grade": {"a": "A", "b": "B", "c": "C", "d": "D", "e": "E", "f": "F"},
}


def vi_col(col: str) -> str:
    return COL_VI.get(col, col)


def vi_value(col: str, raw: object) -> str:
    mapping = VALUE_VI.get(col)
    if not mapping:
        return str(raw)
    return mapping.get(str(raw).lower(), str(raw))


def add_assignments_completed(df: pd.DataFrame) -> pd.DataFrame:
    if ASSIGNMENTS_COL in df.columns:
        return df
    study_hours = pd.to_numeric(df.get("study_hours"), errors="coerce")
    attendance = pd.to_numeric(df.get("attendance_percentage"), errors="coerce")
    extra = (df.get("extra_activities").astype(str).str.lower() == "yes").astype("float")
    approx = (study_hours.fillna(study_hours.median()) * 2.2) + (attendance.fillna(attendance.median()) / 12.0) + (
        extra.fillna(0.0) * 2.0
    )
    df = df.copy()
    df[ASSIGNMENTS_COL] = approx.round().clip(lower=0, upper=60).astype(int)
    return df


# In-memory model cache to avoid disk I/O on every request
_model_cache: dict | None = None
_model_cache_mtime: float = 0.0


def clear_model_cache() -> None:
    global _model_cache, _model_cache_mtime
    _model_cache = None
    _model_cache_mtime = 0.0


def load_artifacts() -> dict:
    global _model_cache, _model_cache_mtime
    if not MODEL_FILE.exists():
        raise FileNotFoundError("Chưa có model. Hãy chạy: python src/train.py")
    current_mtime = MODEL_FILE.stat().st_mtime
    if _model_cache is not None and _model_cache_mtime == current_mtime:
        return _model_cache
    _model_cache = joblib.load(MODEL_FILE)
    _model_cache_mtime = current_mtime
    return _model_cache


def load_data(n_rows: int = 5000) -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE, nrows=n_rows)
    return add_assignments_completed(df)


def count_dataset_rows() -> int:
    if METRICS_FILE.exists():
        metrics = json.loads(METRICS_FILE.read_text(encoding="utf-8"))
        rows = metrics.get("rows")
        if rows is not None:
            return int(rows)
    with DATA_FILE.open(encoding="utf-8") as handle:
        return max(sum(1 for _ in handle) - 1, 0)


_eda_cache: dict | None = None
_eda_cache_key: tuple[float, int, int] | None = None


def clear_eda_cache() -> None:
    global _eda_cache, _eda_cache_key
    _eda_cache = None
    _eda_cache_key = None


def append_row_csv(path: Path, row: dict) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([row])
    if path.exists():
        df.to_csv(path, mode="a", header=False, index=False, encoding="utf-8-sig")
    else:
        df.to_csv(path, mode="w", header=True, index=False, encoding="utf-8-sig")


def read_csv_if_exists(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    try:
        return pd.read_csv(path)
    except Exception:
        return None


def grade_from_score(score: float) -> str:
    bounded = float(max(0.0, min(100.0, score)))
    for grade, min_score, max_score, _ in GRADE_SCALE:
        if min_score <= bounded <= max_score:
            return grade
    return "F"


def grade_scale_rows() -> list[dict[str, str]]:
    def range_label(min_score: float, max_score: float) -> str:
        if max_score >= 100:
            return f"{min_score:.0f} - 100"
        return f"{min_score:.0f} - dưới {max_score + 0.01:.0f}"

    return [
        {
            "grade": grade,
            "range": range_label(min_score, max_score),
            "label": label,
        }
        for grade, min_score, max_score, label in GRADE_SCALE
    ]


def semantic_missing_counts(df: pd.DataFrame) -> pd.Series:
    missing_mask = df.isna().copy()
    object_cols = df.select_dtypes(include=["object", "string"]).columns
    for col in object_cols:
        lowered = df[col].astype("string").str.strip().str.lower()
        missing_mask[col] = missing_mask[col] | lowered.isin(MISSING_TEXT_TOKENS)
    return missing_mask.sum().sort_values(ascending=False)


def load_metrics() -> dict | None:
    if not METRICS_FILE.exists():
        return None
    return json.loads(METRICS_FILE.read_text(encoding="utf-8"))


def format_display_value(col: str, raw: object) -> object:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return ""
    score_cols = {
        "predicted_overall_score",
        "overall_score",
        "math_score",
        "science_score",
        "english_score",
    }
    if col in score_cols:
        try:
            return round(float(raw), 1)
        except (TypeError, ValueError):
            return raw
    if col in {"study_hours", "attendance_percentage"}:
        try:
            return round(float(raw), 1)
        except (TypeError, ValueError):
            return raw
    if isinstance(raw, float):
        return round(raw, 2)
    return raw


PRED_HISTORY_DISPLAY_COLS = [
    "timestamp",
    "study_hours",
    ASSIGNMENTS_COL,
    "math_score",
    "science_score",
    "english_score",
    "predicted_overall_score",
]

STUDY_LOG_DISPLAY_COLS = ["timestamp", "date", "study_hours", ASSIGNMENTS_COL, "note"]


def dataframe_to_records_vi(
    df: pd.DataFrame,
    limit: int | None = None,
    columns: list[str] | None = None,
) -> list[dict]:
    view = df.tail(limit) if limit else df
    if columns:
        cols = [c for c in columns if c in view.columns]
        view = view[cols]
    rows: list[dict] = []
    for _, row in view.iterrows():
        item: dict[str, object] = {}
        for col in view.columns:
            raw = row[col]
            if col in VALUE_VI and pd.notna(raw):
                item[vi_col(col)] = vi_value(col, raw)
            else:
                item[vi_col(col)] = format_display_value(col, raw)
        rows.append(item)
    return rows


def build_predict_schema() -> dict:
    artifacts = load_artifacts()
    feature_columns: list[str] = artifacts["feature_columns"]
    df_preview = load_data(3000)
    missing = sorted(set(feature_columns) - set(df_preview.columns))
    if missing:
        raise ValueError(f"Dataset thiếu cột so với lúc train: {missing}")

    defaults = df_preview[feature_columns].iloc[0].to_dict()
    fields: list[dict] = []
    for col in feature_columns:
        series = df_preview[col]
        field: dict = {"name": col, "label": vi_col(col)}
        if pd.api.types.is_numeric_dtype(series):
            field["type"] = "number"
            field["min"] = float(series.min())
            field["max"] = float(series.max())
            field["default"] = float(defaults[col])
            span = field["max"] - field["min"]
            field["step"] = span / 100 if span > 0 else 1.0
        else:
            options_raw = sorted(series.dropna().astype(str).unique().tolist())
            v_default = str(defaults[col])
            if v_default not in options_raw and options_raw:
                v_default = options_raw[0]
            field["type"] = "select"
            field["default"] = v_default
            field["options"] = [{"value": o, "label": vi_value(col, o)} for o in options_raw]
        fields.append(field)

    return {
        "fields": fields,
        "metrics": load_metrics(),
        "grade_scale": grade_scale_rows(),
    }


def run_predict(payload: dict) -> dict:
    artifacts = load_artifacts()
    feature_columns: list[str] = artifacts["feature_columns"]
    row = {col: payload.get(col) for col in feature_columns}
    X_input = pd.DataFrame([row])[feature_columns]
    pipeline = artifacts["pipeline"]
    pred = float(pipeline.predict(X_input)[0])
    grade = grade_from_score(pred)

    append_row_csv(
        PRED_HISTORY_FILE,
        {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            **row,
            "predicted_overall_score": pred,
        },
    )
    return {"score": pred, "grade": grade}


def build_eda_payload(n_rows: int = 6000, scatter_sample: int = 350) -> dict:
    global _eda_cache, _eda_cache_key

    csv_mtime = DATA_FILE.stat().st_mtime if DATA_FILE.exists() else 0.0
    cache_key = (csv_mtime, n_rows, scatter_sample)
    if _eda_cache is not None and _eda_cache_key == cache_key:
        return _eda_cache

    total_rows = count_dataset_rows()
    df = load_data(n_rows)
    score_col = "overall_score"
    num_df = df.select_dtypes(include=["number"])
    num_cols = num_df.columns.tolist()

    missing = semantic_missing_counts(df)
    missing = missing[missing > 0]
    missing_rows = [
        {"column": vi_col(str(col)), "count": int(cnt)} for col, cnt in missing.items()
    ]

    desc_rows: list[dict] = []
    if not num_df.empty:
        desc = num_df.describe()
        for col in desc.columns:
            row: dict[str, object] = {"column": vi_col(str(col))}
            for stat in desc.index:
                val = desc.at[stat, col]
                row[str(stat)] = round(float(val), 2) if pd.notna(val) else None
            desc_rows.append(row)

    histogram: list[dict] = []
    if score_col in df.columns:
        s = pd.to_numeric(df[score_col], errors="coerce").dropna()
        if not s.empty:
            binned = pd.cut(s.clip(0, 100), bins=10, include_lowest=True)
            for interval, count in binned.value_counts().sort_index().items():
                histogram.append(
                    {
                        "bin": f"{int(interval.left)}–{int(interval.right)}",
                        "count": int(count),
                    }
                )

    def scatter_points(x_col: str | None) -> list[dict]:
        if not x_col or score_col not in df.columns:
            return []
        tmp = df[[x_col, score_col]].dropna()
        if tmp.empty:
            return []
        if len(tmp) > scatter_sample:
            tmp = tmp.sample(scatter_sample, random_state=42)
        xs = tmp[x_col].astype(float).to_numpy()
        ys = tmp[score_col].astype(float).to_numpy()
        return [{"x": float(x), "y": float(y)} for x, y in zip(xs, ys, strict=False)]

    x1 = "study_hours" if "study_hours" in df.columns else (num_cols[0] if num_cols else None)
    x2 = ASSIGNMENTS_COL if ASSIGNMENTS_COL in df.columns else None

    correlation: list[dict] = []
    if score_col in num_cols and len(num_cols) >= 2:
        corr = num_df.corr(numeric_only=True)[score_col].dropna().sort_values(ascending=False)
        corr = corr.drop(labels=[score_col], errors="ignore")
        for name, val in corr.head(12).items():
            correlation.append({"variable": vi_col(str(name)), "value": round(float(val), 3)})

    payload = {
        "overview": {
            "rows": total_rows,
            "sample_rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            "numeric_columns": int(num_df.shape[1]),
        },
        "missing": missing_rows,
        "describe": desc_rows,
        "histogram": histogram,
        "scatter": {
            "study_hours": {
                "label_x": vi_col(x1) if x1 else "",
                "label_y": vi_col(score_col),
                "points": scatter_points(x1),
            },
            "assignments": {
                "label_x": vi_col(x2) if x2 else "",
                "label_y": vi_col(score_col),
                "points": scatter_points(x2),
            },
        },
        "correlation": correlation,
        "cached": True,
    }
    _eda_cache = payload
    _eda_cache_key = cache_key
    return payload


def add_study_log(date: str, study_hours: float, assignments: int, note: str) -> None:
    append_row_csv(
        STUDY_LOG_FILE,
        {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "date": date,
            "study_hours": float(study_hours),
            ASSIGNMENTS_COL: int(assignments),
            "note": note,
        },
    )


def _build_daily_chart(log_df: pd.DataFrame) -> list[dict]:
    chart_df = log_df.copy()
    chart_df["date"] = pd.to_datetime(chart_df["date"], errors="coerce")
    chart_df = chart_df.dropna(subset=["date"]).sort_values("date")
    if chart_df.empty:
        return []

    chart_df["study_hours"] = pd.to_numeric(chart_df["study_hours"], errors="coerce").fillna(0)
    chart_df[ASSIGNMENTS_COL] = pd.to_numeric(chart_df[ASSIGNMENTS_COL], errors="coerce").fillna(0)
    daily = chart_df.groupby("date", as_index=False)[["study_hours", ASSIGNMENTS_COL]].sum()

    rows: list[dict] = []
    for _, row in daily.iterrows():
        rows.append(
            {
                "date": pd.Timestamp(row["date"]).strftime("%Y-%m-%d"),
                "study_hours": float(row["study_hours"]),
                "assignments": int(row[ASSIGNMENTS_COL]),
            }
        )
    return rows


def _build_pred_chart(pred_df: pd.DataFrame) -> list[dict]:
    p = pred_df.copy()
    p["timestamp"] = pd.to_datetime(p["timestamp"], errors="coerce")
    p = p.dropna(subset=["timestamp"]).sort_values("timestamp").tail(80)
    if p.empty or "predicted_overall_score" not in p.columns:
        return []

    rows: list[dict] = []
    for _, row in p.iterrows():
        rows.append(
            {
                "timestamp": pd.Timestamp(row["timestamp"]).isoformat(timespec="seconds"),
                "score": float(row["predicted_overall_score"]),
            }
        )
    return rows


def study_dashboard() -> dict:
    log_df = read_csv_if_exists(STUDY_LOG_FILE)
    pred_df = read_csv_if_exists(PRED_HISTORY_FILE)

    total_days = 0
    total_hours = 0.0
    total_assignments = 0
    daily_chart: list[dict] = []
    pred_chart: list[dict] = []

    if log_df is not None and not log_df.empty:
        total_days = int(log_df["date"].nunique())
        total_hours = float(pd.to_numeric(log_df["study_hours"], errors="coerce").fillna(0).sum())
        total_assignments = int(pd.to_numeric(log_df[ASSIGNMENTS_COL], errors="coerce").fillna(0).sum())
        daily_chart = _build_daily_chart(log_df)

    if pred_df is not None and not pred_df.empty:
        pred_chart = _build_pred_chart(pred_df)

    logs = (
        dataframe_to_records_vi(log_df, 40, STUDY_LOG_DISPLAY_COLS)
        if log_df is not None and not log_df.empty
        else []
    )

    return {
        "kpis": {
            "days": total_days,
            "hours": round(total_hours, 1),
            "assignments": total_assignments,
        },
        "daily_chart": daily_chart,
        "pred_chart": pred_chart,
        "logs": logs,
    }
