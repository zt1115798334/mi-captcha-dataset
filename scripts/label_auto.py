#!/usr/bin/env python3
"""小米验证码自动识别打标（ddddocr）。

用法：
  python scripts/label_auto.py --dry-run   # 只识别，输出 predictions.json，不动文件
  python scripts/label_auto.py            # 识别 + 移入 captcha_labeled/{标签}_{ts}.png
  python scripts/label_auto.py --review   # 生成 review.md 复核清单

质量说明：ddddocr 在已标注验证集上整码准确率约 32%（大小写不敏感），
自动打标结果请结合 review.md 人工抽查修正。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import ddddocr

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "captcha_raw"
LABELED = ROOT / "captcha_labeled"
PRED = ROOT / "predictions.json"
REVIEW = ROOT / "review.md"
LABEL_RE = re.compile(r"^[0-9A-Za-z]{3,6}$")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="只识别不动文件")
    ap.add_argument("--review", action="store_true", help="从 predictions.json 生成人工复核清单（不重复识别）")
    a = ap.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    ocr = ddddocr.DdddOcr()
    pending = sorted(RAW.glob("captcha_*.png"))
    print(f"待识别 {len(pending)} 张")

    if a.review:
        # 只从已有 predictions.json 生成清单，不重复识别
        if not PRED.is_file():
            print("没有 predictions.json，先跑一次识别")
            return
        results = json.loads(PRED.read_text(encoding="utf-8"))
    else:
        results, moved = [], 0
        for i, f in enumerate(pending, 1):
            pred = ocr.classification(f.read_bytes()).strip()
            valid = bool(LABEL_RE.match(pred))
            results.append({"file": f.name, "label": pred, "valid": valid})
            print(f"[{i}/{len(pending)}] {f.name} → {pred}")
            if not a.dry_run and valid:
                ts = int(time.time() * 1000)
                f.rename(LABELED / f"{pred}_{ts}.png")
                moved += 1
        PRED.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    invalid = [r for r in results if not r["valid"]]
    if not a.dry_run and not a.review:
        print(f"\n完成：{moved} 张移入 {LABELED}")
    print(f"预测 {len(results)} 条 → {PRED.name}；格式异常 {len(invalid)} 条")

    if a.review:
        lines = ["# captcha_raw 自动打标复核清单\n",
                 f"共 {len(results)} 条，其中格式异常 {len(invalid)} 条（无标签或长度越界）。\n",
                 "格式：`文件名 | 预测标签`。请人工核对后修正 captcha_labeled/ 中的文件名。\n"]
        for r in results:
            flag = "⚠️ " if not r["valid"] else ""
            lines.append(f"- {flag}`{r['file']}` | `{r['label']}`")
        REVIEW.write_text("\n".join(lines), encoding="utf-8")
        print(f"复核清单 → {REVIEW}")


if __name__ == "__main__":
    main()
