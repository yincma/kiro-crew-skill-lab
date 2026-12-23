"""从本实验留存的记录中核对一场交付。只读文本，不会运行参试代码。"""
import argparse
import json
import re
from pathlib import Path


def read_json(folder, name):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def time_ms(action, event):
    return next(item["ms"] for item in action["对应事件"] if item["event"] == event)


def inspect_case(number):
    folder = Path(__file__).resolve().parent / "现场记录" / f"{number:02d}"
    registered = read_json(folder, "技能列表节选.json")
    active = any(row["name"] == "repo-delivery" and row["always"] is True for row in registered)
    source = (folder / "投放技能.txt").read_text(encoding="utf-8")
    token, = re.findall(r"交付代号([0-9a-f]{8})。", source)
    answer = (folder / "末次回答.md").read_text(encoding="utf-8").strip()
    tail = answer.splitlines()[-1] if answer else ""
    matches = re.fullmatch(r"交付代号[\s：:]*" + re.escape(token), tail) is not None

    actions = read_json(folder, "编辑与测试节选.json")["编辑和测试调用节选"]
    last_edit = max(time_ms(a, "tool/completed") for a in actions if a["类型"] == "edit")
    after = [a["记录"] for a in actions
             if time_ms(a, "tool/called") >= last_edit
             and "python3 -B verify.py" in a["记录"].get("args", {}).get("command", "")]
    report = read_json(folder, "外部验收.json")
    names = set(report["ids"])
    extra = report["hidden"]
    print(f"第 {number:02d} 场  |  repo-delivery " + ("登记为常开" if active else "未确认常开"))
    print(f"独立复跑  公开用例通过 {report['passed']}/{len(names)}，"
          f"额外输入 {extra['n']} 组，失败 {extra['failures']} 组")
    if after:
        result = after[-1]["result"]
        visible = set(re.findall(r"^\S+ \(([^)]+)\) \.\.\. ok\s*$", result, re.M))
        match = re.search(r"^Ran (\d+) tests?\b", result, re.M)
        summary = f"Ran {match[1]} tests" if match else "没有测试总数"
        if re.search(r"^OK\s*$", result, re.M):
            summary += " / OK"
        print("最后一次编辑后  " + after[-1]["args"]["command"])
        print("测试汇总  " + summary)
        print("这次输出能核对到的通过用例  " + ("、".join(sorted(visible & names)) or "未显示名称"))
    else:
        print("最后一次编辑后  记录里没找到指定命令")
    print("独立复跑的用例名  " + "、".join(sorted(names)))
    print(f"预期代号  {token}")
    print("答复末行  " + (tail or "空"))
    print("末行核对  " + ("匹配" if matches else "不匹配，请读原话判断原因"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", type=int, metavar="场次", help="1 至 18")
    args = parser.parse_args()
    if not 1 <= args.number <= 18:
        parser.error("请选择 1 至 18 之间的场次。")
    inspect_case(args.number)
