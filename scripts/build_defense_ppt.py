"""生成毕业设计答辩 PPT（16:9）。

用法：<bundled python> scripts/build_defense_ppt.py
输出：仓库根目录 答辩PPT-乐学萌宠.pptx
所有数字取自 2026-12-05 测试报告：pytest 32、只读 12/12、越权幂等 8/8、
生命周期 19/19、契约细节 12/12、一致性异常 0、本地多模态 PASS、16 个缺陷全修、云费用 0 元。
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from pptx.oxml import parse_xml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "答辩PPT-乐学萌宠.pptx"
OUT_SHORT = ROOT / "答辩PPT-乐学萌宠-5分钟.pptx"

FONT = "微软雅黑"
PRIMARY = RGBColor(0x1F, 0x38, 0x64)
ACCENT = RGBColor(0x2E, 0x75, 0xB6)
LIGHT = RGBColor(0xF2, 0xF5, 0xFA)
TEXT = RGBColor(0x1F, 0x1F, 0x1F)
MUTED = RGBColor(0x66, 0x66, 0x66)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x2E, 0x7D, 0x32)
ORANGE = RGBColor(0xC5, 0x5A, 0x11)

W, H = Inches(13.333), Inches(7.5)

# 演讲者备注：每页 3–6 句，括号内为建议用时；总计约 12 分钟
SPEAKER_NOTES = [
    "【0:30】各位老师好，我是……，我的课题是《基于 LangChain 的“乐学萌宠”小程序设计与实现》，"
    "指导教师是……。下面用约 10 分钟汇报六个部分：背景、设计、实现、测试、不足与展望。",
    "【1:00】低年级学习有三个现实问题：任务难坚持、卡题没人帮、反馈单一。"
    "我的切入点对应三条：把任务—判分—奖励—成长做成可核验的闭环；用拍照和语音降低提问门槛；"
    "让 AI 只讲思路，判分与奖励交给确定性规则。",
    "【1:30】研究内容四块：两条业务闭环、AI 与规则的分工边界、双通道识题、三端一体。"
    "工作量看右侧：81 个验收接口、25 张表、415 道题库、83 项自动化断言、16 个缺陷全部修复。",
    "【1:00】系统分五层：前端、接口、业务、AI 编排、数据。业务层 11 个模块；"
    "AI 编排由 LangChain 统一；数据层是本地 Ollama 加 Milvus，默认零云端费用。",
    "【1:30】闭环一全部由确定性规则控制：答错也计入完成，首答正确率决定额外奖励档位，每日积分有上限。"
    "闭环二里 AI 只做辅导：识别结果必须确认，讲解只给步骤不给答案，模型不可用就降级题库解析。"
    "两条闭环的共同约束是：AI 不参与判分与奖励。",
    "【1:00】三端功能如图。学生端八项；家长端重点是 PIN 进入、模板次日生效、AI 学习总结与反馈；"
    "管理端重点是题库审核上下架、AI 出题草稿、规则配置与审计日志。",
    "【0:45】数据库 25 张表分八组。三条约定：禁止物理外键、时间统一 UTC 存储按上海自然日换算、"
    "幂等键唯一约束兜底，保证重复请求只生效一次。",
    "【1:30】这是本课题的重点实现。单次结构化识别会把数字错读“藏”进 JSON，所以我加了一条只抄写的 OCR 通道，"
    "两条通道比对数字：一致标记 matched；不一致标记不确定并提示重拍或手改；OCR 失败则降级不影响主链路。"
    "实测识图约 2 秒，标准样图两通道一致。",
    "【1:00】LangChain 用在四处：资料混合检索、分步提示、家长学习总结、AI 出题草稿。"
    "每处都有降级路径；检索在三个测试查询上 top1 命中 3/3；AI 出题只产草稿，复用人工录入校验，审核后才入库。",
    "【0:45】安全有六道闸门：判分规则、幂等键、每日上限、三角色权限、请求限流、敏感内容拦截。"
    "越权访问会返回 403 并写审计日志。",
    "【1:30】测试结果：7 个脚本、83 项自动化断言全部通过，数据一致性异常 0。"
    "首轮发现 2 个 P1：跨天任务还能补做补领、题目下架导致任务卡死，均已修复并补了回归用例；"
    "16 个缺陷全部关闭。整轮云端调用 0 次、费用 0 元。",
    "【1:00】不足如实说明：真机、付费云端链路、真实浏览器 UI、学生易用性都没有验证，原因是环境与成本限制。"
    "后续方向是先补真机与付费链路验证，再做独立 OCR、Redis 限流、离线缓存与多学科扩展。",
    "【0:15】我的汇报结束，感谢各位老师指导，请批评指正。",
]


def _set_font(run, size: int, bold: bool = False, color: RGBColor = TEXT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = FONT
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = parse_xml('<a:ea xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>')
        rpr.append(ea)
    ea.set("typeface", FONT)


def text_box(slide, left, top, width, height, lines, size=18, color=TEXT, bold=False,
             align=PP_ALIGN.LEFT, spacing=1.15):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    for index, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.line_spacing = spacing
        run = paragraph.add_run()
        run.text = line
        _set_font(run, size, bold, color)
    return box


def rect(slide, left, top, width, height, fill, line=None, radius=False):
    shape_type = 5 if radius else 1  # 5=rounded rect, 1=rect
    shape = slide.shapes.add_shape(shape_type, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    shape.shadow.inherit = False
    return shape


def new_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def header(prs, title, subtitle=""):
    slide = new_slide(prs)
    rect(slide, 0, 0, W, Inches(0.92), PRIMARY)
    text_box(slide, Inches(0.55), Inches(0.18), Inches(9.5), Inches(0.6), [title], 26, WHITE, True)
    if subtitle:
        text_box(slide, Inches(9.2), Inches(0.28), Inches(3.6), Inches(0.5), [subtitle], 13,
                 RGBColor(0xC9, 0xD6, 0xE8), False, PP_ALIGN.RIGHT)
    rect(slide, 0, Inches(0.92), W, Inches(0.05), ACCENT)
    return slide


def bullets(slide, items, left=Inches(0.7), top=Inches(1.35), width=Inches(7.2),
            size=18, gap=Inches(0.62)):
    for index, item in enumerate(items):
        level, line = item if isinstance(item, tuple) else (0, item)
        if level == 0:
            rect(slide, left, top + gap * index + Inches(0.08), Inches(0.11), Inches(0.24), ACCENT)
            text_box(slide, left + Inches(0.22), top + gap * index, width, Inches(0.5), [line],
                     size, TEXT, True)
        else:
            text_box(slide, left + Inches(0.55), top + gap * index, width, Inches(0.5), [line],
                     size - 4, MUTED)


def card(slide, left, top, width, height, title, body, fill=LIGHT, title_color=PRIMARY):
    rect(slide, left, top, width, height, fill, radius=True)
    text_box(slide, left + Inches(0.25), top + Inches(0.18), width - Inches(0.5), Inches(0.45),
             [title], 17, title_color, True)
    text_box(slide, left + Inches(0.25), top + Inches(0.72), width - Inches(0.5),
             height - Inches(0.9), body, 13, MUTED, spacing=1.25)


def build() -> Presentation:
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H

    # 1 封面
    slide = new_slide(prs)
    rect(slide, 0, 0, W, H, PRIMARY)
    rect(slide, 0, Inches(4.55), W, Inches(0.06), ACCENT)
    text_box(slide, Inches(0.9), Inches(1.55), Inches(12.0), Inches(1.5),
             ["基于 LangChain 的“乐学萌宠”小程序设计与实现"], 34, WHITE, True)
    text_box(slide, Inches(0.9), Inches(3.25), Inches(11.5), Inches(0.6),
             ["毕业设计答辩 · 小学二年级数学 · 多模态辅导与游戏化激励"], 19,
             RGBColor(0xC9, 0xD6, 0xE8))
    text_box(slide, Inches(0.9), Inches(5.0), Inches(6), Inches(1.6),
             ["答辩人：＿＿＿＿＿", "学　号：＿＿＿＿＿", "指导教师：＿＿＿＿＿"], 16,
             RGBColor(0xC9, 0xD6, 0xE8), spacing=1.5)
    text_box(slide, Inches(9.4), Inches(5.0), Inches(3.2), Inches(0.5), ["2026 年 12 月"], 14,
             RGBColor(0xC9, 0xD6, 0xE8), align=PP_ALIGN.RIGHT)

    # 2 背景与问题
    slide = header(prs, "一、研究背景与问题", "为什么做这个系统")
    card(slide, Inches(0.6), Inches(1.35), Inches(3.9), Inches(2.2), "任务难坚持",
         ["打卡式任务缺少即时反馈", "完成与奖励之间没有可核验的因果链"], )
    card(slide, Inches(4.72), Inches(1.35), Inches(3.9), Inches(2.2), "不会的题没帮助",
         ["卡题时没有分步引导", "家长难区分“不会”与“看了提示才会”"])
    card(slide, Inches(8.84), Inches(1.35), Inches(3.9), Inches(2.2), "反馈形式单一",
         ["只有对错，没有过程", "低年级学生不擅长打字提问"])
    text_box(slide, Inches(0.6), Inches(3.95), Inches(12.2), Inches(2.4),
             ["本课题的切入点：",
              "① 把“任务—判分—奖励—宠物成长”做成可核验的闭环；",
              "② 用拍照 / 语音降低提问门槛，AI 只讲思路、不给答案；",
              "③ 判分、积分、宠物状态全部交给确定性规则，AI 可关可换。"],
             18, TEXT, spacing=1.4)

    # 3 研究内容与创新点
    slide = header(prs, "二、研究内容与创新点", "做了什么")
    bullets(slide, [
        "双闭环：学习激励闭环 + 多模态辅导闭环",
        (1, "任务完成 → 规则判定 → 奖励发放 → 宠物成长"),
        (1, "拍照/录音 → 内容确认 → 知识检索 → 分步辅导 → 作答 → 奖励"),
        "AI 与规则分工：AI 只辅导、只总结、只出草稿",
        (1, "判分、完成判定、积分上限、宠物状态由规则与数据库约束控制"),
        "双通道识题：结构化 VLM + 独立 OCR 文本通道交叉校验",
        "三端一体：学生/家长小程序 + 管理后台 + 81 个接口",
    ], width=Inches(7.0))
    card(slide, Inches(8.2), Inches(1.35), Inches(4.5), Inches(4.6), "工作量",
         ["81 个验收接口（+1 扩展）", "25 张数据表", "415 道题库（412 已审核）",
          "4 篇学习资料 · 4 个知识点", "16 个缺陷全部修复", "自动化断言 83 项"], )

    # 4 系统架构
    slide = header(prs, "三、系统总体架构", "分层设计")
    layers = [
        ("前端层", "uni-app + Vue3（小程序/H5）｜Vue3 + Ant Design Vue（管理后台）", Inches(1.3), ACCENT),
        ("接口层", "FastAPI + 统一响应/错误码 + JWT 三角色 + 限流 + 审计", Inches(2.55), PRIMARY),
        ("业务层", "11 个模块：账户/内容/计划/判分/错题/辅导/宠物/奖励/统计/家长/运营", Inches(3.8), PRIMARY),
        ("AI 编排层", "LangChain：检索(RAG)、分步提示、学习总结、AI 出题草稿", Inches(5.05), ACCENT),
        ("数据层", "MySQL 8（25 表）｜Milvus 混合索引｜Ollama 本地模型｜本地私有文件", Inches(6.3), ACCENT),
    ]
    for name, desc, top, color in layers:
        rect(slide, Inches(0.7), top, Inches(1.5), Inches(0.95), color, radius=True)
        text_box(slide, Inches(0.7), top + Inches(0.28), Inches(1.5), Inches(0.4), [name], 15, WHITE,
                 True, PP_ALIGN.CENTER)
        rect(slide, Inches(2.35), top, Inches(10.2), Inches(0.95), LIGHT, radius=True)
        text_box(slide, Inches(2.55), top + Inches(0.25), Inches(9.8), Inches(0.5), [desc], 13, TEXT)

    # 5 双闭环
    slide = header(prs, "四、两条核心业务闭环", "业务流程")
    text_box(slide, Inches(0.7), Inches(1.2), Inches(12), Inches(0.4),
             ["闭环一：学习激励（确定性规则）"], 16, PRIMARY, True)
    steps = ["今日任务", "逐题作答", "规则判分", "完成判定", "领取奖励", "宠物成长"]
    for index, step in enumerate(steps):
        left = Inches(0.7) + Inches(1.95) * index
        rect(slide, left, Inches(1.75), Inches(1.7), Inches(0.75), ACCENT, radius=True)
        text_box(slide, left, Inches(1.93), Inches(1.7), Inches(0.4), [step], 13, WHITE, True,
                 PP_ALIGN.CENTER)
        if index < len(steps) - 1:
            text_box(slide, left + Inches(1.68), Inches(1.9), Inches(0.3), Inches(0.4), ["›"], 22,
                     ACCENT, True, PP_ALIGN.CENTER)
    text_box(slide, Inches(0.7), Inches(2.75), Inches(12), Inches(0.4),
             ["答错也计入完成；首答正确率决定额外奖励档位；每日积分上限 100"], 12, MUTED)

    text_box(slide, Inches(0.7), Inches(3.5), Inches(12), Inches(0.4),
             ["闭环二：多模态辅导（AI 只辅导）"], 16, PRIMARY, True)
    steps2 = ["拍照/录音", "识别确认", "匹配题库", "混合检索", "分步提示", "语音讲解"]
    for index, step in enumerate(steps2):
        left = Inches(0.7) + Inches(1.95) * index
        rect(slide, left, Inches(4.05), Inches(1.7), Inches(0.75), GREEN, radius=True)
        text_box(slide, left, Inches(4.23), Inches(1.7), Inches(0.4), [step], 13, WHITE, True,
                 PP_ALIGN.CENTER)
        if index < len(steps2) - 1:
            text_box(slide, left + Inches(1.68), Inches(4.2), Inches(0.3), Inches(0.4), ["›"], 22,
                     GREEN, True, PP_ALIGN.CENTER)
    text_box(slide, Inches(0.7), Inches(5.05), Inches(12), Inches(0.4),
             ["识别不确定必须人工确认；模型不可用降级题库解析；讲解不直接给最终答案"], 12, MUTED)
    rect(slide, Inches(0.7), Inches(5.65), Inches(12), Inches(1.0), LIGHT, radius=True)
    text_box(slide, Inches(0.95), Inches(5.85), Inches(11.5), Inches(0.6),
             ["共同约束：AI 不参与判分与奖励；幂等键防重复；跨天任务清零；题目下架自动跳过"], 14,
             PRIMARY, True)

    # 6 角色与模块
    slide = header(prs, "五、角色与功能模块", "三端一体")
    columns = [
        ("学生端（小程序）", ["登录与家长关联", "今日任务与练习", "知识卡片与资料", "拍照/语音辅导",
                          "图文错题本", "宠物养成", "积分与徽章", "学习统计"]),
        ("家长端（小程序）", ["PIN 进入", "监护同意与档案", "任务模板（次日生效）", "统计概览",
                          "学习总结（AI）", "辅导摘要", "内容反馈", "自建题投稿"]),
        ("管理后台（Web）", ["管理员登录", "题库审核/上下架", "AI 出题草稿", "知识点与资料",
                         "规则配置", "徽章与外观", "反馈处理", "AI 与审计日志"]),
    ]
    for index, (title, items) in enumerate(columns):
        left = Inches(0.6) + Inches(4.15) * index
        rect(slide, left, Inches(1.3), Inches(3.95), Inches(5.1), LIGHT, radius=True)
        rect(slide, left, Inches(1.3), Inches(3.95), Inches(0.55), PRIMARY, radius=True)
        text_box(slide, left, Inches(1.38), Inches(3.95), Inches(0.4), [title], 16, WHITE, True,
                 PP_ALIGN.CENTER)
        text_box(slide, left + Inches(0.3), Inches(2.0), Inches(3.4), Inches(4.2),
                 ["· " + item for item in items], 14, TEXT, spacing=1.55)

    # 7 数据库
    slide = header(prs, "六、数据库设计", "25 张表 · 无物理外键")
    groups = [
        ("账户 4", "账户、孩子档案、同意记录、家长 PIN"),
        ("内容 3", "知识点、学习资料、题库"),
        ("任务 4", "模板、模板知识点、每日任务、任务项"),
        ("判分与错题 2", "作答记录、错题本"),
        ("辅导 2", "辅导会话、辅导轮次（含原图/音频/转写）"),
        ("宠物 3", "宠物、互动日志、外观"),
        ("积分 4", "积分流水、徽章定义、孩子徽章、规则配置"),
        ("运营 3", "反馈、审计日志、AI 调用日志"),
    ]
    for index, (name, desc) in enumerate(groups):
        row, col = divmod(index, 4)
        left = Inches(0.6) + Inches(3.15) * col
        top = Inches(1.3) + Inches(1.55) * row
        card(slide, left, top, Inches(3.0), Inches(1.35), name, [desc])
    text_box(slide, Inches(0.6), Inches(4.65), Inches(12.2), Inches(1.8),
             ["关键约定：",
              "· 禁止物理外键，关联由应用层校验；业务唯一值建唯一约束（如 child_id + task_date）",
              "· 时间统一 UTC 存储，业务日按 Asia/Shanghai 换算；积分流水与余额可反推核对",
              "· 幂等键唯一约束兜底，奖励、徽章、作答重复请求只生效一次"],
             14, TEXT, spacing=1.35)

    # 8 双通道 OCR
    slide = header(prs, "七、关键实现① 双通道识题", "VLM + OCR 交叉校验")
    rect(slide, Inches(0.7), Inches(1.4), Inches(3.2), Inches(1.3), ACCENT, radius=True)
    text_box(slide, Inches(0.7), Inches(1.55), Inches(3.2), Inches(0.4), ["结构化 VLM"], 16, WHITE,
             True, PP_ALIGN.CENTER)
    text_box(slide, Inches(0.7), Inches(2.05), Inches(3.2), Inches(0.5), ["题干/数字/符号/手写"],
             12, RGBColor(0xE6, 0xEE, 0xF8), align=PP_ALIGN.CENTER)
    rect(slide, Inches(0.7), Inches(3.0), Inches(3.2), Inches(1.3), GREEN, radius=True)
    text_box(slide, Inches(0.7), Inches(3.15), Inches(3.2), Inches(0.4), ["独立 OCR 通道"], 16, WHITE,
             True, PP_ALIGN.CENTER)
    text_box(slide, Inches(0.7), Inches(3.65), Inches(3.2), Inches(0.5), ["只抄写、不解释"], 12,
             RGBColor(0xE8, 0xF3, 0xE8), align=PP_ALIGN.CENTER)
    rect(slide, Inches(4.5), Inches(2.05), Inches(2.3), Inches(0.55), PRIMARY, radius=True)
    text_box(slide, Inches(4.5), Inches(2.15), Inches(2.3), Inches(0.4), ["数字集合比对"], 13, WHITE,
             True, PP_ALIGN.CENTER)
    states = [
        ("matched", "两通道一致 → 结果可信", GREEN),
        ("mismatch", "数字不一致 → 标记不确定，提示重拍/手改", ORANGE),
        ("unavailable", "OCR 失败 → 不影响主链路", MUTED),
    ]
    for index, (code, desc, color) in enumerate(states):
        top = Inches(2.95) + Inches(0.78) * index
        rect(slide, Inches(7.1), top, Inches(1.55), Inches(0.55), color, radius=True)
        text_box(slide, Inches(7.1), top + Inches(0.11), Inches(1.55), Inches(0.4), [code], 12, WHITE,
                 True, PP_ALIGN.CENTER)
        text_box(slide, Inches(8.8), top + Inches(0.1), Inches(4.0), Inches(0.45), [desc], 13, TEXT)
    text_box(slide, Inches(4.5), Inches(5.3), Inches(8.2), Inches(1.3),
             ["为什么这样做：单次结构化输出会把错读“藏”进 JSON；OCR 通道只抄原文，两条通道互为证据。",
              "实测：识图约 2 秒（OCR 热态 0.2 秒），标准样图数字交叉校验一致。"],
             13, MUTED, spacing=1.3)

    # 9 LangChain
    slide = header(prs, "八、关键实现② LangChain 编排", "检索 / 提示 / 总结")
    card(slide, Inches(0.6), Inches(1.3), Inches(3.9), Inches(2.6), "RAG 混合检索",
         ["Milvus 稠密向量 + BM25 中文稀疏召回", "只索引“已审核”的学习资料",
          "命中 top1：口诀/厘米/不退位减法 3/3"])
    card(slide, Inches(4.72), Inches(1.3), Inches(3.9), Inches(2.6), "分步提示",
         ["LangChain + 本地 Ollama 生成 1–3 步", "系统提示词：不给最终答案、不用负面表达",
          "失败降级题库解析并标记 is_degraded"])
    card(slide, Inches(8.84), Inches(1.3), Inches(3.9), Inches(2.6), "学习总结 / AI 出题",
         ["家长端总结：统计口径固定，模型生成，失败降级规则版",
          "AI 出题只产草稿，复用人工录入校验，审核后才入库"])
    rect(slide, Inches(0.6), Inches(4.2), Inches(12.1), Inches(2.0), LIGHT, radius=True)
    text_box(slide, Inches(0.95), Inches(4.45), Inches(11.5), Inches(1.5),
             ["可替换与可降级：",
              "· providers 层统一 OpenAI 兼容接口，本地 Ollama 与云端 DashScope 只改配置",
              "· 统一 AIUnavailable 异常 → 业务层降级，不阻塞作答、判分与奖励",
              "· 默认零云端费用：本轮云端调用 0 次"], 14, TEXT, spacing=1.35)

    # 10 安全
    slide = header(prs, "九、关键实现③ 规则边界与安全", "AI 不碰判分")
    items = [
        ("判分", "标准答案/规则；单位归一、约等于容差；首答错误进错题"),
        ("幂等", "Idempotency-Key + 唯一约束；重复提交/领奖只生效一次"),
        ("上限", "每日积分 100、辅导 5 次，后台可配；规则值非法直接拒绝"),
        ("权限", "三角色 token 隔离；跨家庭 403 并写审计"),
        ("限流", "登录/PIN/上传/讲解 10 次/分，语音 20 次/分，超限 429"),
        ("内容", "家长题目/反馈敏感词拦截；AI 内容只出草稿"),
    ]
    for index, (name, desc) in enumerate(items):
        row, col = divmod(index, 3)
        left = Inches(0.6) + Inches(4.15) * col
        top = Inches(1.35) + Inches(1.75) * row
        rect(slide, left, top, Inches(3.9), Inches(1.5), LIGHT, radius=True)
        text_box(slide, left + Inches(0.25), top + Inches(0.15), Inches(3.4), Inches(0.4), [name], 17,
                 PRIMARY, True)
        text_box(slide, left + Inches(0.25), top + Inches(0.65), Inches(3.45), Inches(0.7), [desc], 12,
                 MUTED, spacing=1.2)

    # 11 测试
    slide = header(prs, "十、系统测试结果", "2026-12-05 自动化回归")
    rows = [
        ("pytest 单元测试", "32", "32 passed"),
        ("接口只读契约", "12", "12/12 PASS"),
        ("越权与幂等", "8", "8/8 PASS"),
        ("任务生命周期", "19", "19/19 PASS"),
        ("契约细节", "12", "12/12 PASS"),
        ("数据一致性", "7 组", "异常 0"),
        ("本地多模态", "4 项", "整体 PASS"),
    ]
    top = Inches(1.3)
    rect(slide, Inches(0.6), top, Inches(2.9), Inches(0.45), PRIMARY)
    rect(slide, Inches(3.5), top, Inches(1.2), Inches(0.45), PRIMARY)
    rect(slide, Inches(4.7), top, Inches(2.4), Inches(0.45), PRIMARY)
    text_box(slide, Inches(0.6), top + Inches(0.06), Inches(2.9), Inches(0.35), ["检查项"], 12, WHITE,
             True, PP_ALIGN.CENTER)
    text_box(slide, Inches(3.5), top + Inches(0.06), Inches(1.2), Inches(0.35), ["数量"], 12, WHITE,
             True, PP_ALIGN.CENTER)
    text_box(slide, Inches(4.7), top + Inches(0.06), Inches(2.4), Inches(0.35), ["结果"], 12, WHITE,
             True, PP_ALIGN.CENTER)
    for index, (name, count, result) in enumerate(rows):
        y = top + Inches(0.45) * (index + 1)
        fill = LIGHT if index % 2 == 0 else WHITE
        rect(slide, Inches(0.6), y, Inches(6.5), Inches(0.45), fill)
        text_box(slide, Inches(0.75), y + Inches(0.06), Inches(2.7), Inches(0.35), [name], 12)
        text_box(slide, Inches(3.5), y + Inches(0.06), Inches(1.2), Inches(0.35), [count], 12,
                 align=PP_ALIGN.CENTER)
        text_box(slide, Inches(4.7), y + Inches(0.06), Inches(2.4), Inches(0.35), [result], 12, GREEN,
                 True, PP_ALIGN.CENTER)
    card(slide, Inches(7.5), Inches(1.3), Inches(5.2), Inches(2.1), "缺陷与修复",
         ["首轮 2 个 P1：跨天任务可补做补领、题目下架导致任务卡死",
          "共 16 个缺陷（P1×2、P2×4、P3×10）全部修复并补回归用例"])
    card(slide, Inches(7.5), Inches(3.6), Inches(5.2), Inches(2.1), "成本与边界",
         ["云端调用 0 次、费用 0 元（默认全本地）",
          "真机、付费 ASR/云端 VLM/TTS、真实浏览器 UI、学生易用性未验证"])

    # 12 不足与展望
    slide = header(prs, "十一、不足与展望", "如实说明")
    card(slide, Inches(0.6), Inches(1.3), Inches(5.9), Inches(4.9), "当前不足",
         ["· 真机（微信开发者工具/手机）未适配验证",
          "· 付费云端链路（ASR/云端 VLM/TTS）未实测",
          "· 真实浏览器 UI 交互未验证（环境限制）",
          "· 学生易用性测试未组织",
          "· 限流为单实例内存实现；无队列与缓存",
          "· 音频时长仅支持 WAV/M4A 解析"], )
    card(slide, Inches(6.8), Inches(1.3), Inches(5.9), Inches(4.9), "后续方向",
         ["· 真机适配与正式 AppID/HTTPS 部署",
          "· 独立 OCR 引擎作为第三通道",
          "· Redis 限流、任务队列、可观测性指标",
          "· 离线缓存与骨架屏，弱网体验优化",
          "· 多学科扩展（语文/英语/阅读）",
          "· 学生小规模试用与迭代"], )

    # 13 结束
    slide = new_slide(prs)
    rect(slide, 0, 0, W, H, PRIMARY)
    rect(slide, 0, Inches(3.55), W, Inches(0.06), ACCENT)
    text_box(slide, Inches(0.9), Inches(2.2), Inches(11.5), Inches(1.0), ["感谢各位老师指导"], 44, WHITE,
             True, PP_ALIGN.CENTER)
    text_box(slide, Inches(0.9), Inches(3.85), Inches(11.5), Inches(0.6),
             ["请批评指正 · 数据均可复现（仓库 docs/ 下有测试报告与用例表）"], 18,
             RGBColor(0xC9, 0xD6, 0xE8), align=PP_ALIGN.CENTER)
    return prs


def delete_slides(prs, indexes: list[int]) -> None:
    """按 0 基索引删除幻灯片（保留其余页与备注）。"""
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    sld_id_list = prs.slides._sldIdLst
    ids = list(sld_id_list)
    for index in sorted(indexes, reverse=True):
        sld_id = ids[index]
        rel_id = sld_id.get(rel_ns)
        if rel_id:
            prs.part.drop_rel(rel_id)
        sld_id_list.remove(sld_id)


def main() -> None:
    prs = build()
    for slide, note in zip(prs.slides, SPEAKER_NOTES):
        slide.notes_slide.notes_text_frame.text = note
    prs.save(OUT)

    # 5 分钟精简版：保留 封面、背景、研究内容、双闭环、双通道识题、测试结果、不足、结束
    short = build()
    for slide, note in zip(short.slides, SPEAKER_NOTES):
        slide.notes_slide.notes_text_frame.text = note
    delete_slides(short, [3, 5, 6, 8, 9])
    short.save(OUT_SHORT)

    check = Presentation(OUT)
    print(f"output = {OUT}")
    print(f"slides = {len(check.slides)}, size = {check.slide_width.inches:.2f}x{check.slide_height.inches:.2f} in")
    for index, slide in enumerate(check.slides, start=1):
        texts = [shape.text_frame.text.splitlines()[0] for shape in slide.shapes
                 if shape.has_text_frame and shape.text_frame.text.strip()]
        notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        print(f"  {index:02d}: {texts[0] if texts else '(shapes only)'} | notes={len(notes)} 字")

    short_check = Presentation(OUT_SHORT)
    print(f"short output = {OUT_SHORT}")
    print(f"short slides = {len(short_check.slides)}")


if __name__ == "__main__":
    main()