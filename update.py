# -*- coding: utf-8 -*-
"""抓取最新开奖 -> 生成 data.json（与电脑端 dlt_picker.pyw 完全相同的推荐算法）"""
import json
import random
import re
import html as htmllib
import urllib.request
from datetime import datetime, timezone, timedelta

URL = ("https://datachart.500.com/dlt/history/newinc/history.php"
       "?limit=10000&sort=0")
GAP = 64  # 后区取自 64 期前


def parse_history(text):
    records = []
    for block in re.findall(r'<tr class="t_tr1">(.*?)</tr>', text, re.S):
        block = re.sub(r"<!--.*?-->", "", block, flags=re.S)
        cells = re.findall(r"<td[^>]*>(.*?)</td>", block, re.S)
        cells = [htmllib.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in cells]
        if len(cells) != 15 or not re.fullmatch(r"\d{5}", cells[0]):
            continue
        back = cells[6:8]
        if not all(re.fullmatch(r"\d{1,2}", n) for n in back):
            continue
        back = sorted(map(int, back))
        if not all(1 <= n <= 12 for n in back) or len(set(back)) != 2:
            continue
        records.append({"issue": cells[0], "date": cells[14], "back": back})
    records.sort(key=lambda r: int(r["issue"]))
    return records


def next_issue(issue, date):
    y, n = int(issue[:2]), int(issue[2:])
    if n >= 150 and date[5:7] == "12":
        return f"{(y + 1) % 100:02d}001"
    return f"{y:02d}{n + 1:03d}"


def front_for(issue):
    rng = random.Random(f"dlt-front-{issue}")
    return sorted(rng.sample(range(1, 36), 6))


def main():
    req = urllib.request.Request(URL, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    records = parse_history(raw.decode("gb18030", errors="replace"))
    if len(records) < GAP + 1:
        raise SystemExit("数据不足，取消更新")
    latest, src = records[-1], records[-1 - GAP]
    nxt = next_issue(latest["issue"], latest["date"])
    data = {
        "target_issue": nxt,
        "latest_issue": latest["issue"],
        "latest_date": latest["date"],
        "front": front_for(nxt),
        "back": src["back"],
        "back_src_issue": src["issue"],
        "back_src_date": src["date"],
        "updated_at": datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"),
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    main()
