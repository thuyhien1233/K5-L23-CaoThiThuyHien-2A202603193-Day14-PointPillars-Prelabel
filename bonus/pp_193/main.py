"""Nuclio serverless handler running PointPillars 3D detector inside CVAT (Day 14 Bonus)."""

from __future__ import annotations

import base64
import json
import math
from dataclasses import replace

import numpy as np

from vf_pp.core import VF_NAMES, Config, Detector


def parse_pcd(pcd_bytes: bytes) -> np.ndarray:
    """Decode binary PCD (FIELDS x y z rgb) from CVAT 3D and invert intensity_gray -> (N, 4) float32."""
    marker = b"\nDATA binary\n"
    idx = pcd_bytes.find(marker)
    if idx < 0:
        marker_crlf = b"\r\nDATA binary\r\n"
        idx = pcd_bytes.find(marker_crlf)
        if idx < 0:
            raise ValueError("Unsupported PCD format: binary DATA section not found")
        body = pcd_bytes[idx + len(marker_crlf):]
    else:
        body = pcd_bytes[idx + len(marker):]

    n_pts = len(body) // 16
    dtype = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("rgb", "<u4")])
    rec = np.frombuffer(body, dtype=dtype, count=n_pts)

    # Invert vf_common.intensity_gray:
    # g = 40 (when inten <= 0) else int(40 + 215 * min(1.0, log1p(inten) / log1p(50.0)))
    g = (rec["rgb"] & 0xFF).astype(np.float32)
    u = np.clip((g - 40.0) / 215.0, 0.0, 1.0)
    inten = np.where(g <= 40.0, 0.0, np.expm1(u * math.log1p(50.0))).astype(np.float32)

    return np.column_stack([rec["x"], rec["y"], rec["z"], inten]).astype(np.float32, copy=False)


def box_to_cvat_cuboid(box: dict) -> dict:
    """Format a VF box dict into CVAT's 16-number 3D cuboid annotation payload."""
    label_name = VF_NAMES.get(box["label"], str(box["label"]))
    points = [
        float(box["x"]),
        float(box["y"]),
        float(box["z"]),
        0.0,
        0.0,
        float(box["yaw"]),
        float(box["length"]),
        float(box["width"]),
        float(box["height"]),
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
    ]
    return {
        "type": "cuboid",
        "label": label_name,
        "confidence": f"{float(box.get('score', 0.0)):.4f}",
        "points": points,
    }


def init_context(context):
    context.logger.info("Loading PointPillars CPU detector...")
    context.user_data.base_cfg = Config()
    context.user_data.detector = Detector(context.user_data.base_cfg, device="cpu")
    context.logger.info("PointPillars detector ready.")


def handler(context, event):
    body = event.body if isinstance(event.body, dict) else json.loads(event.body.decode("utf-8") if isinstance(event.body, (bytes, bytearray)) else event.body)
    threshold = float(body.get("threshold", 0.1))

    cfg = replace(context.user_data.base_cfg, score_thr=threshold)
    context.user_data.detector.set_config(cfg)

    pcd_bytes = base64.b64decode(body["image"])
    points = parse_pcd(pcd_bytes)
    boxes = context.user_data.detector.detect(points)
    results = [box_to_cvat_cuboid(b) for b in boxes]

    return context.Response(
        body=json.dumps(results),
        headers={},
        content_type="application/json",
        status_code=200,
    )
