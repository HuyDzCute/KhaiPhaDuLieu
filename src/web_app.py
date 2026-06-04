from __future__ import annotations



import sys

from datetime import timedelta

from pathlib import Path



_src = Path(__file__).resolve().parent

if str(_src) not in sys.path:

    sys.path.insert(0, str(_src))



from flask import Flask, jsonify, redirect, render_template, request, send_file, url_for



from auth import (

    app_secret_key,

    authenticate,

    current_user,

    demo_accounts_public,

    login_user,

    logout_user,

    register_auth_hooks,

)

from core import (

    APP_NAME,

    PRED_HISTORY_DISPLAY_COLS,

    PRED_HISTORY_FILE,

    STUDY_LOG_DISPLAY_COLS,

    STUDY_LOG_FILE,

    add_study_log,

    build_eda_payload,

    build_predict_schema,

    dataframe_to_records_vi,

    read_csv_if_exists,

    run_predict,

    study_dashboard,

)



WEB_DIR = Path(__file__).resolve().parent.parent / "web"



app = Flask(

    __name__,

    template_folder=str(WEB_DIR / "templates"),

    static_folder=str(WEB_DIR / "static"),

    static_url_path="/static",

)

app.config["SECRET_KEY"] = app_secret_key()

app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=14)



register_auth_hooks(app)





@app.get("/login")

def login_page():

    if current_user() is not None:

        return redirect(url_for("index"))

    next_url = request.args.get("next", "/")

    return render_template(

        "login.html",

        app_name=APP_NAME,

        next_url=next_url,

        demo_accounts=demo_accounts_public(),

    )





@app.post("/api/auth/login")

def auth_login():

    data = request.get_json(force=True) or {}

    username = str(data.get("username", "")).strip()

    password = str(data.get("password", ""))

    remember = bool(data.get("remember"))

    next_url = str(data.get("next") or "/").strip() or "/"



    if not username or not password:

        return jsonify({"error": "Vui lòng nhập tên đăng nhập và mật khẩu."}), 400



    user = authenticate(username, password)

    if user is None:

        return jsonify({"error": "Sai tên đăng nhập hoặc mật khẩu."}), 401



    login_user(user["username"], remember=remember)

    if not next_url.startswith("/") or next_url.startswith("//"):

        next_url = "/"

    return jsonify({"ok": True, "user": user, "redirect": next_url})





@app.post("/api/auth/logout")

def auth_logout():

    logout_user()

    return jsonify({"ok": True, "redirect": "/login"})





@app.get("/api/auth/me")

def auth_me():

    user = current_user()

    if user is None:

        return jsonify({"error": "Vui lòng đăng nhập.", "redirect": "/login"}), 401

    return jsonify({"user": user})





@app.get("/")

def index():

    user = current_user()

    return render_template("index.html", app_name=APP_NAME, user=user)





@app.get("/api/health")

def health():

    return jsonify({"ok": True, "app": APP_NAME, "authenticated": current_user() is not None})





@app.get("/api/predict/schema")

def predict_schema():

    try:

        return jsonify(build_predict_schema())

    except FileNotFoundError as exc:

        return jsonify({"error": str(exc)}), 503





@app.post("/api/predict")

def predict():

    try:

        payload = request.get_json(force=True) or {}

        return jsonify(run_predict(payload))

    except FileNotFoundError as exc:

        return jsonify({"error": str(exc)}), 503

    except Exception as exc:

        return jsonify({"error": str(exc)}), 400





@app.get("/api/eda")

def eda():

    refresh = request.args.get("refresh", "").lower() in {"1", "true", "yes"}

    if refresh:

        from core import clear_eda_cache



        clear_eda_cache()

    return jsonify(build_eda_payload())





@app.get("/api/study")

def study_get():

    return jsonify(study_dashboard())





@app.post("/api/study")

def study_post():

    data = request.get_json(force=True) or {}

    date = str(data.get("date", "")).strip()

    if not date:

        return jsonify({"error": "Vui lòng chọn ngày."}), 400

    try:

        study_hours = float(data.get("study_hours", 0))

        assignments = int(data.get("assignments_completed", 0))

        note = str(data.get("note", "") or "")

    except (TypeError, ValueError) as exc:

        return jsonify({"error": f"Dữ liệu không hợp lệ: {exc}"}), 400



    try:

        add_study_log(date=date, study_hours=study_hours, assignments=assignments, note=note)

    except Exception as exc:

        return jsonify({"error": str(exc)}), 400



    try:

        return jsonify({"ok": True, **study_dashboard()})

    except Exception as exc:

        log_df = read_csv_if_exists(STUDY_LOG_FILE)

        logs = (

            dataframe_to_records_vi(log_df, 40, STUDY_LOG_DISPLAY_COLS)

            if log_df is not None and not log_df.empty

            else []

        )

        return jsonify(

            {

                "ok": True,

                "saved": True,

                "warning": f"Đã lưu nhật ký nhưng không tải lại biểu đồ: {exc}",

                "kpis": {"days": 0, "hours": 0.0, "assignments": 0},

                "daily_chart": [],

                "pred_chart": [],

                "logs": logs,

            }

        )





@app.get("/api/history/predictions")

def history_predictions():

    df = read_csv_if_exists(PRED_HISTORY_FILE)

    if df is None or df.empty:

        return jsonify({"rows": []})

    return jsonify({"rows": dataframe_to_records_vi(df, 400, PRED_HISTORY_DISPLAY_COLS)})





@app.get("/api/history/study")

def history_study():

    df = read_csv_if_exists(STUDY_LOG_FILE)

    if df is None or df.empty:

        return jsonify({"rows": []})

    return jsonify({"rows": dataframe_to_records_vi(df, 400, STUDY_LOG_DISPLAY_COLS)})





@app.get("/download/study_log.csv")

def download_study():

    if not STUDY_LOG_FILE.exists():

        return jsonify({"error": "Chưa có file nhật ký."}), 404

    return send_file(STUDY_LOG_FILE, as_attachment=True, download_name="study_log.csv")





@app.get("/download/prediction_history.csv")

def download_predictions():

    if not PRED_HISTORY_FILE.exists():

        return jsonify({"error": "Chưa có lịch sử dự đoán."}), 404

    return send_file(PRED_HISTORY_FILE, as_attachment=True, download_name="prediction_history.csv")





def main() -> None:

    import os



    for stream in (sys.stdout, sys.stderr):

        reconfigure = getattr(stream, "reconfigure", None)

        if reconfigure:

            try:

                reconfigure(encoding="utf-8")

            except Exception:

                pass



    debug = os.environ.get("FLASK_DEBUG", "").strip() in {"1", "true", "yes"}

    host = "127.0.0.1"

    port = 5000



    print()

    print("=" * 52)

    print("  StudentScore Web — server đã sẵn sàng")

    print(f"  Mở trình duyệt: http://{host}:{port}/login")

    print("  Tài khoản demo: huy / 123456")

    print("  Nhấn Ctrl+C trong terminal để dừng.")

    if debug:

        print("  (Chế độ debug: tự tải lại khi sửa code)")

    print("=" * 52)

    print()



    app.run(host=host, port=port, debug=debug, use_reloader=debug)





if __name__ == "__main__":

    main()

