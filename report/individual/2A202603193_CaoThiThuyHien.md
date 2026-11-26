# Báo cáo Day 14 — Cao Thị Thúy Hiền — 2A202603193

> Sao chép file này thành `report/individual/<MSSV>_<HoTen>.md` (không dấu), ví dụ `2A20260000_NguyenVanAn.md`.

- Mã học viên dùng với `--student`: `193`
- `seed_tag` trong `frames_A.txt`: `393590736f`

## 1. Dự đoán trước sweep (bước 5b)

Ghi **trước** khi chạy `scripts/pp_sweep.py`, rồi commit và push ngay (lịch sử commit là bằng chứng thời điểm viết). Không sửa phần này sau khi có kết quả.

- Tham số tôi nghĩ giảm công sửa nhiều nhất: `score_thr=0.4, min_points=5`
- Vì sao (nhìn ảnh BEV tập A: box thừa nhiều hay box sót nhiều?): Khi chạy baseline với cấu hình gốc (`score_thr=0.1, min_points=0`), mô hình tạo ra tới 105 box nhưng chỉ có 27 object thật (khớp 25, phải xóa tới 80 box thừa và chỉ thêm 2 box sót). Trên ảnh BEV và camera, phần lớn box thừa là các phát hiện sai (false positives) ở dải phân cách, bụi cây và các cụm điểm thưa bên ngoài lề đường. Việc tăng ngưỡng tin cậy `score_thr` lên 0.4 kết hợp lọc điểm tối thiểu `min_points=5` sẽ loại bỏ phần lớn các box nhiễu này, từ đó giảm đáng kể số lượng thao tác xóa (chiếm 80/86 thao tác sửa ban đầu) mà ít làm tăng box sót đối với các xe ở gần.

## 2. Tập A: sửa tay và tune

| Cấu hình | Xóa | Thêm | Sửa | Chi phí |
|---|---:|---:|---:|---:|
| Gốc | 83 | 2 | 5 | 29.4 |
| `best_config.json` | 15 | 6 | 3 | 12.0 |

- Tham số đã đổi trong `best_config.json`: `score_thr: 0.1 -> 0.5`
- Kết quả leave-one-out (dán các dòng `scripts/pp_sweep.py` in ra):
  ```text
  Leave-one-out (chọn trên các frame còn lại, chấm trên frame bỏ ra):
    s02f27: cấu hình chọn {'score_thr': '0.5', 'min_points': '0'} → 3.7 (tốt nhất có thể 3.6)
    s03f34: cấu hình chọn {'score_thr': '0.5', 'min_points': '0'} → 4.0 (tốt nhất có thể 4.0)
    s05f22: cấu hình chọn {'score_thr': '0.5', 'min_points': '0'} → 4.3 (tốt nhất có thể 4.3)
  ```
- Cấu hình có ổn định trên từng frame không? Vì sao tôi vẫn chọn (hoặc không chọn) nó: Cấu hình rất ổn định. Khi bỏ lần lượt từng frame ra kiểm tra (leave-one-out), cấu hình được chọn trên 2 frame còn lại luôn cố định là `score_thr=0.5, min_points=0`, và chi phí trên frame bỏ ra đạt đúng mức tối ưu ở 2/3 frame (`4.0/4.0` và `4.3/4.3`, frame đầu chỉ chênh `0.1` là `3.7` so với `3.6`), không bị overfit. Do đó tôi chọn cấu hình này cho tập B.

## 3. Trước/sau (bước 8)

![so sánh](../../d14_193/compare/s05f22.jpg)

- `scripts/pp_compare.py` báo giảm 59% công sửa trên tập A (từ chi phí 29.4 xuống 12.0).
- Dự đoán ở mục 1 đúng hay sai? Giải thích bằng số box xóa/thêm/sửa: Dự đoán ở mục 1 đúng về hướng (tăng mạnh ngưỡng `score_thr` để loại bỏ các box thừa/nhiễu). Cụ thể, khi tăng `score_thr` từ 0.1 lên 0.5, số box thừa phải xóa giảm mạnh từ 83 xuống còn 15 box (giảm 68 thao tác xóa, tiết kiệm 20.4 điểm chi phí) và số box cần sửa giảm từ 5 xuống 3. Mặc dù số box bị sót phải thêm tăng từ 2 lên 6 (tăng 4.0 điểm chi phí), tổng chi phí sửa vẫn giảm 59% (từ 29.4 xuống 12.0). Điểm lệch nhẹ so với dự đoán là `score_thr=0.5, min_points=0` cho kết quả tốt hơn `score_thr=0.4, min_points=5` vì ngưỡng tin cậy 0.5 đã tự lọc sạch hầu hết các cụm điểm thưa.

## 4. Tập B

Số đo từ `scripts/pp_prelabel.py --frames d14_193/frames_B.txt --config d14_193/best_config.json --gt d14_193/ref_B.json`:

| Xóa | Thêm | Sửa | Chi phí |
|---:|---:|---:|---:|
| 20 | 7 | 10 | 18.0 |

- Loại box tốn công sửa nhất ở tập B: Các xe cỡ lớn (`Bus`, `Truck`) bị mô hình bỏ sót hoặc nhận diện nhầm thành `Car` nhỏ. Do mô hình huấn luyện trên KITTI không có lớp `Bus`/`Truck` và ngưỡng `score_thr=0.5` lọc khá chặt ở khoảng cách xa, tôi phải vẽ thêm mới từ đầu bằng `Shape` cho 7 đối tượng bị sót (như `Bus` ở `s03f56`, `s04f30`, `s05f46`, tốn nhiều thời gian căn chỉnh đủ 3 mặt cắt Top/Side/Front nhất) và sửa kích thước/đổi lớp cho 10 hộp (như đổi `Car` sang `Truck` ở `s01f03`, đổi sang `Pedestrian` ở `s04f30`, `s04f49`, `s05f04`), bên cạnh việc xóa nhanh 20 hộp nhiễu ở dải phân cách và bụi cây.

## 5. Giới hạn

- Kích thước tập dữ liệu tune quá nhỏ (chỉ 3 frame): Việc tối ưu siêu tham số trên 3 frame của tập A dễ thiếu tính đại diện cho toàn bộ bối cảnh giao thông, dù kiểm tra leave-one-out trên 3 frame này cho kết quả ổn định.
- Domain gap giữa KITTI và VF: Mô hình PointPillars được huấn luyện trên tập KITTI (LiDAR 64 tia góc nhìn phía trước, chỉ có 3 lớp Car, Cyclist, Pedestrian) nên không nhận diện trực tiếp được Truck và Bus trên dữ liệu VF (phải dựa vào luật kích thước hậu xử lý) và dễ bỏ sót người đi bộ hoặc xe hai bánh ở xa.
- Chi phí sửa chữa chỉ là công thức xấp xỉ: Công thức `0.3*xóa + 1.0*thêm + 0.5*sửa` ước lượng công sức theo số lượng box, chưa phản ánh trực tiếp thời gian thao tác thật của người gán nhãn trên CVAT 3D.

## 6. Điểm cộng (Bonus)

### Hướng 2: Chạy PointPillars bên trong CVAT bằng Nuclio Serverless

- Mã nguồn function: [`bonus/pp_193/`](../../bonus/pp_193/) (`function.yaml`, `main.py`, `README.md`) và kết quả đối chiếu chi tiết tại [`d14_193/nuclio_compare.json`](../../d14_193/nuclio_compare.json).
- Đã bật `components/serverless/docker-compose.serverless.yml` cho CVAT Docker, build và deploy function `pp-193` (`STATE = ready` trên mạng `cvat_cvat`), tạo task 3D `D14-193-NUCLIO` (Task ID `25`, 3 frame của tập A) và kích hoạt qua `POST /api/lambda/requests` với `threshold=0.1`.
- Bảng đối chiếu cuboid đọc trực tiếp từ `GET /api/jobs/25/annotations` so với kết quả chạy offline `d14_193/pred_A.json` (cùng nhãn và khoảng cách tâm $\le 0.5\text{ m}$):

| Frame | Box CVAT (`pp-193`) | Box offline (`pred_A.json`) | Trùng tâm $\le 0.5\text{ m}$ | Ghi chú |
|---|---:|---:|---:|---|
| `s02f27` | 26 | 27 | 25 | Lệch 1–2 box sát ngưỡng do lượng tử hóa intensity 8-bit trong PCD |
| `s03f34` | 42 | 42 | 39 | Tổng số box bằng nhau; 3 box biên dao động nhẹ vị trí/điểm tin cậy |
| `s05f22` | 36 | 36 | 35 | Khớp 35/36 box trong bán kính 0.5 m |
| **Tổng** | **104** | **105** | **99** | **95.2% box CVAT khớp tâm $\le 0.5\text{ m}$ với bản offline** |

- Nhận xét: Khi CVAT truyền đám mây điểm sang Nuclio dưới dạng file `.pcd` (`x y z rgb`), giá trị `intensity` gốc đã bị nén log thành mức xám nguyên `40..255` (`vf_common.intensity_gray`). Dù `parse_pcd` trong `main.py` đã áp dụng hàm ngược `expm1` để khôi phục `intensity`, sai số làm tròn số nguyên vẫn làm điểm tự tin (`score`) và tọa độ hộp dao động rất nhỏ quanh ngưỡng `0.1`, dẫn tới tổng số hộp là `104` so với `105` offline (99 hộp trùng tâm trong vòng `0.5 m`).
