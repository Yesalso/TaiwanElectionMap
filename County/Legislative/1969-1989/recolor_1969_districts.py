# -*- coding: utf-8 -*-
"""1969 年立委選區配色入口；等同 `py district_recolor.py --year 1969`。

選區與配色規則見 district_recolor.py 的 YEAR_CONFIGS["1969"]。
"""
import sys

from district_recolor import main

if __name__ == "__main__":
    sys.exit(main(["--year", "1969", *sys.argv[1:]]))
