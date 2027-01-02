# -*- coding: utf-8 -*-
"""抓取最新期号 -> 生成 data.json（与电脑端 dlt_picker.pyw 完全相同的算法）
含：纯随机推荐号 + 模拟购彩账本（从27001期起每期12元）
"""
import json
import os
import itertools
import random
import re
import html as htmllib
import urllib.request
from collections import Counter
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
        back = sorted(map(int, back))
        if not all(1 <= n <= 12 for n in back) or len(set(back)) != 2:
            continue

        def num(s):
            s = s.replace(",", "")
            return int(s) if s.isdigit() else None

        records.append({"issue": cells[0], "date": cells[14], "back": back,
                        "front": sorted(map(int, cells[1:6])),
                        "first_prize": num(cells[10]), "second_prize": num(cells[12]),
                        "pool": num(cells[13])})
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


# ================= 模拟购彩账本（与电脑端算法完全一致） =================
START_ISSUE = "27001"
COST_PER_ISSUE = 12
LEVEL_NAMES = ["", "一等奖", "二等奖", "三等奖", "四等奖", "五等奖", "六等奖", "七等奖"]


def fixed_prizes(pool_before):
    if pool_before is not None and pool_before >= 800_000_000:
        return {3: 6666, 4: 380, 5: 200, 6: 18, 7: 7}
    return {3: 5000, 4: 300, 5: 150, 6: 15, 7: 5}


def ticket_level(fh, bh):
    if fh == 5 and bh == 2:
        return 1
    if fh == 5 and bh == 1:
        return 2
    if fh == 5 or (fh == 4 and bh == 2):
        return 3
    if fh == 4 and bh == 1:
        return 4
    if fh == 4 or (fh == 3 and bh == 2):
        return 5
    if (fh == 3 and bh == 1) or (fh == 2 and bh == 2):
        return 6
    if (fh == 3 and bh == 0) or (fh == 2 and bh == 1) or bh == 2:
        return 7
    return 0


def eval_bet(front6, back2, draw, pool_before):
    fixed = fixed_prizes(pool_before)
    levels = Counter()
    total = 0
    note = ""
    for pick in itertools.combinations(front6, 5):
        fh = len(set(pick) & set(draw["front"]))
        bh = len(set(back2) & set(draw["back"]))
        lv = ticket_level(fh, bh)
        if not lv:
            continue
        levels[lv] += 1
        if lv == 1:
            total += draw.get("first_prize") or 0
            if not draw.get("first_prize"):
                note = "一等奖单注奖金数据未公布，暂计0，公布后自动更正"
        elif lv == 2:
            total += draw.get("second_prize") or 0
            if not draw.get("second_prize"):
                note = "二等奖单注奖金数据未公布，暂计0，公布后自动更正"
        else:
            total += fixed[lv]
    return total, levels, note


def build_ledger(records):
    rows, tc, tp = [], 0, 0
    for i, r in enumerate(records):
        if int(r["issue"]) < int(START_ISSUE):
            continue
        front, back = front_for(r["issue"]), back_for(r["issue"])
        pool = None
        for j in range(i - 1, -1, -1):
            if records[j].get("pool"):
                pool = records[j]["pool"]
                break
        prize, levels, note = eval_bet(front, back, r, pool)
        tc += COST_PER_ISSUE
        tp += prize
        rows.append({"issue": r["issue"], "date": r["date"],
                     "front": front, "back": back, "cost": COST_PER_ISSUE,
                     "prize": prize,
                     "desc": "、".join(f"{LEVEL_NAMES[k]}×{v}" for k, v in sorted(levels.items())) or "未中奖",
                     "boosted": pool is not None and pool >= 800_000_000,
                     "note": note,
                     "cum_cost": tc, "cum_prize": tp})
    return {"start_issue": START_ISSUE, "settled": len(rows),
            "total_cost": tc, "total_prize": tp, "net": tp - tc, "rows": rows}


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
        "ledger": build_ledger(records),
        "updated_at": datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"),
    }
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in data.items() if k != "ledger"}, ensure_ascii=False))
    print("账本:", {k: v for k, v in data["ledger"].items() if k != "rows"})


if __name__ == "__main__":
    main()
