#!/usr/bin/env python3
"""fetch_prices.parse_kakaku のフィクスチャテスト（ネットワーク不要）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_prices import parse_kakaku

SAMPLE = """
dummy,prdaprc:78856,mkrname:'Sandisk',shpbid:63136,shpkey:2553,shpname:'ShopB'
dummy,prdaprc:78856,mkrname:'Sandisk',shpbid:59980,shpkey:2552,shpname:'ShopA[kaago]'
dummy,prdaprc:78856,mkrname:'Sandisk',shpbid:72800,shpkey:2930,shpname:'ShopC'
"""

price, shop = parse_kakaku(SAMPLE)
assert price == 59980, price
assert shop == "ShopA[kaago]", shop

price2, _ = parse_kakaku("<html>最安価格(税込)：¥83,800</html>")
assert price2 == 83800, price2

price3, shop3 = parse_kakaku("<html>no price here</html>")
assert price3 is None and shop3 is None

print("PASS: parse_kakaku fixture tests")
