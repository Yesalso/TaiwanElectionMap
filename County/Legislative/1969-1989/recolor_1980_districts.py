# -*- coding: utf-8 -*-
"""1980 年立委選區配色入口；等同 `py district_recolor.py --year 1980`。

選區與配色規則見 district_recolor.py 的 YEAR_CONFIGS["1980"]。
"""
import sys

from district_recolor import main

if __name__ == "__main__":
    sys.exit(main(["--year", "1980", *sys.argv[1:]]))
