# -*- coding: utf-8 -*-
"""重建 evidence/oracle.txt：独立复算摘要 + 关键边界 + 45 条看点（rubric Q 家族对照）。

用法（包根）：python tests/dump_oracle.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oracle import Oracle  # noqa: E402


def main():
    o = Oracle()
    header = [
        "九镇体检 · 2026 青梧地区宜居指数报告 —— evidence/oracle.txt",
        "由 tests/dump_oracle.py 生成；tests/oracle.py 只读 input/data/ 的 108 个原始读数，整数定点（半入）复算。",
        "复跑：python tests/dump_oracle.py ｜ 校验：python -m pytest -q tests/test_story.py -k oracle",
        "",
    ]
    body = o.summary()
    out = "\n".join(header) + body
    target = ROOT / "evidence" / "oracle.txt"
    target.write_bytes(out.encode("utf-8"))
    print(f"[ok] 写入 evidence/oracle.txt（{len(out.encode('utf-8'))} 字节，{out.count(chr(10))} 行）")


if __name__ == "__main__":
    main()
