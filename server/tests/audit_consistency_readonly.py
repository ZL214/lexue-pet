"""只读一致性审计：积分/成长/错题/任务/作答/题库/资料索引。

仅执行 SELECT，不写库、不启动服务。
运行：cd server && python -X utf8 tests/audit_consistency_readonly.py
"""

import asyncio
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from app.infra.database import AsyncSessionFactory, close_database

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FAILS: list[str] = []


def mark(ok: bool, label: str, detail: str) -> None:
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {label}: {detail}")
    if not ok:
        FAILS.append(f"{label} -> {detail}")


def number(value, fallback=None):
    if value is None:
        return fallback
    if isinstance(value, Decimal):
        return int(value)
    if isinstance(value, dict):
        return number(value.get("value"), fallback)
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


async def fetch(session, sql: str, **params):
    assert sql.lstrip().upper().startswith("SELECT"), "只允许 SELECT"
    return (await session.execute(text(sql), params)).mappings().all()


async def check_points(session) -> None:
    print("\n=== 1. 积分流水 ===")
    children = [int(r["id"]) for r in await fetch(session, "SELECT id FROM child_profile ORDER BY id")]
    ledger = await fetch(
        session,
        "SELECT child_id, id, change_amount, balance_after FROM point_ledger ORDER BY child_id, id",
    )
    by_child: dict[int, list] = {}
    for row in ledger:
        by_child.setdefault(int(row["child_id"]), []).append(row)
    if not ledger:
        print("[无数据，未验证] point_ledger 为空，所有 child 余额按 0 处理")
    bad: list[str] = []
    for child_id in children:
        running = 0
        bad_rows = 0
        first = None
        for row in by_child.get(child_id, []):
            running += int(row["change_amount"])
            if int(row["balance_after"]) != running:
                bad_rows += 1
                if first is None:
                    first = (row["id"], running, int(row["balance_after"]))
        rows = by_child.get(child_id, [])
        last = int(rows[-1]["balance_after"]) if rows else 0
        if bad_rows or last != running:
            diff = last - running
            bad.append(
                f"child {child_id}: 流水 {len(rows)} 条, 错行 {bad_rows}, "
                f"首偏差(ledger_id={first[0]}, 期望 {first[1]}, 实际 {first[2]})" if first else
                f"child {child_id}: 最终余额 期望 {running}, 实际 {last}, 差 {diff}"
            )
    extra = sorted(set(by_child) - set(children))
    mark(not bad, "逐行 balance_after / 最终余额", f"children={len(children)}, 有流水={len(by_child)}, 不一致={len(bad)}")
    for item in bad[:20]:
        print("  -", item)
    if extra:
        print(f"  [WARN] 流水存在但 child_profile 无此 child: {extra}")
    zero = [c for c in children if c not in by_child]
    if zero:
        print(f"  无流水 child（余额按 0，PASS）: {zero}")


async def check_pet(session) -> None:
    print("\n=== 2. 宠物成长 ===")
    pets = await fetch(
        session,
        """
        SELECT p.id, p.child_id, p.growth_value, p.stage,
               COALESCE(SUM(l.growth_delta), 0) AS delta_sum
        FROM pet p LEFT JOIN pet_action_log l ON l.pet_id = p.id
        GROUP BY p.id, p.child_id, p.growth_value, p.stage ORDER BY p.id
        """,
    )
    cfg = await fetch(
        session,
        "SELECT config_key, config_value FROM rule_config WHERE config_key IN "
        "('pet.growth_stage_1_threshold','pet.growth_stage_2_threshold')",
    )
    values = {r["config_key"]: number(r["config_value"]) for r in cfg}
    s1 = values.get("pet.growth_stage_1_threshold", 50) or 50
    s2 = values.get("pet.growth_stage_2_threshold", 120) or 120
    if not pets:
        print("[无数据，未验证] pet 为空")
        return
    growth_bad, stage_bad, lower = [], [], []
    for p in pets:
        gv, delta, stage = int(p["growth_value"]), int(p["delta_sum"]), int(p["stage"])
        exp_stage = 3 if gv >= s2 else 2 if gv >= s1 else 1
        if gv != delta:
            growth_bad.append(f"pet {p['id']} child {p['child_id']}: growth_value={gv} 期望={delta}")
        if stage != exp_stage:
            stage_bad.append(f"pet {p['id']} child {p['child_id']}: stage={stage} 期望={exp_stage} (growth={gv})")
            if stage < exp_stage:
                lower.append(p["id"])
    mark(not growth_bad, "growth_value = SUM(growth_delta)", f"pets={len(pets)}, 阈值({s1}/{s2}), 不一致={len(growth_bad)}")
    for item in growth_bad[:20]:
        print("  -", item)
    mark(not stage_bad, "stage 与阈值一致", f"不一致={len(stage_bad)}")
    for item in stage_bad[:20]:
        print("  -", item)
    if stage_bad and not lower:
        print("  [备注] 全部为 stage 高于阈值推导值，符合代码 max(stage, target) 单调语义，非降低异常")


async def check_wrong(session) -> None:
    print("\n=== 3. 错题 ===")
    total = (await fetch(session, "SELECT COUNT(*) c FROM wrong_question"))[0]["c"]
    if not total:
        print("[无数据，未验证] wrong_question 为空")
        return
    bad_first = await fetch(
        session,
        """
        SELECT wq.id, wq.child_id, wq.question_id, wq.first_answer_record_id,
               ar.id AS ar_id, ar.is_correct, ar.child_id AS ar_child, ar.question_id AS ar_q
        FROM wrong_question wq LEFT JOIN answer_record ar ON ar.id = wq.first_answer_record_id
        WHERE ar.id IS NULL OR ar.is_correct = 1
           OR ar.child_id <> wq.child_id OR ar.question_id <> wq.question_id
        ORDER BY wq.id
        """,
    )
    mark(not bad_first, "first_answer_record_id 指向错误作答", f"错题={total}, 异常={len(bad_first)}")
    for r in bad_first[:20]:
        reason = "记录不存在" if r["ar_id"] is None else f"is_correct={r['is_correct']}, child={r['ar_child']}, q={r['ar_q']}"
        print(f"  - wq {r['id']} child {r['child_id']} first_answer={r['first_answer_record_id']}: {reason}")

    mastered = await fetch(
        session,
        """
        SELECT wq.id, wq.child_id, wq.question_id, wq.review_count,
               (SELECT COUNT(*) FROM answer_record ar
                WHERE ar.wrong_question_id = wq.id AND ar.is_correct = 1) AS correct_linked,
               (SELECT COUNT(*) FROM answer_record ar
                WHERE ar.child_id = wq.child_id AND ar.question_id = wq.question_id
                  AND ar.answer_source = 'review') AS review_total
        FROM wrong_question wq WHERE wq.status = 'mastered' ORDER BY wq.id
        """,
    )
    no_correct = [r for r in mastered if int(r["correct_linked"]) == 0 and int(r["review_total"]) == 0]
    rc_bad = []
    for r in mastered:
        if int(r["correct_linked"]) > 0 and int(r["correct_linked"]) != int(r["review_total"]):
            rc_bad.append(f"wq {r['id']} review_count={r['review_count']}, review作答={r['review_total']}")
    mark(not no_correct, "mastered 有正确复习记录", f"mastered={len(mastered)}, 无正确复习={len(no_correct)}")
    for r in no_correct[:20]:
        print(f"  - wq {r['id']} child {r['child_id']} review_count={r['review_count']}")
    if mastered:
        print(f"  review_count 与复习作答数交叉核对异常: {len(rc_bad)}")
        for item in rc_bad[:10]:
            print("  -", item)


async def check_tasks(session) -> None:
    print("\n=== 4. 任务 ===")
    tasks = await fetch(session, "SELECT COUNT(*) c FROM daily_task")
    if not tasks[0]["c"]:
        print("[无数据，未验证] daily_task 为空")
        return
    completed = await fetch(session, "SELECT COUNT(*) c FROM daily_task WHERE status='completed'")
    bad = await fetch(
        session,
        """
        SELECT dt.id, dt.child_id, COUNT(ti.id) AS items,
               SUM(CASE WHEN ti.status = 'pending' THEN 1 ELSE 0 END) AS pending,
               SUM(CASE WHEN ti.status NOT IN ('completed','skipped') THEN 1 ELSE 0 END) AS not_done
        FROM daily_task dt LEFT JOIN task_item ti ON ti.daily_task_id = dt.id
        WHERE dt.status = 'completed'
        GROUP BY dt.id, dt.child_id HAVING not_done > 0 ORDER BY dt.id
        """,
    )
    dup = await fetch(
        session,
        """
        SELECT daily_task_id, item_seq, COUNT(*) AS c
        FROM task_item GROUP BY daily_task_id, item_seq HAVING c > 1 ORDER BY daily_task_id, item_seq
        """,
    )
    mark(not bad, "completed 任务无未完成 item", f"daily_task={tasks[0]['c']}, completed={completed[0]['c']}, 异常任务={len(bad)}")
    for r in bad[:20]:
        print(f"  - dt {r['id']} child {r['child_id']}: items={r['items']}, pending={r['pending']}")
    mark(not dup, "task_item.item_seq 无重复", f"重复组={len(dup)}")
    for r in dup[:20]:
        print(f"  - dt {r['daily_task_id']} item_seq={r['item_seq']} 重复 {r['c']} 次")


async def check_answers(session) -> None:
    print("\n=== 5. 作答 ===")
    total = (await fetch(session, "SELECT COUNT(*) c FROM answer_record"))[0]["c"]
    if not total:
        print("[无数据，未验证] answer_record 为空")
        return
    dup = await fetch(
        session,
        """
        SELECT task_item_id, question_id, attempt_no, COUNT(*) AS c
        FROM answer_record GROUP BY task_item_id, question_id, attempt_no
        HAVING c > 1 ORDER BY c DESC LIMIT 50
        """,
    )
    mark(not dup, "(task_item,question,attempt_no) 唯一", f"作答={total}, 重复组={len(dup)}")
    for r in dup[:10]:
        print(f"  - item {r['task_item_id']} q {r['question_id']} attempt {r['attempt_no']}: {r['c']} 条")

    stats = await fetch(
        session,
        """
        SELECT
          (SELECT COUNT(*) FROM answer_record WHERE attempt_no = 1) AS first_attempts,
          (SELECT COUNT(DISTINCT task_item_id) FROM answer_record WHERE attempt_no = 1) AS first_items,
          (SELECT COUNT(*) FROM task_item) AS items,
          (SELECT COUNT(*) FROM task_item WHERE status = 'completed') AS done_items,
          (SELECT COUNT(*) FROM task_item WHERE status = 'skipped') AS skipped_items,
          (SELECT COUNT(*) FROM answer_record WHERE attempt_no > 1) AS retries,
          (SELECT COUNT(*) FROM task_item ti WHERE ti.status='completed'
             AND NOT EXISTS (SELECT 1 FROM answer_record ar WHERE ar.task_item_id=ti.id AND ar.attempt_no=1)
          ) AS done_without_first
        """,
    )
    s = stats[0]
    anomal = int(s["done_without_first"]) > 0
    mark(not anomal, "首答数与完成 item 数", 
         f"首答={s['first_attempts']}(覆盖 item={s['first_items']}), item={s['items']}, "
         f"completed={s['done_items']}, skipped={s['skipped_items']}, 重答={s['retries']}, "
         f"completed 无首答={s['done_without_first']}")
    if anomal:
        print(f"  - completed 但无 attempt_no=1 记录的 task_item 数={s['done_without_first']}")


async def check_questions(session) -> None:
    print("\n=== 6. 题库 ===")
    status = await fetch(session, "SELECT status, COUNT(*) c FROM question GROUP BY status ORDER BY c DESC")
    source = await fetch(
        session,
        """
        SELECT CASE WHEN created_by_parent_id IS NOT NULL THEN 'parent'
                    WHEN created_by_admin_id IS NULL THEN 'generated'
                    ELSE 'admin' END AS source, COUNT(*) c
        FROM question GROUP BY source ORDER BY c DESC
        """,
    )
    stems = await fetch(
        session,
        "SELECT COUNT(*) grp, COALESCE(SUM(c),0) rows_ FROM "
        "(SELECT stem, COUNT(*) c FROM question GROUP BY stem HAVING COUNT(*) > 1) t",
    )
    total = sum(int(r["c"]) for r in status)
    approved = next((int(r["c"]) for r in status if r["status"] == "approved"), 0)
    src = {r["source"]: int(r["c"]) for r in source}
    print(f"  总数={total}, 状态分布={ {r['status']: int(r['c']) for r in status} }")
    print(f"  approved={approved}（预期约 412）")
    print(f"  来源分布 admin={src.get('admin', 0)}, parent={src.get('parent', 0)}, generated={src.get('generated', 0)}")
    print(f"  重复题干组={stems[0]['grp']}, 涉及行={int(stems[0]['rows_'])}, 冗余行={int(stems[0]['rows_']) - int(stems[0]['grp'])}")
    mark(400 <= total <= 430, "题目总量约 415", f"实际={total}")
    mark(approved >= 400, "approved 约 412", f"实际={approved}")
    if int(stems[0]["grp"]):
        top = await fetch(
            session,
            "SELECT stem, COUNT(*) c FROM question GROUP BY stem HAVING c > 1 ORDER BY c DESC, stem LIMIT 5",
        )
        for r in top:
            tip = (r["stem"] or "").replace("\n", " ")[:40]
            print(f"  - x{r['c']}: {tip}")


async def check_materials(session) -> None:
    print("\n=== 7. 资料索引 ===")
    rows = await fetch(
        session,
        "SELECT status, index_status, COUNT(*) c FROM knowledge_material GROUP BY status, index_status",
    )
    if not rows:
        print("[无数据，未验证] knowledge_material 为空")
        return
    by_status: dict[str, int] = {}
    by_index: dict[str, int] = {}
    for r in rows:
        by_status[r["status"]] = by_status.get(r["status"], 0) + int(r["c"])
        by_index[r["index_status"]] = by_index.get(r["index_status"], 0) + int(r["c"])
    gap = await fetch(
        session,
        """
        SELECT id, status, index_status FROM knowledge_material
        WHERE (status = 'approved' AND index_status <> 'indexed')
           OR (status <> 'approved' AND index_status = 'indexed')
        ORDER BY id
        """,
    )
    approved = by_status.get("approved", 0)
    indexed = by_index.get("indexed", 0)
    print(f"  status={by_status}")
    print(f"  index_status={by_index}")
    print(f"  approved={approved}, indexed={indexed}, 差={approved - indexed}")
    mark(not gap, "approved 与 indexed 配对", f"差异行={len(gap)}")
    for r in gap[:20]:
        print(f"  - material {r['id']}: status={r['status']}, index_status={r['index_status']}")


async def main() -> None:
    try:
        async with AsyncSessionFactory() as session:
            await check_points(session)
            await check_pet(session)
            await check_wrong(session)
            await check_tasks(session)
            await check_answers(session)
            await check_questions(session)
            await check_materials(session)
    finally:
        await close_database()
    print("\n=== 汇总 ===")
    print(f"异常项: {len(FAILS)}")
    for item in FAILS:
        print(" -", item)


if __name__ == "__main__":
    asyncio.run(main())
