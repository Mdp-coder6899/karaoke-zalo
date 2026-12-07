# 🎤 Karaoke YouTube → MP3 Zalo Gia Đình

Ứng dụng Web App (PWA) nhẹ, miễn phí **0đ**, chạy ngay trên máy tính cá nhân ở nhà giúp các thành viên trong gia đình chuyển link Karaoke trên YouTube thành file **MP3 chuẩn âm lượng gốc** (kèm tên bài + ảnh bìa) và gửi thẳng lên **Zalo**.

---

## Tính năng chính
- **Giữ nguyên âm lượng chuẩn gốc** (không can thiệp âm lượng, chuyển đổi nhanh ~3–6 giây/bài, mặc định MP3 192kbps).
- **Thông minh với link copy từ YouTube:** Dán cả đoạn chữ dài chứa link YouTube đều tự tách đúng link.
- **Giao diện chữ to, dễ bấm trên điện thoại:** Có sẵn trình phát nghe thử, nút **Gửi lên Zalo ngay (1 chạm)** và danh sách bài hát gần đây của gia đình.
- **Bộ nhớ đệm (Cache) thông minh:** Bài hát nào đã từng tải trong vòng 7 ngày sẽ trả về ngay trong < 1 giây; tự động dọn file cũ để không đầy ổ cứng.
- **Tùy chọn khóa mã PIN gia đình:** Chỉ cần đặt `FAMILY_PIN` trong file `.env`.
- **Tùy chọn Bot Zalo tự động (`zalo-bot/`):** Nếu muốn tự động 100% — thả link YouTube vào nhóm Zalo gia đình là bot trả thẳng file MP3 trong nhóm (khuyên dùng **nick Zalo phụ**).

---

## Cách chạy nhanh trên Windows (2 bước)

### Bước 1: Bật Web App
Nhấn đúp vào file **`start_webapp.bat`**.
- Lần đầu chạy sẽ tự cài thư viện Python (kèm sẵn `yt-dlp` và `ffmpeg`).
- Mở thử trên máy tính tại: `http://localhost:8000`

### Bước 2: Mở cho điện thoại gia đình dùng qua Wi-Fi & 4G (HTTPS miễn phí)
Trên điện thoại, trình duyệt yêu cầu **HTTPS** để bật nút **"Gửi lên Zalo ngay"** (Web Share API) và cài app ra màn hình chính:
1. Cài `cloudflared` (chỉ cần làm 1 lần trong PowerShell):
   ```powershell
   winget install --id Cloudflare.cloudflared
   ```
2. Nhấn đúp file **`start_tunnel.bat`** → sao chép đường link `https://xxxx.trycloudflare.com` hiện ra trên màn hình gửi cho các thành viên trong gia đình.

### Mẹo cài đặt cực tiện trên điện thoại
- **Android (Chrome):** Mở link HTTPS → bấm dấu `⋮` → **Cài đặt ứng dụng / Thêm vào màn hình chính**. Từ đó, khi xem Karaoke trên app YouTube chỉ cần bấm **Chia sẻ → chọn Karaoke MP3** là tự động chuyển sang MP3!
- **iPhone (Safari):** Mở link HTTPS → bấm nút **Chia sẻ** → **Thêm vào MH chính**.

---

## (Tùy chọn) Bật Bot Zalo tự động gửi MP3 vào nhóm gia đình

> ⚠️ **Lưu ý an toàn:** Module này dùng thư viện không chính thức (`zca-js`). Hãy đăng nhập bằng **tài khoản Zalo phụ** (tạo 1 nick phụ đặt tên *Trợ lý Karaoke* rồi mời vào nhóm gia đình), không nên dùng tài khoản Zalo chính.

1. Đảm bảo **`start_webapp.bat`** đang chạy.
2. Nhấn đúp **`start_zalobot.bat`** → mở file ảnh `zalo-bot/qr.png` (hoặc quét QR trên cửa sổ dòng lệnh) bằng app Zalo của nick phụ.
3. Vào nhóm Zalo gia đình, nhắn **`!id`** → bot sẽ trả về `Thread ID` của nhóm.
4. Mở file **`.env`**, dán ID đó vào dòng:
   ```env
   ALLOWED_THREAD_IDS=1234567890123456789
   ```
5. Khởi động lại `start_zalobot.bat`. Từ giờ ai thả link YouTube vào nhóm gia đình, bot sẽ tự chuyển sang MP3 và gửi file thẳng vào nhóm!
