# PointPillars 3D Serverless Function cho CVAT (`pp-193`)

Thư mục này chứa mã nguồn Nuclio serverless function bọc mô hình PointPillars (CPU) chạy trực tiếp bên trong CVAT cho task 3D LiDAR (**Bonus Hướng 2 — Day 14**).

## Cấu trúc file

- `function.yaml`: Cấu hình Nuclio function `pp-193` (`namespace: nuclio`, `runtime: python:3.11`, hỗ trợ `cuboid` với đủ 5 nhãn `Car`, `Truck`, `Bus`, `Cyclist`, `Pedestrian`, `maxRequestBodySize: 33554432`).
- `main.py`:
  - `init_context`: Nạp mô hình PointPillars CPU một lần khi khởi động worker.
  - `parse_pcd`: Giải mã dữ liệu nhị phân `.pcd` (`FIELDS x y z rgb`) từ `body["image"]` (base64) và khôi phục xấp xỉ `intensity` bằng hàm ngược của `vf_common.intensity_gray`.
  - `handler`: Chạy `Detector.detect(points)` theo `threshold` truyền từ API và trả về mảng cuboid 16 tham số chuẩn CVAT 3D.

## Cách chuẩn bị thư mục build & deploy

Từ gốc repo (sau khi đã chạy `python scripts/setup_pp.py` và bật CVAT kèm `components/serverless/docker-compose.serverless.yml`):

```powershell
# 1. Chuẩn bị build context (gồm function.yaml, main.py, vf_pp/ và third_party/PointPillars/)
New-Item -ItemType Directory -Force out\nuclio_build\pp_193 | Out-Null
Copy-Item bonus\pp_193\function.yaml, bonus\pp_193\main.py out\nuclio_build\pp_193\
Copy-Item -Recurse -Force vf_pp out\nuclio_build\pp_193\vf_pp
New-Item -ItemType Directory -Force out\nuclio_build\pp_193\third_party\PointPillars | Out-Null
Copy-Item -Recurse -Force third_party\PointPillars\pointpillars out\nuclio_build\pp_193\third_party\PointPillars\pointpillars
Copy-Item -Recurse -Force third_party\PointPillars\pretrained out\nuclio_build\pp_193\third_party\PointPillars\pretrained

# 2. Deploy bằng nuctl vào mạng cvat_cvat
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v "${PWD}/out:/out" docker:cli sh /out/deploy_nuclio.sh
```

## Gọi auto-annotation cho Task 3D qua REST API

```bash
curl -u <user>:<pass> -H "Content-Type: application/json" \
  -X POST http://localhost:8080/api/lambda/requests \
  -d '{"function": "pp-193", "task": 25, "threshold": 0.1, "cleanup": true}'
```
