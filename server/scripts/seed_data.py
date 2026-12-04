"""演示种子数据：管理员、知识点、规则配置、宠物外观、徽章、演示题目。

运行：cd server && uv run python scripts/seed_data.py
可重复执行：按唯一键更新；题目仅在 question 表为空时插入。
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from app.core.security import hash_secret
from app.infra.database import AsyncSessionFactory, close_database
from app.core.logging import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin@123"

KNOWLEDGE_POINTS = [
    ("add100", "100以内加减", "两位数加减法，含进位与退位。", 1),
    ("mul", "表内乘除", "2–9 的乘法口诀与对应除法。", 2),
    ("length", "长度单位", "厘米和米的认识与换算。", 3),
    ("time", "认识时间", "整时、半时与时分关系。", 4),
]

KNOWLEDGE_MATERIALS = [
    (
        "add100",
        "100 以内加减法小卡片",
        "1. 相同数位对齐，从个位算起。\n"
        "2. 个位相加满 10，向十位进 1。\n"
        "3. 个位不够减，向十位借 1 当 10。\n\n"
        "例：28 − 9 = 19",
    ),
    (
        "mul",
        "表内乘除小卡片",
        "1. 先背熟 2–9 的乘法口诀。\n"
        "2. 口诀：六七四十二，所以 6 × 7 = 42。\n"
        "3. 除法想乘法：48 ÷ 6，想六八四十八，所以得 8。",
    ),
    (
        "length",
        "长度单位小卡片",
        "1. 量短的东西用厘米（cm）。\n"
        "2. 量长的东西用米（m）。\n"
        "3. 1 米 = 100 厘米。\n\n"
        "例：铅笔长约 18 厘米，门高约 2 米。",
    ),
    (
        "time",
        "认识时间小卡片",
        "1. 分针指向 12，是整时。\n"
        "2. 时针走一大格是 1 时，分针走一圈是 60 分。\n"
        "3. 1 时 = 60 分。\n\n"
        "例：时针指向 3，分针指向 12，是 3:00。",
    ),
]

RULE_CONFIGS = [
    ("reward", "reward.base_points", 30, "完成全部任务的基础奖励"),
    ("reward", "reward.extra_tier_a_threshold", 0.9, "额外奖励 A 档首答正确率下限"),
    ("reward", "reward.extra_tier_a_points", 20, "A 档积分"),
    ("reward", "reward.extra_tier_b_threshold", 0.7, "额外奖励 B 档首答正确率下限"),
    ("reward", "reward.extra_tier_b_points", 10, "B 档积分"),
    ("reward", "reward.daily_points_cap", 100, "每日积分上限"),
    ("tutoring", "tutoring.daily_limit_value", 5, "每日辅导上限数值"),
    ("tutoring", "tutoring.daily_limit_unit", "session", "辅导计数单位"),
    ("tutoring", "tutoring.max_follow_up_rounds", 3, "单次辅导最多追问轮次"),
    ("tutoring", "tutoring.max_audio_seconds", 30, "单次录音上限（秒）"),
    ("pet", "pet.default_name", "团团", "宠物默认名字（家长未自定义时使用）"),
    ("pet", "pet.growth_stage_1_threshold", 50, "进入成年所需成长值"),
    ("pet", "pet.growth_stage_2_threshold", 120, "进入完全体所需成长值"),
    ("pet", "pet.feed_points_cost", 10, "喂养消耗积分"),
    ("pet", "pet.feed_growth_value", 12, "喂养增加成长值"),
    ("pet", "pet.touch_growth_value", 2, "抚摸增加成长值"),
]

PET_SKINS = [
    ("none", "原样", "", 1),
    ("halo", "光环", "pets/accessories/halo.png", 2),
]

# 宠物三阶段形象素材（相对小程序 static 目录的路径）
PET_STAGE_ASSETS = [
    (1, "pets/dragon/s1.png"),
    (2, "pets/dragon/s2.png"),
    (3, "pets/dragon/s3.png"),
]

BADGES = [
    (
        "first_task",
        "第一次完成",
        "完成第一次每日任务",
        {"type": "task_completed_count", "operator": ">=", "value": 1},
        10,
        1,
    ),
    (
        "ten_tasks",
        "坚持十天",
        "累计完成 10 天每日任务",
        {"type": "task_completed_count", "operator": ">=", "value": 10},
        30,
        2,
    ),
    (
        "growth_stage_2",
        "一起长大",
        "宠物进入成年",
        {"type": "pet_stage", "operator": ">=", "value": 2},
        20,
        3,
    ),
]

# (知识点 code, 题型, 难度, 题干, 选项, 标准答案, 解析, 仅辅导)
QUESTIONS = [
    ("add100", "oral", 2, "28 − 9 = ?", None, "19",
     "个位 8 不够减 9，向十位借 1 当 10：18 − 9 = 9，十位剩下 1，所以是 19。", 0),
    ("add100", "oral", 2, "47 + 25 = ?", None, "72",
     "个位 7 + 5 = 12，写 2 向十位进 1；十位 4 + 2 + 1 = 7，所以是 72。", 0),
    ("add100", "choice", 2, "下面哪个算式的结果是 60？",
     {"A": "32 + 28", "B": "45 + 16", "C": "70 − 5", "D": "28 + 22"}, "A",
     "32 + 28 = 60；45 + 16 = 61；70 − 5 = 65；28 + 22 = 50。", 0),
    ("add100", "judge", 2, "56 − 27 = 29", None, "true",
     "56 − 27：个位 6 不够减 7，借 1 得 16 − 7 = 9；十位 4 − 2 = 2，所以是 29，正确。", 0),
    ("add100", "vertical", 3, "竖式计算：63 − 28 = ?", None, "35",
     "个位 3 不够减 8，向十位借 1：13 − 8 = 5；十位 5 − 2 = 3，所以是 35。", 0),
    ("add100", "application", 2, "小明有 28 颗糖，给了弟弟 9 颗，还剩多少颗？", None, "19",
     "用总数减去给出去的：28 − 9 = 19（颗）。", 1),

    ("mul", "oral", 1, "6 × 7 = ?", None, "42", "六七四十二。", 0),
    ("mul", "oral", 1, "48 ÷ 6 = ?", None, "8", "六八四十八，所以 48 ÷ 6 = 8。", 0),
    ("mul", "choice", 2, "下面哪道题的得数是 8？",
     {"A": "2 × 5", "B": "24 ÷ 3", "C": "4 × 3", "D": "18 ÷ 3"}, "B",
     "24 ÷ 3 = 8；2 × 5 = 10；4 × 3 = 12；18 ÷ 3 = 6。", 0),
    ("mul", "judge", 1, "5 × 8 = 40", None, "true", "五八四十，正确。", 0),
    ("mul", "vertical", 2, "竖式计算：7 × 8 = ?", None, "56", "七八五十六。", 0),

    ("length", "choice", 2, "一支铅笔大约长 18（ ）。",
     {"A": "厘米", "B": "米", "C": "分米"}, "A",
     "铅笔比较短，用厘米作单位，18 厘米接近一支铅笔的长度。", 0),
    ("length", "choice", 2, "教室的门高约 2（ ）。",
     {"A": "厘米", "B": "米", "C": "分米"}, "B",
     "门比较高，用米作单位，2 米接近教室门的高度。", 0),
    ("length", "judge", 1, "1 米 = 100 厘米", None, "true",
     "米和厘米的进率是 100，1 米 = 100 厘米。", 0),
    ("length", "oral", 2, "3 米 = （ ）厘米", None, "300",
     "1 米 = 100 厘米，3 米就是 3 个 100 厘米，等于 300 厘米。", 0),
    ("length", "choice", 3, "下面哪个长度最短？",
     {"A": "1 米", "B": "80 厘米", "C": "1 米 20 厘米"}, "B",
     "1 米 = 100 厘米；1 米 20 厘米 = 120 厘米；80 厘米最短。", 0),

    ("time", "choice", 2, "时针指向 3，分针指向 12，是（ ）。",
     {"A": "3:00", "B": "12:15", "C": "3:30"}, "A",
     "分针指向 12 表示整时，时针指向 3，就是 3:00。", 0),
    ("time", "choice", 1, "1 时 = （ ）分",
     {"A": "30", "B": "60", "C": "100"}, "B",
     "时针走一大格是 1 时，分针正好走一圈，是 60 分。", 0),
    ("time", "judge", 2, "分针走一圈，时针走一大格。", None, "true",
     "分针走一圈是 60 分，也就是 1 时，时针正好走一大格。", 0),
    ("time", "oral", 2, "从 8:00 到 10:00，经过了（ ）小时。", None, "2",
     "10 − 8 = 2，经过了 2 小时。", 0),
]


async def seed() -> None:
    async with AsyncSessionFactory() as session:
        # 1. 管理员
        await session.execute(
            text(
                """
                INSERT INTO admin_user (username, password_hash, display_name, status)
                VALUES (:username, :password_hash, :display_name, 'active')
                ON DUPLICATE KEY UPDATE
                  password_hash = :password_hash,
                  display_name = :display_name
                """
            ),
            {
                "username": ADMIN_USERNAME,
                "password_hash": hash_secret(ADMIN_PASSWORD),
                "display_name": "管理员",
            },
        )
        admin_id = (
            await session.execute(
                text("SELECT id FROM admin_user WHERE username = :username"),
                {"username": ADMIN_USERNAME},
            )
        ).scalar_one()

        # 2. 知识点
        for code, name, description, sort_order in KNOWLEDGE_POINTS:
            await session.execute(
                text(
                    """
                    INSERT INTO knowledge_point (code, name, description, sort_order, status)
                    VALUES (:code, :name, :description, :sort_order, 'active')
                    ON DUPLICATE KEY UPDATE
                      name = :name,
                      description = :description,
                      sort_order = :sort_order
                    """
                ),
                {
                    "code": code,
                    "name": name,
                    "description": description,
                    "sort_order": sort_order,
                },
            )

        # 2.1 学习资料（仅在为空时插入）
        material_count = (
            await session.execute(text("SELECT COUNT(*) FROM knowledge_material"))
        ).scalar_one()
        if material_count == 0:
            kp_ids = {
                row.code: row.id
                for row in (
                    await session.execute(text("SELECT id, code FROM knowledge_point"))
                ).all()
            }
            for code, title, content in KNOWLEDGE_MATERIALS:
                await session.execute(
                    text(
                        """
                        INSERT INTO knowledge_material
                          (knowledge_point_id, title, content, status, version,
                           reviewed_by_admin_id, reviewed_at, index_status)
                        VALUES
                          (:kp_id, :title, :content, 'approved', 1,
                           :admin_id, NOW(3), 'pending')
                        """
                    ),
                    {
                        "kp_id": kp_ids[code],
                        "title": title,
                        "content": content,
                        "admin_id": admin_id,
                    },
                )
            logger.info(f"已插入 {len(KNOWLEDGE_MATERIALS)} 条学习资料")
        else:
            logger.info(f"学习资料已有 {material_count} 条，跳过资料种子")

        # 3. 规则配置
        for group, key, value, description in RULE_CONFIGS:
            await session.execute(
                text(
                    """
                    INSERT INTO rule_config
                      (config_group, config_key, config_value, description, updated_by_admin_id)
                    VALUES (:group, :key, :value, :description, :admin_id)
                    ON DUPLICATE KEY UPDATE
                      config_value = :value,
                      description = :description
                    """
                ),
                {
                    "group": group,
                    "key": key,
                    "value": json.dumps(value, ensure_ascii=False),
                    "description": description,
                    "admin_id": admin_id,
                },
            )

        # 4. 宠物外观
        for code, name, asset_path, sort_order in PET_SKINS:
            await session.execute(
                text(
                    """
                    INSERT INTO pet_skin (code, name, asset_path, status, sort_order)
                    VALUES (:code, :name, :asset_path, 'active', :sort_order)
                    ON DUPLICATE KEY UPDATE
                      name = :name,
                      asset_path = :asset_path,
                      sort_order = :sort_order
                    """
                ),
                {
                    "code": code,
                    "name": name,
                    "asset_path": asset_path,
                    "sort_order": sort_order,
                },
            )

        # 5. 宠物三阶段形象素材
        for stage, asset_path in PET_STAGE_ASSETS:
            await session.execute(
                text(
                    """
                    INSERT INTO pet_stage_asset (stage, asset_path)
                    VALUES (:stage, :asset_path)
                    ON DUPLICATE KEY UPDATE asset_path = :asset_path
                    """
                ),
                {"stage": stage, "asset_path": asset_path},
            )

        # 6. 徽章
        for code, name, description, condition, reward_points, sort_order in BADGES:
            await session.execute(
                text(
                    """
                    INSERT INTO badge_def
                      (code, name, description, condition_json, reward_points, status, sort_order)
                    VALUES
                      (:code, :name, :description, :condition, :reward_points, 'active', :sort_order)
                    ON DUPLICATE KEY UPDATE
                      name = :name,
                      description = :description,
                      condition_json = :condition,
                      reward_points = :reward_points,
                      sort_order = :sort_order
                    """
                ),
                {
                    "code": code,
                    "name": name,
                    "description": description,
                    "condition": json.dumps(condition, ensure_ascii=False),
                    "reward_points": reward_points,
                    "sort_order": sort_order,
                },
            )

        # 6. 演示题目（仅当题库为空时插入，避免覆盖后续导入的真实题库）
        question_count = (
            await session.execute(text("SELECT COUNT(*) FROM question"))
        ).scalar_one()
        if question_count == 0:
            kp_ids = {
                row.code: row.id
                for row in (
                    await session.execute(text("SELECT id, code FROM knowledge_point"))
                ).all()
            }
            for code, qtype, difficulty, stem, options, answer, explanation, tutoring_only in QUESTIONS:
                await session.execute(
                    text(
                        """
                        INSERT INTO question
                          (knowledge_point_id, question_type, difficulty, stem, options_json,
                           standard_answer, explanation, tutoring_only, status, version,
                           created_by_admin_id, reviewed_by_admin_id, reviewed_at)
                        VALUES
                          (:kp_id, :qtype, :difficulty, :stem, :options,
                           :answer, :explanation, :tutoring_only, 'approved', 1,
                           :admin_id, :admin_id, NOW(3))
                        """
                    ),
                    {
                        "kp_id": kp_ids[code],
                        "qtype": qtype,
                        "difficulty": difficulty,
                        "stem": stem,
                        "options": json.dumps(options, ensure_ascii=False) if options else None,
                        "answer": answer,
                        "explanation": explanation,
                        "tutoring_only": tutoring_only,
                        "admin_id": admin_id,
                    },
                )
            logger.info(f"已插入 {len(QUESTIONS)} 道演示题目")
        else:
            logger.info(f"题库已有 {question_count} 题，跳过题目种子")

        await session.commit()

    await close_database()
    logger.info(
        "种子完成：管理员 %s / 密码 %s；知识点 %d；规则 %d；外观 %d；徽章 %d",
        ADMIN_USERNAME,
        ADMIN_PASSWORD,
        len(KNOWLEDGE_POINTS),
        len(RULE_CONFIGS),
        len(PET_SKINS),
        len(BADGES),
    )


if __name__ == "__main__":
    asyncio.run(seed())
