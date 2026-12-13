# BẢN84 Studio / Điểm hòa vốn · Bản điện ảnh

Bản thứ hai của tập “Không mua nhà. Vẫn mở khách sạn?”, giữ nguyên ý và số liệu minh họa của bản đầu. Dùng hình học 3D dựng trong Blender, vật liệu Principled, ánh sáng trường quay, ống kính phối cảnh và lấy nét, không lấy hình hoặc âm thanh từ video tham chiếu. Nhạc, tiếng máy và tiếng lướt được tổng hợp cho riêng bản này; chưa thu lời đọc.

| Mốc | Bối cảnh | Cách nối |
| --- | --- | --- |
| 00:00 | Phố tối xanh cobalt, cửa sổ hổ phách và nền đường ướt | Dolly tới tòa nhà, quét khung theo chuyển động và điểm sáng |
| 00:06 | Chìa khóa kim loại trên nền đỏ rượu và hồ sơ thuê | Đầu chìa khóa tròn tạo điểm nhìn cho chuyển cảnh dạng khẩu độ |
| 00:12 | Lịch 30 ngày, ô xanh ngọc nâng theo nhịp | Máy quay đi chếch qua mặt lịch, nối nhanh sang bảng đồng hồ |
| 00:17 | Đồng hồ tím chàm, viền đồng và kim lên 70% | Kim chậm dần ở ngưỡng, giữ khung để đọc số |

Màu đổi theo bối cảnh, nhưng logo BẢN84, chữ kem và vàng thương hiệu được giữ. Các con số và phụ đề được ghép ngoài Blender để kiểm soát dấu tiếng Việt và vùng an toàn khi xem dọc. Dùng ánh sáng và vị trí đạo cụ dẫn mắt qua mỗi cảnh thay vì dùng hiệu ứng mờ dần toàn khung.

## Dựng lại từ gốc kho

Cần Blender 4.3+, FFmpeg có libx264, Python 3.10+, Noto Sans hoặc Be Vietnam Pro. Dùng môi trường ảo và cài `tools/ban84-3d/requirements.txt`. Chuẩn bị thư mục xuất mới cho mỗi thiết lập render, không trộn khung khác độ phân giải hoặc tốc độ.

```sh
cd tools/ban84-3d/cinema
python -m unittest -v verify
blender -b -t 8 -P cinema.py -- --out /tmp/ban84-frames --width 396 \
  --fps 12 --samples 7 --threads 8 --engine cycles --mode animation
python edit.py --frames /tmp/ban84-frames --native-fps 12 --denoise \
  --width 720 --logo ../../../img/icon-512.png \
  --output ../../../review/3d-hoa-von/cinema/cinema.mp4
```

Bản web dọc 720×1280, 30 fps đầu ra, H.264/AAC, faststart. Bản xem thử dùng 12 khung 3D thật/giây và nội suy theo thời gian ở khâu dựng. Khi có máy kết xuất mạnh hơn, có thể render 24/30 khung thật mỗi giây hoặc nâng mẫu/độ phân giải; chỉ cần dùng cùng `--fps` và `--native-fps`. Dùng `--mode stills` để xem 4 bố cục trước; `--mode project` lưu 4 file .blend với keyframe để chỉnh hậu kỳ. Trên máy có bộ khử nhiễu Cycles, nên bật denoise trong project và render chất lượng cao hơn trước khi phát hành tập dài.

Mặc định: 10 phòng × 30 đêm = 300 đêm phòng; chi phí cố định 105 triệu đồng/tháng, phần còn lại mỗi đêm bán được 500.000đ, cần 210 đêm (70%). Số liệu giả định, không phải con số của M Village. Nếu chỉnh dữ liệu trong `../pilot.json`, truyền cùng `--pilot ../pilot.json` cho cả hai lệnh. Cảnh lịch hiện cố định 30 ô. Đọc công thức gốc tại [SBA](https://www.sba.gov/counseling/plan-your-business/break-even-point-calculator/).

Trang mới nằm ở `review/3d-hoa-von/cinema/`, có điều khiển từng cảnh và đường dẫn về bản đầu để so sánh. Trang xem thử có `noindex`, không nối vào RSS, sitemap, homepage, Make/Postiz hoặc quy trình phát hành. Bản xem thử nằm trên nhánh riêng, không phải URL web live. Mở bằng máy chủ tĩnh cục bộ từ gốc kho để xem phụ đề WebVTT và chức năng chọn cảnh.

### Cinema player
Serve the repository root over HTTP and open `review/3d-hoa-von/cinema/`. The player keeps the original 24-second MP4 mounted across all four shots. The editorial rail and palette follow its rendered media time at 5.90, 11.43 and 16.95 seconds (midpoints of the baked cuts); the 70% reveal waits until 19.55. Chapter thumbnails come from the original footage. No duplicate video requests are triggered by the automatic scene changes.

The viewing surface is responsive and keeps the portrait framing. Manual playback, seek, replay, mute and optional Vietnamese sound captions work without external dependencies. Browsers without per-frame callbacks use media events, reduced motion turns off interface transitions, and native video controls remain available without JavaScript.
