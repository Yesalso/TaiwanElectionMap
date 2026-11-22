# -*- coding: utf-8 -*-
"""1972 年立委選區配色入口；等同 `py district_recolor.py --year 1972`。

選區與配色規則見 district_recolor.py 的 YEAR_CONFIGS["1972"]。
"""
import sys

from district_recolor import main

if __name__ == "__main__":
    sys.exit(main(["--year", "1972", *sys.argv[1:]]))
