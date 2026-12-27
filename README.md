# Web luyện thi Tiếng Anh lớp 3 — Cuối học kì 1 (2026–2027)

Bộ ứng dụng web tĩnh (HTML/CSS/JS thuần, không framework, không build tool) luyện thi **Tiếng Anh 3 – Global Success (Tập 1, Starter + Unit 1–10)**, sẵn sàng deploy trực tiếp lên **GitHub Pages**.

## 1. Cấu trúc thư mục

```text
web-quiz/
├── DAC_TA_HK1.md          # Bản đặc tả đã đối chiếu trực tiếp từ Book map & Wordlist SGK Tập 1
├── index.html             # Ứng dụng web tĩnh (HTML + CSS + JS inline + SVG minh họa)
├── data/
│   ├── manifest.json      # Danh sách 6 đề thi
│   ├── de-01.json         # Đề 1 (36 câu · 10,0 điểm · 35 phút)
│   ├── de-02.json         # Đề 2 (36 câu · 10,0 điểm · 35 phút)
│   ├── de-03.json         # Đề 3 (36 câu · 10,0 điểm · 35 phút)
│   ├── de-04.json         # Đề 4 (36 câu · 10,0 điểm · 35 phút)
│   ├── de-05.json         # Đề 5 (36 câu · 10,0 điểm · 35 phút)
│   └── de-06.json         # Đề 6 (36 câu · 10,0 điểm · 35 phút)
├── audio/                 # 32 file .mp3 (Listening cho cả 6 đề + Speaking cho Đề 1–2)
├── generate_audio.py      # Script Python dùng edge-tts + pydub/ffmpeg tạo audio
└── README.md              # Hướng dẫn sử dụng và deploy GitHub Pages
```

## 2. Ma trận mỗi đề (36 câu · 10,0 điểm · 35 phút)

| Phần | Mức 1 | Mức 2 | Mức 3 | Tổng câu | Tổng điểm |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Listening** (TN) | 8 câu (2,0 đ) | 4 câu (1,0 đ) | 0 | 12 | 3,0 |
| **Reading** (TN) | 4 câu (1,0 đ) | 6 câu (1,5 đ) | 0 | 10 | 2,5 |
| **Writing** (TL) | 2 câu (0,5 đ) | 2 câu (0,5 đ) | 3 câu (1,5 đ) | 7 | 2,5 |
| **Speaking** (TL) | 4 câu (1,0 đ) | 2 câu (0,5 đ) | 1 câu (0,5 đ) | 7 | 2,0 |
| **Tổng** | **18 câu (4,5 đ)** | **14 câu (3,5 đ)** | **4 câu (2,0 đ)** | **36** | **10,0** |

## 3. Chạy thử trên máy tính cá nhân

Do trình duyệt chặn `fetch('./data/manifest.json')` khi mở trực tiếp bằng `file://`, hãy chạy một server HTTP nhỏ trong thư mục `web-quiz/`:

```bash
cd web-quiz
python -m http.server 8000
```

Sau đó mở trình duyệt tại: `http://localhost:8000`

> **Lưu ý về âm thanh fallback:** Nếu chưa chạy `generate_audio.py` để tạo file `.mp3`, `index.html` sẽ **tự động chuyển sang đọc `transcript` bằng Web Speech API** (`window.speechSynthesis`, tốc độ chậm rõ) để học sinh vẫn luyện nghe được ngay.

## 4. Hướng dẫn tạo file audio `.mp3` bằng `generate_audio.py`

### Bước 1: Cài đặt thư viện Python
Cách dễ nhất (tự kèm `ffmpeg` qua `imageio-ffmpeg`, không cần cài riêng):
```bash
pip install edge-tts pydub imageio-ffmpeg
```

### Bước 2: (Tùy chọn) Cài đặt `ffmpeg` hệ thống nếu không dùng `imageio-ffmpeg`
- **Windows:**
  ```powershell
  winget install Gyan.FFmpeg
  ```
- **macOS:**
  ```bash
  brew install ffmpeg
  ```
- **Ubuntu/Debian:**
  ```bash
  sudo apt install ffmpeg
  ```

### Bước 3: Chạy script tạo audio
```bash
cd web-quiz
python generate_audio.py
```

Các tùy chọn hữu ích:
```bash
# Chỉ tạo audio cho Đề 1
python generate_audio.py --exam de-01

# Chỉ tạo Listening, bỏ qua file audio câu hỏi Speaking
python generate_audio.py --skip-speaking

# Chỉnh tốc độ đọc (mặc định -15%)
python generate_audio.py --rate -20%
```

Sau khi chạy xong, các file `./audio/de-01-p1.mp3`, `de-01-p2.mp3`, `de-01-p3.mp3`, `de-01-sp1.mp3`… sẽ được tạo sẵn và `index.html` sẽ tự ưu tiên phát file `.mp3`.

## 5. Hướng dẫn deploy lên GitHub Pages

1. Đưa thư mục `web-quiz/` (cùng các file `data/`, `audio/` nếu đã tạo `.mp3`) lên một GitHub repository.
2. Vào **Settings → Pages** của repository.
3. Ở mục **Build and deployment**:
   - **Source:** `Deploy from a branch`
   - **Branch:** `main` (hoặc nhánh mặc định), chọn thư mục `/` (nếu bạn đặt nội dung `web-quiz/` ở gốc repo) hoặc dùng GitHub Actions xuất riêng thư mục `web-quiz/`.
4. Mọi đường dẫn `fetch` và `<audio>` đều là **đường dẫn tương đối** (`./data/...`, `./audio/...`) nên hoạt động chuẩn trên `https://<username>.github.io/<repo>/`.

## 6. Hướng dẫn kết nối Google Sheets + Google Drive để chấm bài từ máy khác (3 phút)

1. Tạo một **Google Sheet** mới.
2. Vào **Tiện ích mở rộng → Apps Script**, xóa đoạn code mẫu rồi dán toàn bộ nội dung file [`google_apps_script.gs`](./google_apps_script.gs).
3. Đổi hằng số `TEACHER_PIN` (mặc định `"123456"`) thành mã PIN riêng của bạn, rồi bấm **Lưu**.
4. Bấm **Triển khai (Deploy) → Tùy chọn triển khai mới → Ứng dụng web (Web app)**:
   - Thực thi dưới dạng (*Execute as*): **Tôi (Me)**
   - Người có quyền truy cập (*Who has access*): **Bất kỳ ai (Anyone)**
   - Bấm **Triển khai**, cấp quyền truy cập Sheets + Drive, sau đó sao chép **URL Ứng dụng web** (có đuôi `/exec`).
5. Dán URL đó vào hằng số `DEFAULT_SYNC_URL` ở đầu thẻ `<script>` trong `index.html` rồi `git push` (hoặc chia sẻ link kèm `?api=<URL>`, hoặc dán trực tiếp trong mục **Chấm bài (Giáo viên)** trên web).

Sau khi kết nối:
- **Học sinh** nhập Họ tên + Lớp và bấm **Nộp bài**: web tự gửi bài làm lên tab `BaiNop` trong Google Sheet và lưu file ghi âm Speaking vào thư mục `TiengAnh3_HK1_Speaking_Audio` trên Google Drive.
- **Giáo viên** mở nút **Chấm bài (Giáo viên)** từ bất kỳ máy nào, nhập mã PIN, nghe lại ghi âm Speaking, tích **Đạt / Chưa đạt** cho câu mở và bấm **Lưu điểm lên Google Sheets**.
- Ngoài ra, web luôn có nút **Tải file bài làm dự phòng (.json)** để lưu offline hoặc gửi qua Zalo nếu mất mạng.
