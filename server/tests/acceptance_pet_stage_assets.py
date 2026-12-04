"""宠物三阶段形象 + 光环配饰验收：素材映射、配饰字段、外观列表、换装审计、管理端读写与校验。

运行：cd server && .\\.venv\\Scripts\\python.exe tests\\acceptance_pet_stage_assets.py

设计约束：
- 接口契约已冻结（`pet_stage_asset` 三条 / `pet_skin` 两条），本脚本只按契约断言，不迁就实现；
- 绝大多数用例只读；A2/A4/A6/A9 需要真实写库并写审计日志，因此脚本开头快照
  `pet.pet_skin_id` 与三阶段 `asset_path`，finally 中无条件还原，保证可重复执行、不污染演示数据；
- 换装会新增 pet_action_log(action_type='skin')，审计日志属正常业务留痕，不做删除
  （A4 用「运行前后条数差」断言，重跑仍成立）。
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import httpx
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # pragma: no cover
        pass

from app.infra.database import AsyncSessionFactory, close_database  # noqa: E402
from app.main import app  # noqa: E402

BASE = "http://test"
CHILD_ID = 1
STAGE_KEYS = ("1", "2", "3")
STAGES = (1, 2, 3)
ADMIN_STAGE_ASSETS = "/api/v1/admin/pet-stage-assets"
HALO_PATH = "pets/accessories/halo.png"
# A9 用：格式合法但磁盘上不存在的路径，验证接口只透传路径、不做文件存在性校验
MISSING_PATH = "pets/dragon/__not_exists__/stage_asset_acceptance.png"

_results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str) -> None:
    _results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} -> {detail}")


def check_envelope(
    name: str, response: httpx.Response, status: int, expected_code: str
) -> None:
    """统一错误体：状态码 + code + message + request_id 与响应头一致。"""
    try:
        body = response.json()
    except Exception:
        body = {}
    header_id = response.headers.get("X-Request-ID", "")
    ok = (
        response.status_code == status
        and body.get("code") == expected_code
        and isinstance(body.get("message"), str)
        and bool(body.get("message"))
        and bool(body.get("request_id"))
        and header_id == body.get("request_id")
    )
    check(
        name,
        ok,
        f"HTTP {response.status_code} / code={body.get('code')} / "
        f"message={body.get('message')} / "
        f"request_id={'一致' if header_id == body.get('request_id') else '不一致'}",
    )


def data_of(response: httpx.Response) -> dict:
    try:
        return response.json().get("data") or {}
    except Exception:
        return {}


# ---------- 数据库快照 / 还原（仅用于断言与复原，不参与被测逻辑） ----------


async def db_rows(sql: str, **params) -> list[dict]:
    async with AsyncSessionFactory() as session:
        return (await session.execute(text(sql), params)).mappings().all()


async def load_state() -> dict:
    """读取演示数据基线：孩子 1 的宠物外观、宠物阶段、三阶段素材、外观 id。"""
    pets = await db_rows(
        "SELECT id, pet_skin_id, stage FROM pet WHERE child_id = :child_id",
        child_id=CHILD_ID,
    )
    if not pets:
        raise RuntimeError(f"演示数据缺失：child_id={CHILD_ID} 没有 pet 记录")
    pet = pets[0]
    skins = await db_rows(
        "SELECT id, code, asset_path FROM pet_skin WHERE code IN ('none', 'halo')"
    )
    assets = await db_rows("SELECT stage, asset_path FROM pet_stage_asset")
    return {
        "pet_id": int(pet["id"]),
        "pet_skin_id": int(pet["pet_skin_id"]),
        "stage": int(pet["stage"]),
        "skin_ids": {row["code"]: int(row["id"]) for row in skins},
        "skin_paths": {row["code"]: row["asset_path"] for row in skins},
        "stage_paths": {int(row["stage"]): row["asset_path"] for row in assets},
    }


async def stage_paths_now() -> dict[int, str]:
    rows = await db_rows("SELECT stage, asset_path FROM pet_stage_asset")
    return {int(row["stage"]): row["asset_path"] for row in rows}


async def pet_now() -> dict:
    rows = await db_rows(
        "SELECT id, pet_skin_id, stage FROM pet WHERE child_id = :child_id",
        child_id=CHILD_ID,
    )
    return rows[0] if rows else {}


async def skin_log_count(pet_id: int) -> int:
    rows = await db_rows(
        "SELECT COUNT(*) AS c FROM pet_action_log "
        "WHERE pet_id = :pet_id AND action_type = 'skin'",
        pet_id=pet_id,
    )
    return int(rows[0]["c"]) if rows else 0


async def restore_state(original: dict) -> dict:
    """无条件把外观与三阶段素材写回基线（直接 SQL，避免依赖被测接口的可用性）。"""
    async with AsyncSessionFactory() as session:
        await session.execute(
            text("UPDATE pet SET pet_skin_id = :skin WHERE child_id = :child_id"),
            {"skin": original["pet_skin_id"], "child_id": CHILD_ID},
        )
        for stage, path in original["stage_paths"].items():
            await session.execute(
                text("UPDATE pet_stage_asset SET asset_path = :path WHERE stage = :stage"),
                {"path": path, "stage": stage},
            )
        await session.commit()
    return await load_state()


async def switch_skin(
    client: httpx.AsyncClient, headers: dict, skin_id: int
) -> httpx.Response:
    return await client.post(
        f"/api/v1/children/{CHILD_ID}/pet/actions",
        json={"action_type": "skin", "pet_skin_id": skin_id},
        headers=headers,
    )


async def run_checks(client: httpx.AsyncClient, headers: dict, admin: dict, original: dict) -> None:
    none_id = original["skin_ids"].get("none")
    halo_id = original["skin_ids"].get("halo")
    if none_id is None or halo_id is None:
        check("A2 配饰字段", False, "pet_skin 缺少 none/halo 记录，无法验证")
        return

    # 基线取在换装之前，A4 用相对增量断言，避免并发写日志导致误判
    log_before = await skin_log_count(original["pet_id"])
    switches = 0

    # ---------- A1 阶段素材映射 ----------
    pet_resp = await client.get(f"/api/v1/children/{CHILD_ID}/pet", headers=headers)
    pet = data_of(pet_resp)
    paths_at_a1 = await stage_paths_now()
    expected_path = paths_at_a1.get(int(pet.get("stage") or 0))
    check(
        "A1 阶段素材映射",
        pet_resp.status_code == 200
        and pet.get("stage_asset_path") is not None
        and pet.get("stage_asset_path") == expected_path,
        f"HTTP {pet_resp.status_code} / stage={pet.get('stage')} / "
        f"stage_asset_path={pet.get('stage_asset_path')!r} / 库内期望={expected_path!r}",
    )

    # ---------- A2 配饰字段：原样 -> 光环 -> 原样 ----------
    # 先切到「原样」，使「初始状态」不受其他并行任务改动影响，断言才可确定
    resp = await switch_skin(client, headers, none_id)
    switches += 1
    pet = data_of(resp).get("pet") or {}
    db_skin = await pet_now()
    check(
        "A2a 原样时配饰为空",
        resp.status_code == 200
        and pet.get("skin_code") == "none"
        and pet.get("accessory_path", "字段缺失") is None,
        f"HTTP {resp.status_code} / skin_code={pet.get('skin_code')} / "
        f"accessory_path={'字段缺失' if 'accessory_path' not in pet else repr(pet.get('accessory_path'))}",
    )

    resp = await switch_skin(client, headers, halo_id)
    switches += 1
    pet = data_of(resp).get("pet") or {}
    db_skin = await pet_now()
    check(
        "A2b 切光环后配饰为光环路径",
        resp.status_code == 200
        and pet.get("accessory_path") == HALO_PATH
        and int(db_skin.get("pet_skin_id") or 0) == halo_id,
        f"HTTP {resp.status_code} / accessory_path={pet.get('accessory_path')!r} / "
        f"库内 pet_skin_id={db_skin.get('pet_skin_id')}",
    )

    resp = await switch_skin(client, headers, none_id)
    switches += 1
    pet = data_of(resp).get("pet") or {}
    check(
        "A2c 切回原样后配饰为空",
        resp.status_code == 200 and pet.get("accessory_path", "字段缺失") is None,
        f"HTTP {resp.status_code} / "
        f"accessory_path={'字段缺失' if 'accessory_path' not in pet else repr(pet.get('accessory_path'))}",
    )

    # ---------- A3 外观列表：每项都带三阶段素材，原样 asset_path 为空串 ----------
    resp = await client.get(f"/api/v1/children/{CHILD_ID}/pet/skins", headers=headers)
    skins_body = data_of(resp)
    items = skins_body.get("items") or []
    paths_at_a3 = await stage_paths_now()
    expected_assets = {str(stage): paths_at_a3.get(stage, "") for stage in STAGES}
    bad_keys = [
        f"{item.get('code')}={item.get('stage_assets')!r}"
        for item in items
        if not isinstance(item.get("stage_assets"), dict)
        or set(item["stage_assets"].keys()) != set(STAGE_KEYS)
    ]
    bad_values = [
        f"{item.get('code')}={item.get('stage_assets')!r}"
        for item in items
        if isinstance(item.get("stage_assets"), dict)
        and item["stage_assets"] != expected_assets
    ]
    check(
        "A3a 外观列表每项含三阶段素材",
        resp.status_code == 200
        and bool(items)
        and not bad_keys
        and not bad_values,
        f"HTTP {resp.status_code} / 外观数={len(items)} / 键异常={bad_keys or '无'} / "
        f"值异常={bad_values or '无'} / 期望={expected_assets}",
    )
    none_item = next((i for i in items if i.get("code") == "none"), None)
    halo_item = next((i for i in items if i.get("code") == "halo"), None)
    check(
        "A3b 原样外观 asset_path 为空串",
        none_item is not None and none_item.get("asset_path") == "",
        f"原样 item={'缺失' if none_item is None else repr(none_item.get('asset_path'))}",
    )
    check(
        "A3c 光环外观 asset_path 为光环路径",
        halo_item is not None
        and halo_item.get("asset_path") == HALO_PATH
        and halo_item.get("id") == str(halo_id),
        f"光环 item={'缺失' if halo_item is None else halo_item.get('asset_path')!r} / "
        f"id={None if halo_item is None else halo_item.get('id')} / 库内 halo_id={halo_id}",
    )

    # ---------- A4 换装审计：skin 动作条数增加 ----------
    log_after = await skin_log_count(original["pet_id"])
    delta = log_after - log_before
    check(
        "A4 换装写审计日志",
        delta >= 1,
        f"本次切换 {switches} 次 / pet_action_log(skin) {log_before} -> {log_after}，增量={delta}",
    )

    # ---------- A5 管理端读取：三条、顺序 1/2/3、含 asset_path ----------
    resp = await client.get(ADMIN_STAGE_ASSETS, headers=admin)
    body = data_of(resp)
    admin_items = body.get("items") or []
    paths_at_a5 = await stage_paths_now()
    got_stages = [item.get("stage") for item in admin_items]
    path_mismatch = [
        f"stage={item.get('stage')}: {item.get('asset_path')!r} != {paths_at_a5.get(item.get('stage'))!r}"
        for item in admin_items
        if item.get("asset_path") != paths_at_a5.get(item.get("stage"))
    ]
    check(
        "A5 管理端读取三阶段素材",
        resp.status_code == 200
        and got_stages == list(STAGES)
        and all("asset_path" in item for item in admin_items)
        and not path_mismatch,
        f"HTTP {resp.status_code} / 条数={len(admin_items)} / 顺序={got_stages} / "
        f"路径不一致={path_mismatch or '无'}",
    )

    # ---------- A6 管理端更新：改临时值 -> 返回与再 GET 一致 -> 改回原值 ----------
    # 选 stage 1：演示宠物处于 stage 3，改它不影响 A1/A9 对当前阶段的读取
    edit_stage = 1
    original_path = original["stage_paths"].get(edit_stage, "")
    temp_path = "pets/dragon/s1_acceptance_tmp.png"
    resp = await client.put(
        f"{ADMIN_STAGE_ASSETS}/{edit_stage}",
        json={"asset_path": temp_path},
        headers=admin,
    )
    updated = data_of(resp)
    check(
        "A6a 管理端更新返回新值",
        resp.status_code == 200
        and updated.get("stage") == edit_stage
        and updated.get("asset_path") == temp_path,
        f"HTTP {resp.status_code} / 返回={updated}",
    )

    resp = await client.get(ADMIN_STAGE_ASSETS, headers=admin)
    reload_item = next(
        (i for i in (data_of(resp).get("items") or []) if i.get("stage") == edit_stage),
        None,
    )
    check(
        "A6b 更新后再次 GET 一致",
        resp.status_code == 200
        and reload_item is not None
        and reload_item.get("asset_path") == temp_path,
        f"HTTP {resp.status_code} / stage {edit_stage} 实际={None if reload_item is None else reload_item.get('asset_path')!r}",
    )

    # 无论 A6a/A6b 是否通过，都先把原值写回，避免污染（写回本身失败则由 finally 兜底）
    resp = await client.put(
        f"{ADMIN_STAGE_ASSETS}/{edit_stage}",
        json={"asset_path": original_path},
        headers=admin,
    )
    restored = data_of(resp)
    check(
        "A6c 改回原值",
        resp.status_code == 200
        and restored.get("asset_path") == original_path
        and (await stage_paths_now()).get(edit_stage) == original_path,
        f"HTTP {resp.status_code} / 恢复后={restored.get('asset_path')!r} / 原值={original_path!r}",
    )

    # ---------- A7 参数校验：stage 非 1/2/3 -> 422 VALIDATION_ERROR ----------
    resp = await client.put(
        f"{ADMIN_STAGE_ASSETS}/4",
        json={"asset_path": "pets/dragon/s4.png"},
        headers=admin,
    )
    check_envelope("A7 非法 stage 被拒绝", resp, 422, "VALIDATION_ERROR")

    # ---------- A8 越权：学生 token 调管理端 -> 403 ----------
    resp = await client.get(ADMIN_STAGE_ASSETS, headers=headers)
    check_envelope("A8a 学生 token 读管理端被拒", resp, 403, "FORBIDDEN")
    # 写入用例的 body 与库内原值相同：即使权限漏判也不会真的改坏数据
    resp = await client.put(
        f"{ADMIN_STAGE_ASSETS}/{edit_stage}",
        json={"asset_path": original["stage_paths"].get(edit_stage, "")},
        headers=headers,
    )
    check_envelope("A8b 学生 token 写管理端被拒", resp, 403, "FORBIDDEN")

    # ---------- A9 缺图降级：路径存在性不校验，只透传 ----------
    # 临时把当前阶段指向不存在的文件，接口应 200 并原样返回该路径；取完立刻还原
    pet = data_of(await client.get(f"/api/v1/children/{CHILD_ID}/pet", headers=headers))
    current_stage = int(pet.get("stage") or original["stage"])
    resp = await client.put(
        f"{ADMIN_STAGE_ASSETS}/{current_stage}",
        json={"asset_path": MISSING_PATH},
        headers=admin,
    )
    put_ok = resp.status_code == 200
    try:
        pet_resp = await client.get(f"/api/v1/children/{CHILD_ID}/pet", headers=headers)
        pet_body = data_of(pet_resp)
        skins_resp = await client.get(
            f"/api/v1/children/{CHILD_ID}/pet/skins", headers=headers
        )
        skins_items = data_of(skins_resp).get("items") or []
        skin_assets = {
            i.get("code"): (i.get("stage_assets") or {}).get(str(current_stage))
            for i in skins_items
        }
        check(
            "A9a 当前阶段素材缺图不报错",
            put_ok
            and pet_resp.status_code == 200
            and pet_body.get("stage_asset_path") == MISSING_PATH,
            f"PUT HTTP {resp.status_code} / GET HTTP {pet_resp.status_code} / "
            f"stage={pet_body.get('stage')} / stage_asset_path={pet_body.get('stage_asset_path')!r}",
        )
        check(
            "A9b 外观列表缺图同样透传",
            skins_resp.status_code == 200
            and bool(skins_items)
            and all(value == MISSING_PATH for value in skin_assets.values()),
            f"GET HTTP {skins_resp.status_code} / stage {current_stage} 各外观素材={skin_assets}",
        )
    finally:
        restore = await client.put(
            f"{ADMIN_STAGE_ASSETS}/{current_stage}",
            json={"asset_path": original["stage_paths"].get(current_stage, "")},
            headers=admin,
        )
        if restore.status_code != 200 and restore.status_code != 403:
            print(f"[WARN] A9 临时素材路径还原失败：HTTP {restore.status_code}")


async def main() -> int:
    print(f"=== 宠物三阶段形象 + 光环配饰验收（child_id={CHILD_ID}） ===")
    original: dict | None = None
    try:
        original = await load_state()
        print(
            f"[INFO] 基线：pet_id={original['pet_id']}，pet_skin_id={original['pet_skin_id']}，"
            f"stage={original['stage']}，三阶段={original['stage_paths']}"
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=BASE, trust_env=False
        ) as client:
            login = await client.post(
                "/api/v1/auth/wechat/login", json={"code": "demo"}
            )
            student_token = (login.json().get("data") or {}).get("access_token")
            admin_login = await client.post(
                "/api/v1/admin/auth/login",
                json={"username": "admin", "password": "Admin@123"},
            )
            admin_token = (admin_login.json().get("data") or {}).get("access_token")
            check(
                "A0 学生与管理员登录",
                login.status_code == 200
                and bool(student_token)
                and admin_login.status_code == 200
                and bool(admin_token),
                f"学生 HTTP {login.status_code} / 管理员 HTTP {admin_login.status_code}",
            )
            if not student_token or not admin_token:
                return 1
            headers = {"Authorization": f"Bearer {student_token}"}
            admin = {"Authorization": f"Bearer {admin_token}"}
            await run_checks(client, headers, admin, original)
    except Exception as exc:  # 接口未实现/连接异常也要落到汇总，而不是静默中断
        check("X 脚本执行", False, f"未捕获异常：{exc!r}")
    finally:
        if original is not None:
            try:
                after = await restore_state(original)
                same_skin = after["pet_skin_id"] == original["pet_skin_id"]
                same_paths = after["stage_paths"] == original["stage_paths"]
                check(
                    "R 演示数据还原",
                    same_skin and same_paths,
                    f"pet_skin_id={after['pet_skin_id']}（基线 {original['pet_skin_id']}）/ "
                    f"三阶段={after['stage_paths']}",
                )
                print(
                    f"[INFO] 还原后：pet_skin_id={after['pet_skin_id']}，"
                    f"stage1={after['stage_paths'].get(1)!r}，"
                    f"stage2={after['stage_paths'].get(2)!r}，"
                    f"stage3={after['stage_paths'].get(3)!r}"
                )
            except Exception as exc:  # pragma: no cover
                check("R 演示数据还原", False, f"还原异常：{exc!r}")
        await close_database()

    passed = sum(1 for _n, ok, _d in _results if ok)
    failed = len(_results) - passed
    print("-" * 64)
    print(f"合计 {len(_results)} 项：通过 {passed}，失败 {failed}")
    if failed:
        print("失败明细：")
        for name, ok, detail in _results:
            if not ok:
                print(f"  - {name}: {detail}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))