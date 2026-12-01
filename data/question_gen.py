# -*- coding: utf-8 -*-
"""乐学萌宠 二年级数学题库生成器（10000道，带自动校验）"""
import csv, random, re
from collections import Counter

random.seed(20261126)
OUT = r"d:\dev\projects\lexue-pet\data\question_bank_10000.csv"

rows = []
stems = set()

def put(kp, qt, diff, stem, opts, ans, expl, tut):
    stem = stem.strip()
    if stem in stems:
        return False
    for f in (stem, expl) + tuple(opts):
        if "," in f or "\n" in f or '"' in f:
            raise ValueError("字段含非法字符: " + f)
    rows.append([kp, qt, diff, stem, opts[0], opts[1], opts[2], opts[3], str(ans), expl, str(tut)])
    stems.add(stem)
    return True

def make_choice(ans, n=4):
    cands = set()
    for d in (1, 2, 10, 100):
        for v in (ans - d, ans + d):
            if v > 0 and v != ans:
                cands.add(v)
    if ans >= 20:
        cands.add(ans - 9)
    if ans * 10 <= 1000:
        cands.add(ans * 10)
    cands = [c for c in cands if c != ans]
    distr = random.sample(cands, n - 1)
    opts = distr + [ans]
    random.shuffle(opts)
    letter = "ABCD"[opts.index(ans)]
    return [str(o) for o in opts], letter

def blank_opts():
    return ["", "", "", ""]

# ================= add100 =================
def add100_oral():
    if random.random() < 0.5:
        a = random.randint(5, 92); b = random.randint(1, 100 - a)
        r = a + b
        if a % 10 + b % 10 >= 10:
            expl = f"个位{a%10}+{b%10}={a%10+b%10}，写{r%10}进1；十位{a//10}+{b//10}+1={r//10}，所以等于{r}。"
            diff = 2
        else:
            expl = f"个位{a%10}+{b%10}={a%10+b%10}；十位{a//10}+{b//10}={r//10}，所以等于{r}。"
            diff = 1
        stem = f"{a} + {b} = ?"
    else:
        a = random.randint(20, 99); b = random.randint(1, a)
        r = a - b
        if a % 10 >= b % 10:
            expl = f"个位{a%10}-{b%10}={a%10-b%10}；十位{a//10}-{b//10}={r//10}，所以等于{r}。"
            diff = 1
        else:
            expl = f"个位{a%10}不够减，向十位借1，{a%10+10}-{b%10}={r%10}；十位{a//10}-1-{b//10}={r//10}，所以等于{r}。"
            diff = 3
        stem = f"{a} - {b} = ?"
    return ("oral", diff, stem, blank_opts(), r, expl, 0)

def add100_vertical():
    if random.random() < 0.5:
        a = random.randint(13, 88); b = random.randint(1, 100 - a)
        r = a + b
        stem = f"用竖式计算：{a} + {b}"
        expl = f"相同数位对齐，从个位算起，{a}+{b}={r}。"
    else:
        a = random.randint(30, 99); b = random.randint(1, a)
        r = a - b
        stem = f"用竖式计算：{a} - {b}"
        expl = f"相同数位对齐，从个位算起，{a}-{b}={r}。"
    return ("vertical", 3, stem, blank_opts(), r, expl, 0)

ADD_ITEMS = ["颗糖", "个苹果", "本故事书", "支铅笔", "张贴纸", "个小皮球", "朵小红花", "块橡皮", "个气球", "块饼干", "颗星星贴画", "盒彩笔"]
def add100_app():
    if random.random() < 0.5:
        item = random.choice(ADD_ITEMS)
        a = random.randint(10, 70); b = random.randint(5, 100 - a); r = a + b
        stem = random.choice([
            f"小明有{a}{item}，妈妈又买了{b}{item}，小明现在一共有多少{item}？",
            f"文具店上午卖出了{a}{item}，下午又卖出了{b}{item}，一天一共卖出多少{item}？",
            f"二（1）班收集了{a}{item}，二（2）班收集了{b}{item}，两个班一共收集多少{item}？",
            f"小华折了{a}只纸鹤，小红折了{b}只纸鹤，两人一共折了多少只纸鹤？",
        ])
        expl = f"求一共用加法：{a}+{b}={r}。"
        diff = 3 if a % 10 + b % 10 >= 10 else 2
    else:
        item = random.choice(ADD_ITEMS)
        a = random.randint(40, 99); b = random.randint(1, a); r = a - b
        stem = random.choice([
            f"商店原来有{a}{item}，卖出{b}{item}，还剩多少{item}？",
            f"老师带来{a}{item}，发给小朋友{b}{item}，还剩多少{item}？",
            f"书架上有{a}本故事书，借走了{b}本，书架上还剩多少本故事书？",
        ])
        expl = f"求还剩用减法：{a}-{b}={r}。"
        diff = 3 if a % 10 < b % 10 else 2
    return ("application", diff, stem, blank_opts(), r, expl, 1)

def add100_choice():
    if random.random() < 0.5:
        a = random.randint(15, 85); b = random.randint(5, 100 - a); r = a + b
        stem = f"{a} + {b} = （　）"
    else:
        a = random.randint(35, 99); b = random.randint(1, a); r = a - b
        stem = f"{a} - {b} = （　）"
    opts, letter = make_choice(r)
    expl = f"{stem[0:stem.index('（')].strip()}的得数是{r}，所以选{letter}。"
    return ("choice", 3, stem, opts, letter, expl, 0)

def add100_judge():
    if random.random() < 0.75:
        if random.random() < 0.5:
            a = random.randint(10, 88); b = random.randint(1, 100 - a); r = a + b
            op = "+"
        else:
            a = random.randint(30, 99); b = random.randint(1, a); r = a - b
            op = "-"
        if random.random() < 0.5:
            stem = f"{a} {op} {b} = {r}"
            expl = f"{a}{op}{b}={r}，这句话是对的。"
            ans = "true"
        else:
            val = r + random.choice([-2, -1, 1, 2, 10])
            if val < 0:
                val = r + 10
            stem = f"{a} {op} {b} = {val}"
            expl = f"先算一算：{a}{op}{b}={r}，不是{val}，所以错了。"
            ans = "false"
        return ("judge", 2, stem, blank_opts(), ans, expl, 0)
    else:
        a = random.randint(20, 60); b = random.randint(10, 100 - a); s = a + b
        big = s > 90
        if random.random() < 0.5:
            stem = f"{a} + {b} 的结果比 90 {'大' if big else '小'}"
            expl = f"{a}+{b}={s}，{s}比90{'大' if big else '小'}，这句话是对的。"
            ans = "true"
        else:
            stem = f"{a} + {b} 的结果比 90 {'小' if big else '大'}"
            expl = f"{a}+{b}={s}，{s}比90{'大' if big else '小'}，不是比90{'小' if big else '大'}，所以错了。"
            ans = "false"
        return ("judge", 3, stem, blank_opts(), ans, expl, 0)

# ================= mul =================
MUL_PREFIX = ["", "口算：", "算一算：", "想一想：", "快算一算：", "直接写得数："]
def mul_oral():
    a = random.randint(2, 9); b = random.randint(2, 9); r = a * b
    pre = random.choice(MUL_PREFIX)
    kind = random.random()
    if kind < 0.4:
        stem = pre + (f"{a} × {b} = ?" if random.random() < 0.5 else f"{b} × {a} = ?")
        ans = r
        expl = f"想乘法口诀：{a}×{b}={r}，所以得数是{r}。"
        diff = 1 if min(a, b) <= 3 else 2
    elif kind < 0.58:
        stem = pre + (f"{a}个{b}相加，和是多少？" if random.random() < 0.5 else f"{b}个{a}相加，和是多少？")
        ans = r
        expl = f"{max(a,b)}个{min(a,b)}相加，用乘法口诀：{a}×{b}={r}。"
        diff = 2
    elif kind < 0.85:
        if random.random() < 0.5:
            stem = pre + f"{r} ÷ {a} = ?"; ans = b
            expl = f"想口诀：{a}和{b}相乘得{r}，所以{r}÷{a}={b}。"
        else:
            stem = pre + f"{r} ÷ {b} = ?"; ans = a
            expl = f"想口诀：{a}和{b}相乘得{r}，所以{r}÷{b}={a}。"
        diff = 2
    else:
        stem = "+".join([str(b)] * a) + " = ?"
        ans = r
        expl = f"{a}个{b}相加，用乘法：{a}×{b}={r}。"
        diff = 2
    return ("oral", diff, stem, blank_opts(), ans, expl, 0)

def mul_vertical():
    a = random.randint(2, 9); b = random.randint(2, 9); r = a * b
    pre = random.choice(["用竖式计算：", "列竖式计算："])
    stem = pre + (f"{a} × {b}" if random.random() < 0.5 else f"{b} × {a}")
    expl = f"相同数位对齐，想口诀：{a}×{b}={r}。"
    return ("vertical", 3, stem, blank_opts(), r, expl, 0)

MUL_ITEMS = ["块巧克力", "颗草莓", "本练习本", "个鸡蛋", "支彩笔", "个橘子", "朵花", "块积木"]
def mul_app():
    if random.random() < 0.5:
        a = random.randint(2, 9); b = random.randint(2, 9); r = a * b
        item = random.choice(MUL_ITEMS)
        stem = random.choice([
            f"每盘放{a}{item}，放了{b}盘，一共有多少{item}？",
            f"每盒装{a}{item}，{b}盒一共有多少{item}？",
            f"每行栽{a}棵小树，栽了{b}行，一共栽了多少棵小树？",
        ])
        expl = f"每份{a}个，有{b}份，用乘法：{a}×{b}={r}。"
        return ("application", 3, stem, blank_opts(), r, expl, 1)
    else:
        a = random.randint(2, 9); b = random.randint(2, 9); p = a * b
        stem = random.choice([
            f"一共有{p}个橘子，平均每{a}个装一袋，可以装多少袋？",
            f"一共有{p}块饼干，每个小朋友分{a}块，可以分给多少个小朋友？",
        ])
        expl = f"把{p}按每{a}个一份来分：{p}÷{a}={b}，可以分{b}份。"
        return ("application", 4, stem, blank_opts(), b, expl, 1)

def mul_choice():
    a = random.randint(2, 9); b = random.randint(2, 9); r = a * b
    form = random.randrange(8)
    if form == 0:
        stem = f"{a} × {b} = （　）"; ans = r; hint = f"{a}×{b}"
    elif form == 1:
        stem = f"{b} × {a} = （　）"; ans = r; hint = f"{b}×{a}"
    elif form == 2:
        stem = f"{r} ÷ {a} = （　）"; ans = b; hint = f"{r}÷{a}"
    elif form == 3:
        stem = f"{r} ÷ {b} = （　）"; ans = a; hint = f"{r}÷{b}"
    elif form == 4:
        stem = f"{a} × （　） = {r}"; ans = b; hint = f"{a}×{b}"
    elif form == 5:
        stem = f"（　） × {b} = {r}"; ans = a; hint = f"{a}×{b}"
    elif form == 6:
        stem = f"{r} ÷ （　） = {b}"; ans = a; hint = f"{r}÷{a}"
    else:
        stem = f"{r} ÷ （　） = {a}"; ans = b; hint = f"{r}÷{b}"
    opts, letter = make_choice(ans)
    expl = f"{hint}的得数是{ans}，所以选{letter}。"
    return ("choice", 3, stem, opts, letter, expl, 0)

def mul_judge():
    a = random.randint(2, 9); b = random.randint(2, 9); r = a * b
    if random.random() < 0.5:
        stem = f"{a} × {b} = {r}"
        expl = f"想口诀：{a}×{b}={r}，这句话是对的。"
        ans = "true"
    else:
        wrong = r + random.choice([-2, -1, 1, 2, 9, 10])
        if wrong == r or wrong <= 0:
            wrong = r + 1
        stem = f"{a} × {b} = {wrong}"
        expl = f"想口诀：{a}×{b}={r}，不是{wrong}，所以错了。"
        ans = "false"
    return ("judge", 2, stem, blank_opts(), ans, expl, 0)

# ================= length =================
def len_oral():
    t = random.random()
    if t < 0.22:
        a = random.randint(1, 9); r = a * 100
        stem = f"{a} 米 = （　）厘米"
        expl = f"1米=100厘米，{a}米就是{a}个100厘米，共{r}厘米。"
        diff = 2
    elif t < 0.4:
        a = random.choice([100, 200, 300, 400, 500, 600, 700, 800, 900]); r = a // 100
        stem = f"{a} 厘米 = （　）米"
        expl = f"100厘米=1米，{a}厘米里有{r}个100厘米，就是{r}米。"
        diff = 2
    elif t < 0.52:
        m = random.randint(1, 5); cm = random.choice([20, 30, 40, 50, 60, 70, 80, 90]); r = m * 100 + cm
        stem = f"{m} 米 {cm} 厘米 = （　）厘米"
        expl = f"{m}米={m*100}厘米，{m*100}+{cm}={r}厘米。"
        diff = 4
    elif t < 0.75:
        a = random.randint(15, 80); b = random.randint(5, 99 - a); r = a + b
        stem = f"{a} 厘米 + {b} 厘米 = （　）厘米"
        expl = f"{a}+{b}={r}，所以是{r}厘米。"
        diff = 3 if a % 10 + b % 10 >= 10 else 2
    else:
        a = random.randint(40, 99); b = random.randint(5, a); r = a - b
        stem = f"{a} 厘米 - {b} 厘米 = （　）厘米"
        expl = f"{a}-{b}={r}，所以是{r}厘米。"
        diff = 3
    return ("oral", diff, stem, blank_opts(), r, expl, 0)

def len_oral_mix():
    m = random.randint(1, 5); cm = random.choice([20, 30, 40, 50])
    r = m * 100 - cm
    stem = f"{m} 米减去 {cm} 厘米，还剩多少厘米？"
    expl = f"{m}米={m*100}厘米，{m*100}-{cm}={r}，还剩{r}厘米。"
    return ("oral", 4, stem, blank_opts(), r, expl, 0)

def len_oral_any():
    return len_oral_mix() if random.random() < 0.15 else len_oral()

def len_app():
    t = random.random()
    if t < 0.25:
        a = random.randint(2, 5); b = random.choice([30, 40, 50, 60, 70, 80, 100]); r = a * 100 - b
        stem = f"一根彩带长{a}米，用去了{b}厘米，还剩多少厘米？"
        expl = f"{a}米={a*100}厘米，{a*100}-{b}={r}，还剩{r}厘米。"
        diff = 4
    elif t < 0.55:
        a = random.randint(30, 90); b = random.randint(5, a); r = a - b
        stem = f"一支铅笔长{b}厘米，一把尺子长{a}厘米，尺子比铅笔长多少厘米？"
        expl = f"求相差多少用减法：{a}-{b}={r}，长{r}厘米。"
        diff = 3
    elif t < 0.85:
        a = random.randint(20, 60); b = random.randint(10, 39); r = a + b
        stem = f"一根绳子长{a}厘米，另一根绳子长{b}厘米，两根接在一起一共长多少厘米？"
        expl = f"求一共用加法：{a}+{b}={r}，一共长{r}厘米。"
        diff = 3
    else:
        a = random.randint(1, 4); cm = random.choice([20, 30, 40, 50, 60]); r = a * 100 + cm
        stem = f"小猴跳了{a}米，又跳了{cm}厘米，小猴一共跳了多少厘米？"
        expl = f"{a}米={a*100}厘米，{a*100}+{cm}={r}，一共跳了{r}厘米。"
        diff = 4
    return ("application", diff, stem, blank_opts(), r, expl, 1)

def len_choice():
    t = random.random()
    if t < 0.2:
        a = random.randint(1, 9); r = a * 100
        stem = f"{a} 米 = （　）厘米"
        opts, letter = make_choice(r)
        expl = f"1米=100厘米，{a}米就是{r}厘米，所以选{letter}。"
        diff = 2
    elif t < 0.4:
        m = random.choice([100, 200, 300, 400, 500, 600, 700, 800, 900]); r = m // 100
        stem = f"{m} 厘米 = （　）米"
        opts, letter = make_choice(r)
        expl = f"100厘米=1米，{m}厘米={r}米，所以选{letter}。"
        diff = 2
    elif t < 0.55:
        m = random.randint(1, 3); cm = random.choice([20, 30, 40, 50, 60, 70, 80, 90]); r = m * 100 + cm
        stem = f"{m} 米 {cm} 厘米 = （　）厘米"
        opts, letter = make_choice(r)
        expl = f"{m}米={m*100}厘米，{m*100}+{cm}={r}厘米，所以选{letter}。"
        diff = 4
    elif t < 0.8:
        a = random.randint(15, 80); b = random.randint(5, 99 - a); r = a + b
        stem = f"{a} 厘米 + {b} 厘米 = （　）厘米"
        opts, letter = make_choice(r)
        expl = f"{a}+{b}={r}厘米，所以选{letter}。"
        diff = 3
    else:
        a = random.randint(30, 99); b = random.randint(5, a); r = a - b
        stem = f"{a} 厘米 - {b} 厘米 = （　）厘米"
        opts, letter = make_choice(r)
        expl = f"{a}-{b}={r}厘米，所以选{letter}。"
        diff = 3
    return ("choice", diff, stem, opts, letter, expl, 0)

def len_judge():
    if random.random() < 0.55:
        a = random.randint(1, 9); r = a * 100
        if random.random() < 0.5:
            stem = f"{a} 米 = {r} 厘米"
            expl = f"1米=100厘米，{a}米就是{r}厘米，这句话是对的。"
            ans = "true"
        else:
            wrong = a * 10 if a * 10 != r else a * 1000
            stem = f"{a} 米 = {wrong} 厘米"
            expl = f"1米=100厘米，{a}米应该是{r}厘米，不是{wrong}厘米，所以错了。"
            ans = "false"
        diff = 2
    else:
        m = random.randint(2, 5); cm = random.randint(100, m * 100 - 50)
        if random.random() < 0.5:
            stem = f"{m} 米比 {cm} 厘米长"
            expl = f"{m}米={m*100}厘米，{m*100}>{cm}，这句话是对的。"
            ans = "true"
        else:
            stem = f"{cm} 厘米比 {m} 米长"
            expl = f"{m}米={m*100}厘米，{cm}<{m*100}，{cm}厘米更短，所以错了。"
            ans = "false"
        diff = 3
    return ("judge", diff, stem, blank_opts(), ans, expl, 0)

def len_vertical():
    if random.random() < 0.5:
        a = random.randint(15, 70); b = random.randint(10, 90 - a); r = a + b
        stem = f"用竖式计算：{a} 厘米 + {b} 厘米 = 多少厘米？"
        expl = f"{a}+{b}={r}，等于{r}厘米。"
    else:
        a = random.randint(40, 99); b = random.randint(5, a); r = a - b
        stem = f"用竖式计算：{a} 厘米 - {b} 厘米 = 多少厘米？"
        expl = f"{a}-{b}={r}，等于{r}厘米。"
    return ("vertical", 3, stem, blank_opts(), r, expl, 0)

# ================= time =================
TIME_ORAL_PRE = ["", "口算：", "算一算：", "想一想："]
def time_oral():
    pre = random.choice(TIME_ORAL_PRE)
    t = random.random()
    if t < 0.2:
        h = random.randint(1, 9); r = h * 60
        stem = f"{h} 时 = （　）分" if random.random() < 0.5 else f"{h} 小时 = （　）分"
        expl = f"1时=60分，{h}时就是{h}个60分，共{r}分。"
        diff = 2
        ans = r
    elif t < 0.35:
        h = random.randint(1, 9); m = h * 60
        stem = f"{m} 分 = （　）时"
        expl = f"60分=1时，{m}分里有{h}个60分，就是{h}时。"
        diff = 2
        ans = h
    elif t < 0.5:
        h1 = random.randint(1, 11); h2 = h1 + random.randint(1, min(3, 12 - h1))
        stem = f"从{h1}时到{h2}时，经过了多少小时？"
        expl = f"{h2}-{h1}={h2-h1}，经过了{h2-h1}小时。"
        diff = 3
        ans = h2 - h1
    elif t < 0.62:
        h = random.randint(1, 11)
        stem = f"从{h}时到{h}时半，经过了多少分钟？"
        expl = f"半时就是30分，从{h}时到{h}时半经过了30分钟。"
        diff = 3
        ans = 30
    elif t < 0.74:
        h = random.randint(1, 11)
        stem = f"从{h}时半到{h+1}时，经过了多少分钟？"
        expl = f"{h}时半到{h+1}时正好是半时，半时=30分，经过30分钟。"
        diff = 4
        ans = 30
    elif t < 0.88:
        n = random.randint(1, 12)
        stem = f"分针从 12 走到 {n}，经过了多少分钟？"
        expl = f"分针走1大格是5分，走了{n}大格，5×{n}={5*n}，经过{5*n}分钟。"
        diff = 4
        ans = 5 * n
    else:
        h1 = random.randint(1, 11); h2 = h1 + random.randint(1, min(3, 12 - h1))
        stem = f"时针从 {h1} 走到 {h2}，经过了多少小时？"
        expl = f"时针走了{h2-h1}大格，1大格是1小时，经过{h2-h1}小时。"
        diff = 4
        ans = h2 - h1
    return ("oral", diff, pre + stem, blank_opts(), ans, expl, 0)

def time_oral_h2m():
    h1 = random.randint(1, 10); d = random.choice([1, 2]); h2 = h1 + d
    variant = random.randrange(3)
    if variant == 0:
        stem = f"从{h1}时半到{h2}时，经过了多少分钟？"
        r = 30 + (d - 1) * 60
        expl = f"{h1}时半到{h1+1}时是30分，再到{h2}时是{(d-1)*60}分，30+{(d-1)*60}={r}分。"
    elif variant == 1:
        stem = f"从{h1}时半到{h2}时半，经过了多少分钟？"
        r = d * 60
        expl = f"{h1}时半到{h2}时半正好是{d}小时，{d}时={d*60}分，共{r}分。"
    else:
        stem = f"从{h1}时到{h2}时半，经过了多少分钟？"
        r = d * 60 + 30
        expl = f"{h1}时到{h2}时是{d*60}分，再到{h2}时半是30分，{d*60}+30={r}分。"
    return ("oral", 5, stem, blank_opts(), r, expl, 0)

def time_oral_any():
    return time_oral_h2m() if random.random() < 0.25 else time_oral()

TIME_ACTS = ["看动画片", "写作业", "跳绳", "读故事书", "画画", "做手工", "打乒乓球", "练书法", "唱歌", "下棋"]
TIME_WHOS = ["小明", "小红", "小华", "小丽", "小刚"]
TIME_ASKS = ["一共用了多少分钟？", "一共进行了多少分钟？", "一共持续了多少分钟？"]
def time_app():
    who = random.choice(TIME_WHOS); act = random.choice(TIME_ACTS); ask = random.choice(TIME_ASKS)
    t = random.random()
    if t < 0.3:
        h1 = random.randint(1, 10); d = random.randint(1, 2); h2 = h1 + d
        stem = f"{who}从{h1}时开始{act}，到{h2}时结束，{ask}"
        r = d * 60
        expl = f"{h2}-{h1}={d}小时，1时=60分，所以是{r}分钟。"
        diff = 4
    elif t < 0.55:
        h1 = random.randint(1, 9); d = random.randint(1, 2); h2 = h1 + d
        stem = f"{who}从{h1}时半开始{act}，到{h2}时结束，{ask}"
        r = 30 + (d - 1) * 60
        expl = f"{h1}时半到{h1+1}时是30分，再到{h2}时是{(d-1)*60}分，30+{(d-1)*60}={r}分钟。"
        diff = 5
    elif t < 0.75:
        h1 = random.randint(1, 10); d = random.randint(0, 2)
        stem = f"{who}{h1}时开始{act}，到{h1+d}时半结束，{ask}"
        r = d * 60 + 30
        expl = f"{h1}时到{h1+d}时是{d*60}分，再到{h1+d}时半是30分，{d*60}+30={r}分钟。"
        diff = 5
    elif t < 0.9:
        h1 = random.randint(1, 9); d = random.randint(1, 2); h2 = h1 + d
        stem = f"{who}从{h1}时半开始{act}，到{h2}时半结束，{ask}"
        r = d * 60
        expl = f"{h1}时半到{h2}时半正好是{d}小时，{d}时={d*60}分，共{r}分钟。"
        diff = 5
    else:
        h = random.randint(1, 11)
        stem = f"{who}从{h}时到{h}时半一直在{act}，{ask}"
        r = 30
        expl = f"{h}时到{h}时半正好是半时，半时=30分，所以是30分钟。"
        diff = 3
    return ("application", diff, stem, blank_opts(), r, expl, 1)

def time_choice():
    kind = random.randrange(4)
    if kind == 0:
        h = random.randint(1, 9); ans = h * 60
        stem = f"{h} 时等于多少分？" if random.random() < 0.5 else f"{h} 时合多少分？"
        body = f"1时=60分，{h}时={ans}分"
    elif kind == 1:
        h = random.randint(1, 9); ans = h
        stem = f"{h*60} 分等于多少时？" if random.random() < 0.5 else f"{h*60} 分合多少时？"
        body = f"60分=1时，{h*60}分={h}时"
    elif kind == 2:
        h1 = random.randint(1, 9); d = random.randint(1, 3); h2 = h1 + d; ans = d
        stem = f"{h1}时到{h2}时，一共经过了多少小时？" if random.random() < 0.5 else f"从{h1}时到{h2}时，一共经过多少小时？"
        body = f"{h2}-{h1}={d}小时"
    else:
        h = random.randint(1, 11); ans = 30
        stem = f"从{h}时到{h}时半，一共经过了多少分钟？" if random.random() < 0.5 else f"{h}时到{h}时半，一共经过多少分钟？"
        body = "半时=30分"
    opts, letter = make_choice(ans)
    expl = f"{body}，所以选{letter}。"
    return ("choice", 3, stem, opts, letter, expl, 0)

def time_judge():
    t = random.random()
    if t < 0.2:
        h = random.randint(1, 9); r = h * 60
        if random.random() < 0.5:
            stem = f"{h} 时 = {r} 分"
            expl = f"1时=60分，{h}时就是{r}分，这句话是对的。"
            ans = "true"
        else:
            wrong = h * 100 if h * 100 != r else h * 60 + 10
            stem = f"{h} 时 = {wrong} 分"
            expl = f"1时=60分，{h}时应该是{r}分，不是{wrong}分，所以错了。"
            ans = "false"
        diff = 2
    elif t < 0.4:
        h = random.randint(1, 9)
        if random.random() < 0.5:
            stem = f"时针指向 {h}，分针指向 12，是 {h} 时"
            expl = f"分针指向12是整时，时针指向{h}，就是{h}时，这句话是对的。"
            ans = "true"
        else:
            wrong = h + 1 if h < 9 else h - 1
            stem = f"时针指向 {h}，分针指向 12，是 {wrong} 时"
            expl = f"分针指向12是整时，时针指向{h}应该是{h}时，不是{wrong}时，所以错了。"
            ans = "false"
        diff = 2
    elif t < 0.55:
        h = random.randint(1, 11)
        if random.random() < 0.5:
            stem = f"{h} 时半的时候，分针指向 6"
            expl = "几时半的时候，分针都指向6，这句话是对的。"
            ans = "true"
        else:
            stem = f"{h} 时半的时候，分针指向 12"
            expl = "分针指向12是整时；几时半分针应指向6，所以错了。"
            ans = "false"
        diff = 3
    elif t < 0.75:
        n = random.randint(1, 12); r = 5 * n
        if random.random() < 0.5:
            stem = f"分针从 12 走到 {n}，经过了 {r} 分"
            expl = f"分针走1大格是5分，走了{n}大格，就是{r}分，这句话是对的。"
            ans = "true"
        else:
            wrong = r + random.choice([-5, 5, 10])
            if wrong <= 0:
                wrong = r + 5
            stem = f"分针从 12 走到 {n}，经过了 {wrong} 分"
            expl = f"分针走了{n}大格，应该是{r}分，不是{wrong}分，所以错了。"
            ans = "false"
        diff = 3
    elif t < 0.9:
        h = random.randint(1, 9); m = h * 60
        if random.random() < 0.5:
            stem = f"{m} 分 = {h} 时"
            expl = f"60分=1时，{m}分里有{h}个60分，就是{h}时，这句话是对的。"
            ans = "true"
        else:
            wrong = h + 1 if h < 9 else h - 1
            stem = f"{m} 分 = {wrong} 时"
            expl = f"60分=1时，{m}分应该是{h}时，不是{wrong}时，所以错了。"
            ans = "false"
        diff = 2
    else:
        pick = random.randrange(4)
        if pick == 0:
            stem = "1 时 = 60 分"
            expl = "1时=60分，这句话是对的。"
            ans = "true"
        elif pick == 1:
            stem = "1 时 = 100 分"
            expl = "1时=60分，不是100分，所以错了。"
            ans = "false"
        elif pick == 2:
            stem = "半时 = 30 分"
            expl = "半时就是30分，这句话是对的。"
            ans = "true"
        else:
            stem = "半时 = 50 分"
            expl = "半时是30分，不是50分，所以错了。"
            ans = "false"
        diff = 2
    return ("judge", diff, stem, blank_opts(), ans, expl, 0)

def time_vertical():
    h1 = random.randint(1, 10); h2 = h1 + random.randint(1, min(2, 12 - h1))
    pre = random.choice(["用竖式计算：", "列竖式计算："])
    if random.random() < 0.5:
        stem = pre + f"从{h1}时到{h2}时，一共是多少分钟？"
        expl = f"{h2-h1}小时，1时=60分，{h2-h1}×60={(h2-h1)*60}分。"
    else:
        stem = pre + f"从{h1}时到{h2}时，一共经过多少分钟？"
        expl = f"经过了{h2-h1}小时，1时=60分，所以是{(h2-h1)*60}分。"
    return ("vertical", 4, stem, blank_opts(), (h2 - h1) * 60, expl, 0)

# ================= 批量生成 =================
PLAN = {
    "add100": {"oral": (add100_oral, 3200), "vertical": (add100_vertical, 600), "application": (add100_app, 800), "choice": (add100_choice, 500), "judge": (add100_judge, 300)},
    "mul":    {"oral": (mul_oral, 1000), "vertical": (mul_vertical, 120), "application": (mul_app, 600), "choice": (mul_choice, 150), "judge": (mul_judge, 200)},
    "length": {"oral": (len_oral_any, 600), "application": (len_app, 400), "choice": (len_choice, 300), "judge": (len_judge, 200), "vertical": (len_vertical, 100)},
    "time":   {"oral": (time_oral_any, 300), "application": (time_app, 500), "choice": (time_choice, 80), "judge": (time_judge, 100), "vertical": (time_vertical, 70)},
}

for kp, buckets in PLAN.items():
    for qt, (fn, target) in buckets.items():
        made = 0
        attempts = 0
        while made < target and attempts < target * 80:
            attempts += 1
            try:
                r = fn()
            except Exception:
                continue
            qt_, diff, stem, opts, ans, expl, tut = r
            if qt_ != qt or not stem or ans == "" or not expl:
                continue
            if put(kp, qt, diff, stem, opts, ans, expl, tut):
                made += 1
        print(f"{kp}/{qt}: {made}/{target} (attempts={attempts})")

# ================= 校验 =================
errors = []
seen = set()
LETTERS = {"A": 0, "B": 1, "C": 2, "D": 3}
for i, row in enumerate(rows, start=2):
    kp, qt, diff, stem, oa, ob, oc, od, ans, expl, tut = row
    if kp not in ("add100", "mul", "length", "time"): errors.append(f"行{i} 知识点错")
    if qt not in ("oral", "choice", "judge", "vertical", "application"): errors.append(f"行{i} 题型错")
    if not (1 <= int(diff) <= 5): errors.append(f"行{i} 难度错")
    if stem in seen: errors.append(f"行{i} 题干重复: {stem}")
    seen.add(stem)
    if "," in stem or "," in expl: errors.append(f"行{i} 字段含英文逗号")
    if qt == "choice":
        opts = [oa, ob, oc, od]
        filled = [o for o in opts if o != ""]
        if not (2 <= len(filled) <= 4): errors.append(f"行{i} 选项数量错")
        if ans not in LETTERS or opts[LETTERS[ans]] == "": errors.append(f"行{i} 答案不在选项中: {ans}")
        if len(set(filled)) != len(filled): errors.append(f"行{i} 选项重复")
    elif qt == "judge":
        if ans not in ("true", "false"): errors.append(f"行{i} 判断题答案错")
    else:
        if not re.fullmatch(r"\d+", ans): errors.append(f"行{i} 答案不是纯数字: {ans}")
    should_tut = "1" if qt == "application" else "0"
    if tut != should_tut: errors.append(f"行{i} tutoring_only 错")

print("总题数:", len(rows))
if errors:
    print("校验错误数:", len(errors))
    for e in errors[:20]:
        print(e)
else:
    print("校验全部通过")

print("知识点:", dict(Counter(r[0] for r in rows)))
print("题型:", dict(Counter(r[1] for r in rows)))

with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, quoting=csv.QUOTE_ALL)
    w.writerow(["knowledge_point_code", "question_type", "difficulty", "stem", "option_a", "option_b", "option_c", "option_d", "standard_answer", "explanation", "tutoring_only"])
    w.writerows(rows)
print("已写入:", OUT)
