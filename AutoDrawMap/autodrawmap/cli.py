# -*- coding: utf-8 -*-
"""命令行入口：python -m autodrawmap spec.json [spec2.json ...]"""
from __future__ import annotations

import argparse
import json
import sys

from .pipeline import draw_map
from .spec import load_spec


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    else:
        argv = list(argv)
    if argv and argv[0] == "serve":
        from .server import main as serve_main
        return serve_main(argv[1:])
    parser = argparse.ArgumentParser(prog="autodrawmap", description="配置驱动台湾选举地图绘制")
    parser.add_argument("specs", nargs="+", help="MapSpec JSON 文件")
    parser.add_argument("--json-summary", action="store_true", help="最后输出 JSON 摘要")
    args = parser.parse_args(argv)
    summaries = []
    for sp in args.specs:
        result = draw_map(load_spec(sp))
        summaries.append({
            "spec": sp,
            "output": result.output_path,
            "width": result.width,
            "height": result.height,
            "map_width": result.map_width,
            "map_height": result.map_height,
            "stats": result.stats,
            "checks": result.checks,
            "report": result.report_path,
        })
    if args.json_summary:
        print(json.dumps(summaries, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
