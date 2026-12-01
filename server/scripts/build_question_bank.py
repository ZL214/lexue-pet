"""生成二年级数学校本题库（原创变式），输出 CSV/JSON 到 data/question_bank/。

运行：cd server && uv run python scripts/build_question_bank.py
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "question_bank"
OUT_DIR.mkdir(parents=True, exist_ok=True)

questions: list[dict] = []
stems: set[str] = set()


def add(
    knowledge_point_code: str,
    question_type: str,
    difficulty: int,
    stem: str,
    standard_answer: str,
    explanation: str,
    options: dict[str, str] | None = None,
    tutoring_only: int = 0,
) -> None:
    stem = " ".join(stem.split())
    if stem in stems:
        raise ValueError(f"重复题干：{stem}")
    stems.add(stem)
    questions.append(
        {
            "knowledge_point_code": knowledge_point_code,
            "question_type": question_type,
            "difficulty": difficulty,
            "stem": stem,
            "options": options or {},
            "standard_answer": standard_answer,
            "explanation": explanation,
            "tutoring_only": 1 if tutoring_only else 0,
        }
    )


def explain_add(a: int, b: int) -> str:
    unit = a % 10 + b % 10
    if unit >= 10:
        return (
            f"个位 {a % 10} + {b % 10} = {unit}，写 {unit % 10} 向十位进 1；"
            f"十位 {a // 10} + {b // 10} + 1 = {a // 10 + b // 10 + 1}，所以是 {a + b}。"
        )
    return (
        f"个位 {a % 10} + {b % 10} = {unit}；"
        f"十位 {a // 10} + {b // 10} = {a // 10 + b // 10}，所以是 {a + b}。"
    )


def explain_sub(a: int, b: int) -> str:
    if a % 10 < b % 10:
        return (
            f"个位 {a % 10} 不够减 {b % 10}，向十位借 1 当 10："
            f"{a % 10 + 10} − {b % 10} = {a % 10 + 10 - b % 10}；"
            f"十位 {a // 10 - 1} − {b // 10} = {(a // 10 - 1) - b // 10}，所以是 {a - b}。"
        )
    return (
        f"个位 {a % 10} − {b % 10} = {a % 10 - b % 10}；"
        f"十位 {a // 10} − {b // 10} = {a // 10 - b // 10}，所以是 {a - b}。"
    )


# ============================================================
# add100：100 以内加减（25）
# ============================================================
for a, b in [(36, 27), (58, 24), (45, 38), (67, 19), (29, 46)]:
    add("add100", "oral", 2, f"{a} + {b} = ?", str(a + b), explain_add(a, b))
for a, b in [(84, 37), (92, 58), (71, 26), (63, 47), (80, 36)]:
    add("add100", "oral", 2, f"{a} − {b} = ?", str(a - b), explain_sub(a, b))

add(
    "add100", "choice", 2,
    "下面哪个算式的结果是 70？",
    "A",
    "35 + 35 = 70；45 + 20 = 65；80 − 5 = 75；28 + 32 = 60。",
    {"A": "35 + 35", "B": "45 + 20", "C": "80 − 5", "D": "28 + 32"},
)
add(
    "add100", "choice", 3,
    "下面哪个算式的结果最小？",
    "D",
    "46 + 25 = 71；90 − 18 = 72；38 + 24 = 62；70 − 9 = 61，所以 70 − 9 最小。",
    {"A": "46 + 25", "B": "90 − 18", "C": "38 + 24", "D": "70 − 9"},
)
add(
    "add100", "choice", 2,
    "小明有 54 张卡片，又得到 27 张，现在有多少张？正确算式是（ ）。",
    "A",
    "求现在一共有多少张，用加法：54 + 27。",
    {"A": "54 + 27", "B": "54 − 27", "C": "27 − 54", "D": "54 + 72"},
)
add(
    "add100", "choice", 2,
    "76 − 38 的结果是（ ）。",
    "A",
    "76 − 38：个位 6 不够减 8，借 1 得 16 − 8 = 8；十位 7 − 1 − 3 = 3，所以是 38。",
    {"A": "38", "B": "48", "C": "34", "D": "42"},
)
add(
    "add100", "choice", 3,
    "下面哪个算式计算时需要向十位借 1？",
    "B",
    "63 − 28 的个位 3 不够减 8，需要向十位借 1；其他算式的个位都够减。",
    {"A": "45 − 12", "B": "63 − 28", "C": "58 − 30", "D": "79 − 45"},
)
add(
    "add100", "choice", 2,
    "一个数加上 26 得 60，这个数是（ ）。",
    "A",
    "求这个数用减法：60 − 26 = 34。",
    {"A": "34", "B": "36", "C": "86", "D": "44"},
)

for stem, answer, explanation in [
    ("48 + 35 = 83", "true", "48 + 35 = 83，正确。"),
    ("72 − 26 = 46", "true", "72 − 26：个位 12 − 6 = 6，十位 6 − 2 = 4，得 46，正确。"),
    ("54 + 29 = 73", "false", "54 + 29 = 83，不是 73。"),
    ("90 − 45 = 55", "false", "90 − 45 = 45，不是 55。"),
]:
    add("add100", "judge", 1 if answer == "true" else 2, stem, answer, explanation)

for a, b in [(73, 48), (37, 56), (91, 65)]:
    stem = f"竖式计算：{a} − {b} = ?" if a > b else f"竖式计算：{a} + {b} = ?"
    answer = a - b if a > b else a + b
    explanation = explain_sub(a, b) if a > b else explain_add(a, b)
    add("add100", "vertical", 3 if a > b else 2, stem, str(answer), explanation)

add(
    "add100", "application", 2,
    "书架上有 48 本书，又放上 27 本，现在一共有多少本？",
    "75",
    "求一共多少本，用加法：48 + 27 = 75（本）。",
    tutoring_only=1,
)
add(
    "add100", "application", 2,
    "停车场原来有 72 辆车，开走了 38 辆，还剩多少辆？",
    "34",
    "求还剩多少辆，用减法：72 − 38 = 34（辆）。",
    tutoring_only=1,
)

# ============================================================
# mul：表内乘除（25）
# ============================================================
for a, b in [(4, 9), (7, 6), (8, 8), (9, 5), (3, 7)]:
    add(
        "mul", "oral", 1,
        f"{a} × {b} = ?",
        str(a * b),
        f"想乘法口诀：{a} 乘 {b} 得 {a * b}。",
    )
for b, answer in [(7, 8), (9, 7), (6, 7), (4, 8), (3, 9)]:
    a = b * answer
    add(
        "mul", "oral", 2,
        f"{a} ÷ {b} = ?",
        str(answer),
        f"想乘法：{b} × {answer} = {a}，所以 {a} ÷ {b} = {answer}。",
    )

add(
    "mul", "choice", 1,
    "6 × 8 的结果是（ ）。",
    "B",
    "六八四十八，所以 6 × 8 = 48。",
    {"A": "42", "B": "48", "C": "54", "D": "36"},
)
add(
    "mul", "choice", 2,
    "下面哪道题的得数是 7？",
    "B",
    "2 × 4 = 8；21 ÷ 3 = 7；3 × 2 = 6；16 ÷ 4 = 4。",
    {"A": "2 × 4", "B": "21 ÷ 3", "C": "3 × 2", "D": "16 ÷ 4"},
)
add(
    "mul", "choice", 2,
    "一盒彩笔有 8 支，5 盒一共有多少支？正确算式是（ ）。",
    "B",
    "求 5 个 8 是多少，用乘法：8 × 5。",
    {"A": "8 + 5", "B": "8 × 5", "C": "8 ÷ 5", "D": "5 − 8"},
)
add(
    "mul", "choice", 2,
    "36 ÷ 4 的结果是（ ）。",
    "D",
    "想乘法：4 × 9 = 36，所以 36 ÷ 4 = 9。",
    {"A": "6", "B": "7", "C": "8", "D": "9"},
)
add(
    "mul", "choice", 1,
    "下面哪句口诀可以用来算 7 × 8？",
    "A",
    "七八五十六，所以 7 × 8 = 56。",
    {"A": "七八五十六", "B": "六八四十八", "C": "七九六十三", "D": "五八四十"},
)
add(
    "mul", "choice", 2,
    "把 42 个苹果平均放进 6 个盘子，每盘放几个？正确算式是（ ）。",
    "C",
    "平均分用除法：42 ÷ 6。",
    {"A": "42 + 6", "B": "42 − 6", "C": "42 ÷ 6", "D": "42 × 6"},
)

for stem, answer, explanation in [
    ("7 × 9 = 63", "true", "七九六十三，正确。"),
    ("48 ÷ 6 = 7", "false", "六八四十八，48 ÷ 6 = 8，不是 7。"),
    ("4 × 9 = 36", "true", "四九三十六，正确。"),
    ("54 ÷ 9 = 6", "true", "六九五十四，所以 54 ÷ 9 = 6。"),
]:
    add("mul", "judge", 1 if answer == "true" else 2, stem, answer, explanation)

for a, b in [(6, 9), (8, 7), (9, 4)]:
    add(
        "mul", "vertical", 2,
        f"竖式计算：{a} × {b} = ?",
        str(a * b),
        f"想口诀：{a} 乘 {b} 得 {a * b}。",
    )

add(
    "mul", "application", 2,
    "每盒有 8 支铅笔，6 盒一共有多少支？",
    "48",
    "求 6 个 8 是多少，用乘法：8 × 6 = 48（支）。",
    tutoring_only=1,
)
add(
    "mul", "application", 2,
    "有 36 个桃子，平均分给 9 个小朋友，每人分几个？",
    "4",
    "平均分用除法：36 ÷ 9 = 4（个）。",
    tutoring_only=1,
)

# ============================================================
# length：长度单位（20）
# ============================================================
for value, answer in [(4, 400), (6, 600), (7, 700)]:
    add(
        "length", "oral", 1,
        f"{value} 米 = （ ）厘米",
        str(answer),
        f"1 米 = 100 厘米，{value} 米就是 {value} 个 100 厘米，等于 {answer} 厘米。",
    )
for value, answer in [(500, 5), (900, 9)]:
    add(
        "length", "oral", 2,
        f"{value} 厘米 = （ ）米",
        str(answer),
        f"100 厘米 = 1 米，{value} 厘米里有 {answer} 个 100 厘米，所以是 {answer} 米。",
    )

length_choices = [
    ("一块橡皮大约长 4（ ）。", "A", "橡皮比较短，用厘米作单位。", {"A": "厘米", "B": "米", "C": "分米"}),
    ("教室的黑板大约长 4（ ）。", "B", "黑板比较长，用米作单位。", {"A": "厘米", "B": "米", "C": "分米"}),
    ("下面哪个长度最长？", "D", "1 米 = 100 厘米，1 米 10 厘米 = 110 厘米，最长。", {"A": "1 米", "B": "90 厘米", "C": "80 厘米", "D": "1 米 10 厘米"}),
    ("比一比，下面哪个长度最短？", "B", "1 米 = 100 厘米，1 米 20 厘米 = 120 厘米，60 厘米最短。", {"A": "1 米", "B": "60 厘米", "C": "1 米 20 厘米", "D": "90 厘米"}),
    ("2 米 = （ ）厘米", "B", "1 米 = 100 厘米，2 米 = 200 厘米。", {"A": "20", "B": "200", "C": "2000", "D": "100"}),
    ("300 厘米 = （ ）米", "A", "100 厘米 = 1 米，300 厘米 = 3 米。", {"A": "3", "B": "30", "C": "300", "D": "100"}),
    ("小明身高约 130（ ）。", "A", "小朋友身高一般用厘米作单位，130 厘米比较合理。", {"A": "厘米", "B": "米", "C": "分米"}),
    ("一张课桌高约 70（ ）。", "A", "课桌高度用厘米作单位，70 厘米比较合理。", {"A": "厘米", "B": "米", "C": "分米"}),
]
for stem, answer, explanation, options in length_choices:
    add("length", "choice", 2, stem, answer, explanation, options)

length_judges = [
    ("2 米 = 200 厘米", "true", "1 米 = 100 厘米，2 米 = 200 厘米。"),
    ("教室的门高约 2 米", "true", "教室门高约 2 米，符合生活实际。"),
    ("一支铅笔长约 20 米", "false", "铅笔长约 20 厘米，不是 20 米。"),
    ("100 厘米比 1 米长", "false", "100 厘米 = 1 米，两者一样长。"),
    ("小明一步大约走 50 厘米", "true", "小朋友一步大约 50 厘米，符合实际。"),
]
for stem, answer, explanation in length_judges:
    add("length", "judge", 1 if answer == "true" else 2, stem, answer, explanation)

add(
    "length", "application", 3,
    "一条彩带长 2 米，用去 50 厘米，还剩多少厘米？",
    "150",
    "先统一单位：2 米 = 200 厘米；200 − 50 = 150（厘米）。",
    tutoring_only=1,
)
add(
    "length", "application", 3,
    "一根绳子长 1 米，剪成 20 厘米一段，可以剪成几段？",
    "5",
    "先统一单位：1 米 = 100 厘米；100 ÷ 20 = 5（段）。",
    tutoring_only=1,
)

# ============================================================
# time：认识时间（20）
# ============================================================
time_orals = [
    ("从 9:00 到 11:00，经过了（ ）小时。", "2", "11 − 9 = 2，经过了 2 小时。"),
    ("从 4:00 到 4:30，经过了（ ）分。", "30", "4:30 比 4:00 多 30 分钟。"),
    ("2 时 = （ ）分。", "120", "1 时 = 60 分，2 时 = 120 分。"),
    ("180 分 = （ ）时。", "3", "60 分 = 1 时，180 分里有 3 个 60 分，所以是 3 时。"),
    ("从 6:00 到 6:15，经过了（ ）分。", "15", "6:15 比 6:00 多 15 分钟。"),
]
for stem, answer, explanation in time_orals:
    add("time", "oral", 2, stem, answer, explanation)

time_choices = [
    ("时针指向 6，分针指向 12，是（ ）。", "A", "分针指向 12 表示整时，时针指向 6，就是 6:00。", {"A": "6:00", "B": "12:30", "C": "6:30"}),
    ("分针指向 6，时针在 9 和 10 之间，是（ ）。", "A", "分针指向 6 表示半时，时针过了 9，就是 9:30。", {"A": "9:30", "B": "10:30", "C": "9:06"}),
    ("半小时 = （ ）分", "B", "1 时 = 60 分，半小时就是 30 分。", {"A": "15", "B": "30", "C": "60"}),
    ("从 8:00 到 9:00 经过了（ ）分。", "B", "8:00 到 9:00 正好 1 小时，1 时 = 60 分。", {"A": "30", "B": "60", "C": "100"}),
    ("分针走一圈，时针走（ ）。", "A", "分针走一圈是 60 分，也就是 1 时，时针正好走一大格。", {"A": "一大格", "B": "一圈", "C": "一小格"}),
    ("7:00 再过 1 小时是（ ）。", "C", "7:00 再过 1 小时就是 8:00。", {"A": "6:00", "B": "7:30", "C": "8:00"}),
    ("下面哪个时间表示 10 时半？", "B", "10 时半就是 10:30。", {"A": "10:00", "B": "10:30", "C": "12:10"}),
    ("从 3:30 到 4:00 经过了（ ）分。", "B", "3:30 到 4:00 正好 30 分钟。", {"A": "20", "B": "30", "C": "60"}),
]
for stem, answer, explanation, options in time_choices:
    add("time", "choice", 2, stem, answer, explanation, options)

time_judges = [
    ("分针指向 12，表示整时。", "true", "分针指向 12 时，是整时。"),
    ("1 时 = 100 分", "false", "1 时 = 60 分，不是 100 分。"),
    ("从 8:00 到 9:00 经过了 1 小时。", "true", "8:00 到 9:00 正好 1 小时。"),
    ("6:30 时，分针指向 6。", "true", "6:30 是半时，分针指向 6。"),
    ("时针指向 9，分针指向 12，是 9:30。", "false", "分针指向 12 是整时，应该是 9:00。"),
]
for stem, answer, explanation in time_judges:
    add("time", "judge", 1 if answer == "true" else 2, stem, answer, explanation)

add(
    "time", "application", 2,
    "小红 7:00 开始写作业，7:30 写完，她写了多少分钟？",
    "30",
    "7:00 到 7:30 正好 30 分钟。",
    tutoring_only=1,
)
add(
    "time", "application", 2,
    "一节课 40 分钟，再加上 10 分钟课间，一共多少分钟？",
    "50",
    "40 + 10 = 50（分钟）。",
    tutoring_only=1,
)

# ============================================================
# 校验与输出
# ============================================================
expected = Counter(
    {
        ("add100", "oral"): 10,
        ("add100", "choice"): 6,
        ("add100", "judge"): 4,
        ("add100", "vertical"): 3,
        ("add100", "application"): 2,
        ("mul", "oral"): 10,
        ("mul", "choice"): 6,
        ("mul", "judge"): 4,
        ("mul", "vertical"): 3,
        ("mul", "application"): 2,
        ("length", "oral"): 5,
        ("length", "choice"): 8,
        ("length", "judge"): 5,
        ("length", "application"): 2,
        ("time", "oral"): 5,
        ("time", "choice"): 8,
        ("time", "judge"): 5,
        ("time", "application"): 2,
    }
)
actual = Counter((q["knowledge_point_code"], q["question_type"]) for q in questions)
if actual != expected:
    raise ValueError(f"题型数量不符合预期：{actual}")

for question in questions:
    if question["question_type"] == "choice":
        if question["standard_answer"] not in question["options"]:
            raise ValueError(f"选择题答案不在选项里：{question['stem']}")
        if not 2 <= len(question["options"]) <= 4:
            raise ValueError(f"选择题选项数量不合法：{question['stem']}")
    else:
        if question["options"]:
            raise ValueError(f"非选择题不应有选项：{question['stem']}")
    if not 1 <= question["difficulty"] <= 5:
        raise ValueError(f"难度不合法：{question['stem']}")
    if question["question_type"] == "application" and question["tutoring_only"] != 1:
        raise ValueError(f"应用题必须仅辅导：{question['stem']}")
    if question["question_type"] != "application" and question["tutoring_only"] != 0:
        raise ValueError(f"非应用题不应仅辅导：{question['stem']}")

csv_path = OUT_DIR / "questions.csv"
json_path = OUT_DIR / "questions.json"
fieldnames = [
    "knowledge_point_code",
    "question_type",
    "difficulty",
    "stem",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "standard_answer",
    "explanation",
    "tutoring_only",
]
with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=fieldnames)
    writer.writeheader()
    for question in questions:
        options = question["options"]
        writer.writerow(
            {
                "knowledge_point_code": question["knowledge_point_code"],
                "question_type": question["question_type"],
                "difficulty": question["difficulty"],
                "stem": question["stem"],
                "option_a": options.get("A", ""),
                "option_b": options.get("B", ""),
                "option_c": options.get("C", ""),
                "option_d": options.get("D", ""),
                "standard_answer": question["standard_answer"],
                "explanation": question["explanation"],
                "tutoring_only": question["tutoring_only"],
            }
        )

json_path.write_text(
    json.dumps(questions, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print(f"共生成 {len(questions)} 道题")
for (kp, qtype), count in sorted(actual.items()):
    print(f"  {kp:8s} {qtype:12s} {count}")
print(f"CSV: {csv_path}")
print(f"JSON: {json_path}")
