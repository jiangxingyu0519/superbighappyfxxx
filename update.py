# -*- coding: utf-8 -*-
"""抓取最新期号 -> 生成 data.json（与电脑端 dlt_picker.pyw 完全相同的纯随机推荐算法）"""
import json
import os
import random
import re
import html as htmllib
import urllib.request
from datetime import datetime, timezone, timedelta

URL = ("https://datachart.500.com/dlt/history/newinc/history.php"
       "?limit=10000&sort=0")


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
        records.append({"issue": cells[0], "date": cells[14]})
    records.sort(key=lambda r: int(r["issue"]))
    return records


def next_issue(issue, date):
    y, n = int(issue[:2]), int(issue[2:])
    if n >= 150 and date[5:7] == "12":
        return f"{(y + 1) % 100:02d}001"
    return f"{y:02d}{n + 1:03d}"


def front_for(issue):
    rng = random.Random(f"dlt-pure-front-{issue}")
    return sorted(rng.sample(range(1, 36), 6))


def back_for(issue):
    rng = random.Random(f"dlt-pure-back-{issue}")
    return sorted(rng.sample(range(1, 13), 2))


def main():
    req = urllib.request.Request(URL, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    records = parse_history(raw.decode("gb18030", errors="replace"))
    if not records:
        raise SystemExit("无数据，取消更新")
    latest = records[-1]
    nxt = next_issue(latest["issue"], latest["date"])
    data = {
        "target_issue": nxt,
        "latest_issue": latest["issue"],
        "latest_date": latest["date"],
        "front": front_for(nxt),
        "back": back_for(nxt),
        "updated_at": datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"),
    }
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    main()
