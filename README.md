# Khai phá dữ liệu — Dự đoán điểm số học sinh

## Mục tiêu
- Dự đoán `overall_score` (bài toán hồi quy) từ các yếu tố học tập trong `data/Student_Performance.csv`.

## Cấu trúc
- `data/Student_Performance.csv`: dữ liệu gốc
- `src/train.py`: train model, lưu `models/student_score_model.joblib` và `models/metrics.json`
- `src/web_app.py`: web app Flask (HTML/CSS/JS)
- `src/core.py`: logic dùng chung (model, EDA, nhật ký, dự đoán)
- `web/`: giao diện (templates + static)
- `reports/`: nhật ký học tập và lịch sử dự đoán (CSV)

## Chạy dự án (Windows + PowerShell)
Tại thư mục dự án:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -U pip
.\.venv\Scripts\python -m pip install -r requirements.txt
```

Train model:

```powershell
.\.venv\Scripts\python src\train.py
```

Chạy web app:

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python src\web_app.py
```

Mở trình duyệt: http://127.0.0.1:5000/login

### Tài khoản demo

| Vai trò | Tên đăng nhập | Mật khẩu |
|---|---|---|
| Học sinh | `huy` | `123456` |
| Giáo viên | `giaovien` | `123456` |
| Quản trị | `admin` | `admin123` |

> Các dòng `WARNING: development server` **không phải lỗi** — chỉ là cảnh báo của Flask. Muốn tự tải lại khi sửa code: `$env:FLASK_DEBUG=1` rồi chạy lại.

## Lưu ý nhập điểm
Điểm Toán / Khoa học / Tiếng Anh trong app dùng **thang 100** (theo dataset), không phải thang 10.
