# BẢN84 Studio: thử nghiệm video giải thích 3D

Một mẫu video dọc, dài 24 giây dành cho series kinh doanh BẢN84. Dựng từ hình khối 3D, tọa độ camera và mốc thời gian bằng mã; chữ Việt ghép riêng sau khi chiếu hình, âm thanh hiệu ứng tự tổng hợp. Không lấy footage, nhạc, giọng đọc, kịch bản hay tài sản của tác giả tham chiếu.

## Phân tích mẫu

Nguồn trực tiếp: [Chiên da tình trái, tập M Village](https://www.tiktok.com/@chiendatinhtrai/video/7717192897879198996), trình phát hiển thị khoảng 2:05, tỷ lệ dọc 9:16. Các khung xem được cho thấy:

- **Có câu hỏi trước, thương hiệu sau:** lời mở nói đến số phòng và chuyện không mua tòa nhà; tiếp đó mới hiện thẻ M Village / người sáng lập. Đây là cách đặt câu hỏi, **không phải** xác nhận số liệu hoặc hình thức sở hữu.
- **Biến số liệu thành vật thể:** máy bấm đếm phòng, rồi bản đồ Việt Nam với điểm sáng và số cơ sở. Cùng một câu chuyện đổi góc nhìn từ rất gần sang toàn cảnh, thay vì lặp sơ đồ hoặc hiện một cột chữ.
- **Ánh sáng giúp tách lớp:** nền tối, vùng sáng vàng/nâu, vật thể có chiều sâu; thẻ chữ ở trên và dòng phụ đề tô một từ ở dưới. Tỷ lệ, nhịp, loại tài sản là thứ nên học; không cần bắt chước bảng màu, font, câu chữ hoặc khung hình của tác giả.
- **Giới hạn xác minh:** quan sát được các cảnh đầu, không có phân cảnh đã xác minh cho từng giây toàn bộ clip và không xác định được phần mềm mà tác giả sử dụng. Blender, ứng dụng dựng hoặc video sinh bằng AI là các phương án triển khai, không phải kết luận về nguồn.

## Áp dụng vào BẢN84

| Mốc | Ý chính | Thiết kế |
|---|---|---|
| 00–05 s | Không mua tòa nhà có vận hành được lưu trú? | Cụm tòa nhà thu nhỏ, cửa sổ hắt vàng, máy quay xoay nhẹ |
| 05–10,5 s | Thuê nhà rồi bán đêm phòng; vẫn có tiền thuê và cải tạo | Tách các tầng nhà; chìa khóa nổi lên, đổi góc nhìn |
| 10,5–17 s | 10 phòng × 30 đêm = 300 đêm phòng khả dụng | Bản lịch 30 thẻ nổi lên; không gọi mỗi thẻ là một phòng |
| 17–24 s | Hòa vốn vận hành tại 210/300 đêm phòng, tức 70% | Đồng hồ cơ chạy tới ngưỡng; hiện phép tính và đơn vị |

Màu lấy từ dự án đích: navy `#061830`, kem `#F6F0E4`, vàng `#FFBF30`. Dùng logo gốc `img/icon-512.png` nếu chạy trong repo. Font dựng: Be Vietnam Pro nếu có hai file TTF tương ứng ngay trong thư mục chạy; bản demo được render bằng Noto Sans để bảo đảm dấu tiếng Việt. Chừa mép phải cho UI dọc và đáy cho mô tả. Bản thử chỉ có hiệu ứng âm thanh; không sao chép hoặc giả giọng người làm clip mẫu.

**Kiểm số:** Dùng công thức [U.S. SBA](https://www.sba.gov/counseling/plan-your-business/break-even-point-calculator/): chi phí cố định / (giá bán mỗi đơn vị − chi phí biến đổi mỗi đơn vị). Ví dụ giả định: 105 triệu đồng cố định mỗi tháng, còn lại 500.000đ sau chi phí biến đổi mỗi đêm phòng bán được; cần 210 đêm phòng trên 300 đêm khả dụng. Mô hình này chưa tính dòng tiền đặt cọc, vốn cải tạo, thuế, lãi vay hoặc mùa vụ; hòa vốn vận hành không đồng nghĩa hoàn vốn đầu tư. Không gán ví dụ cho M Village hay dùng như dự báo. Nếu chuyển thành bài về doanh nghiệp cụ thể, chỉ đưa số có nguồn, ngày và phạm vi (sở hữu, thuê, quản lý, hay số đang vận hành là các khái niệm khác nhau).

## Tạo bản review

Từ gốc checkout của `oceantreasurevn-coder/ban84vn.com`:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r tools/ban84-3d/requirements.txt
(cd tools/ban84-3d && python -m unittest -v)
python tools/ban84-3d/render.py --width 720 --logo img/icon-512.png \
  --output review/3d-hoa-von/pilot.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration,size \
  -of json review/3d-hoa-von/pilot.mp4
python3 -m http.server --bind 127.0.0.1 8080
```

Mở `http://127.0.0.1:8080/review/3d-hoa-von/`. Cần FFmpeg có `libx264` và font Việt. Dùng `--stills --output <thư mục>` để duyệt 4 khung trước, hoặc `--width 1080` để tạo bản dọc chất lượng cao hơn. Bản web đã thử là 720×1280, 30 fps, H.264 + AAC, faststart. `pilot.json` chỉ nhận số nguyên dương, cố ý khóa khung 24 giây và nhãn minh họa.

## Cách mở rộng, không đổi luồng chạy hiện tại

- **Mẫu tự động hằng tuần:** tách kịch bản thành dữ liệu có nguồn → chọn hình 3D từ thư viện `scale / flow / comparison / timeline` → render → kiểm số, khung, chữ và nhịp → người duyệt → xuất MP4. Quy trình tính bằng mã; AI chỉ hỗ trợ đề xuất ý tưởng và câu thoại. Không nối thẳng đầu ra render vào Make/Postiz.
- **Tập chủ lực 45–75 giây:** ưu tiên một vài cảnh thật đẹp. Có thể dùng Blender dựng đạo cụ/kiến trúc, PBR, area lights và chuyển động camera, kết xuất PNG/EXR hoặc MP4 rồi ghép typography/voice bằng FFmpeg hay công cụ dựng. Giá trị nằm ở vật thể kể đúng cơ chế, không phải dựng cả video bằng AI sinh từng shot.
- **Kết nối đúng repo:** kho site có `vid/<slug>.mp4` và `img/poster/<slug>.jpg`. README chỉ tới kho dựng khác dùng `news/build.py` với `stories/<key>.json`, `published.json`, `photos/photos.json`, `videos/web/<slug>.mp4`. Sau duyệt, tích hợp ở **nguồn sinh** đó để bản build kế tiếp không làm mất thay đổi. Thư mục `review/` được cô lập, chưa thêm trang chủ, RSS, sitemap hoặc đăng mạng xã hội.

### Lời đọc đề xuất để thu riêng

- Không mua tòa nhà, vẫn mở được khách sạn bằng cách nào?
- Một cách là thuê tài sản rồi bán đêm phòng. Anh vẫn phải trả tiền thuê, sửa sang và vận hành.
- Giả sử mười phòng, mỗi tháng ba mươi đêm, tối đa ba trăm đêm phòng.
- Sau chi phí biến đổi còn nửa triệu mỗi đêm. Chi phí cố định một trăm lẻ năm triệu. Cần bán hai trăm mười đêm, tức bảy mươi phần trăm, để hòa vốn vận hành.

Lời đọc trên là bản thô; tách hơi và mở rộng cut ra khoảng 31–34 giây khi thu đủ đoạn, hoặc cô đọng lời nếu giữ clip 24 giây. Không tăng tốc giọng để chạy kịp hình.
