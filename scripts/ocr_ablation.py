#!/usr/bin/env python3
"""ddddocr 预处理消融：在 captcha_labeled 上比较 raw / up2x / darkonly 三种输入。"""
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import ddddocr

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
LABELED = ROOT / "captcha_labeled"

ocr = ddddocr.DdddOcr()
lab = sorted(LABELED.glob("*.png"))


def to_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def variant(f: Path, name: str) -> Image.Image:
    img = Image.open(f).convert("RGB")
    if name == "raw":
        return img
    gray = np.asarray(img.convert("L"))
    if name == "darkonly":
        # 字符为深色，干扰线多为彩色/浅色 → 只留暗像素，其余置白
        mask = gray < 110
        gray_img = np.where(mask, gray, 255).astype(np.uint8)
        img2 = Image.fromarray(gray_img)
    else:  # up2x
        img2 = img.convert("L")
    w, h = img2.size
    return img2.resize((w * 2, h * 2), Image.LANCZOS)


for name in ("raw", "up2x", "darkonly"):
    ok = 0
    for f in lab:
        code = f.stem.split("_")[0]
        pred = ocr.classification(to_bytes(variant(f, name))).strip()
        ok += pred.lower() == code.lower()
    print(f"{name:9s}: {ok}/{len(lab)} = {ok/len(lab):.0%}")
