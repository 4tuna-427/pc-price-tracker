#!/usr/bin/env python3
"""価格.comの商品ページから最安値を取得し、docs/data/prices.json に蓄積する。

- 標準ライブラリのみ（GitHub Actions の素の Python で動く）
- 価格.com 商品ページ（Shift_JIS）内の店舗データ `shpbid:<価格>,...shpname:'<店名>'` を解析し、
  最小の shpbid を最安値とする。取れない場合は表示価格テキストへのフォールバックを試す。
- 1製品の失敗で全体を止めない。全製品失敗のときだけ exit 1。
- 同日データは上書き（1日1点）。履歴は prices.json に同梱し、git が永続化層になる。
"""
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "products.json"
DATA = ROOT / "docs" / "data" / "prices.json"
JST = timezone(timedelta(hours=9))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

BID_RE = re.compile(r"shpbid:(\d{3,9}),shpkey:\d+,shpname:'([^']*)'")
FALLBACK_RE = re.compile(r"最安価格\(税込\)：\s*[¥￥]([0-9,]+)")
HISTORY_RE = re.compile(
    r'<td class="date">(\d{4})年(\d{1,2})月(\d{1,2})日\s*</td>\s*'
    r'<td class="price"><strong>&yen;([0-9,]+)</strong></td>')


def parse_price_history(html: str):
    """価格推移ページの「日別の価格変動」（直近30日）-> [{date, price}]（日付昇順）。"""
    rows = {}
    for y, m, d, price in HISTORY_RE.findall(html):
        date = f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
        rows[date] = int(price.replace(",", ""))
    return [{"date": d, "price": rows[d]} for d in sorted(rows)]


def parse_kakaku(html: str):
    """(最安値, 店名) を返す。取れなければ (None, None)。"""
    bids = [(int(price), shop) for price, shop in BID_RE.findall(html)]
    if bids:
        return min(bids)
    m = FALLBACK_RE.search(html)
    if m:
        return int(m.group(1).replace(",", "")), None
    return None, None


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as res:
        raw = res.read()
    return raw.decode("shift_jis", errors="ignore")


def fetch(kakaku_id: str):
    url = f"https://kakaku.com/item/{kakaku_id}/"
    price, shop = parse_kakaku(_get(url))
    if price is None:
        raise ValueError("price not found in page")
    return price, shop, url


def fetch_history(kakaku_id: str):
    """価格推移ページから過去の日別最安値を取得する。失敗時は空リスト（任意処理）。"""
    try:
        return parse_price_history(_get(f"https://kakaku.com/item/{kakaku_id}/pricehistory/"))
    except Exception as e:
        print(f"WARN history {kakaku_id}: {e}")
        return []


def main() -> int:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    if DATA.exists():
        data = json.loads(DATA.read_text(encoding="utf-8"))
    else:
        data = {"products": []}
    by_id = {p["id"]: p for p in data.get("products", [])}
    today = datetime.now(JST).strftime("%Y-%m-%d")
    now_iso = datetime.now(JST).isoformat(timespec="seconds")

    ok, failed = 0, []
    for prod in config["products"]:
        entry = by_id.get(prod["id"])
        if entry is None:
            entry = {"id": prod["id"], "history": []}
            by_id[prod["id"]] = entry
        # メタ情報は config を正として毎回同期する
        for key in ("category", "name", "model", "spec", "note", "kakaku_id", "target_price"):
            entry[key] = prod.get(key)
        entry["url"] = f"https://kakaku.com/item/{prod['kakaku_id']}/"
        try:
            price, shop, _ = fetch(prod["kakaku_id"])
        except Exception as e:  # 製品単位で隔離する
            print(f"WARN {prod['id']}: fetch failed: {e}")
            failed.append(prod["id"])
            time.sleep(3)
            continue
        # 過去履歴のバックフィル（価格.comの価格推移ページ、直近30日分）。
        # 自前の日次取得（既存エントリと当日分）を正とし、欠けた日付だけを補う。
        merged = {}
        for h in fetch_history(prod["kakaku_id"]):
            merged[h["date"]] = {"date": h["date"], "price": h["price"],
                                 "shop": None, "backfilled": True}
        for h in entry["history"]:
            if h["date"] != today:
                merged[h["date"]] = h
        merged[today] = {"date": today, "price": price, "shop": shop}
        hist = [merged[d] for d in sorted(merged)]
        entry["history"] = hist
        entry["latest"] = {"date": today, "price": price, "shop": shop}
        prices = [h["price"] for h in hist]
        entry["min_price"] = min(prices)
        entry["max_price"] = max(prices)
        target = prod.get("target_price")
        hit = target is not None and price <= target
        entry["target_hit"] = hit
        print(f"OK   {prod['id']}: ¥{price:,} ({shop or '店名不明'})"
              + (f"  ** TARGET HIT (目標 ¥{target:,}) **" if hit else ""))
        ok += 1
        time.sleep(3)  # 価格.comへの負荷配慮

    data["products"] = [by_id[p["id"]] for p in config["products"] if p["id"] in by_id]
    data["updated_at"] = now_iso
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {ok} ok, {len(failed)} failed -> {DATA.relative_to(ROOT)}")
    return 0 if ok > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
