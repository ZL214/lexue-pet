"""本地多模态与 RAG 检索验收（Ollama + Milvus，不调用云端 API）。

运行：cd server && uv run python tests/acceptance_multimodal_local.py
只读：不生成图片、不写 Milvus collection、不写 MySQL、不启动 8000、不调用 TTS/ASR。
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Windows 控制台默认 cp936，统一 UTF-8 避免中文标题输出失败
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from app.agents import AIUnavailable
from app.agents.math_tutor import generate_step_hints
from app.agents.milvus import search_materials
from app.agents.providers import (
    recognize_math_image,
    text_llm_model,
    text_llm_provider,
    vlm_model,
    vlm_provider,
)

IMAGE_PATH = Path(__file__).resolve().parent / "assets/math_36_27.png"

RETRIEVAL_CASES = [
    ("口诀", ["表内乘除", "表内乘法", "表内除法", "乘法口诀"]),
    ("厘米", ["长度单位", "厘米"]),
    ("不退位减法", ["100以内加减", "100 以内加减", "100以内"]),
]

results: dict[str, dict] = {}


def norm(text: str) -> str:
    return re.sub(r"[\s，。、：:；;（）()《》\"'“”‘’]", "", text or "")


def check_stem(stem: str) -> bool:
    compact = norm(stem)
    # 允许 36+27 / 36 + 27 = ? / 36加27 等等价文本
    return (
        ("36" in compact and "27" in compact)
        or ("三十六" in compact and "二十七" in compact)
    )


def do_recognition() -> bool:
    print("=" * 60)
    print("[1] 本地 VLM 识图")
    print(f"provider={vlm_provider()} model={vlm_model()} image={IMAGE_PATH}")
    print(f"image_size={IMAGE_PATH.stat().st_size if IMAGE_PATH.exists() else 'missing'} bytes")
    started = time.perf_counter()
    try:
        data = recognize_math_image(IMAGE_PATH)
    except Exception as exc:
        elapsed = time.perf_counter() - started
        print(f"FAIL 异常={type(exc).__name__}: {exc} 耗时={elapsed:.2f}s")
        if not isinstance(exc, AIUnavailable):
            traceback.print_exc()
        results["recognition"] = {"ok": False, "elapsed": round(elapsed, 2),
                                  "error": f"{type(exc).__name__}: {exc}"}
        return False
    elapsed = time.perf_counter() - started
    stem = str(data.get("stem") or "")
    numbers = data.get("numbers")
    uncertain = data.get("uncertain_fields")
    stem_ok = check_stem(stem)
    uncertain_ok = isinstance(uncertain, list)
    # 独立 OCR 文本通道与结构化 VLM 的交叉校验结果（新增字段）
    cross = data.get("ocr_cross_check")
    cross_ok = cross in {"matched", "mismatch", "unavailable"}
    cross_detail_ok = True
    if cross == "mismatch":
        cross_detail_ok = (
            isinstance(data.get("ocr_numbers"), list)
            and "ocr_mismatch" in (uncertain or [])
        )
    print(f"耗时={elapsed:.2f}s")
    print(f"stem={stem!r}")
    print(f"numbers={numbers!r} handwriting_answer={data.get('handwriting_answer')!r}")
    print(f"uncertain_fields={uncertain!r} (type={type(uncertain).__name__})")
    print(f"ocr_cross_check={cross!r} (type={type(cross).__name__})")
    if cross == "mismatch":
        print(f"ocr_numbers={data.get('ocr_numbers')!r}")
    print(f"包含36/27等价文本: {stem_ok}; uncertain_fields是数组: {uncertain_ok}")
    ok = stem_ok and uncertain_ok and cross_ok and cross_detail_ok
    print("PASS" if ok else "FAIL")
    results["recognition"] = {
        "ok": ok, "elapsed": round(elapsed, 2), "stem": stem,
        "numbers": numbers, "uncertain_fields": uncertain,
        "has_36_27": stem_ok, "uncertain_is_list": uncertain_ok,
        "ocr_cross_check": cross, "ocr_cross_check_ok": cross_ok,
    }
    return ok


async def do_retrieval() -> tuple[bool, list[dict]]:
    print("=" * 60)
    print("[2] Milvus 混合检索（limit=3）")
    all_ok = True
    collected: list[dict] = []
    for query, expected in RETRIEVAL_CASES:
        started = time.perf_counter()
        try:
            matches = await search_materials(query, limit=3)
        except Exception as exc:
            elapsed = time.perf_counter() - started
            print(f"FAIL query={query!r} 异常={type(exc).__name__}: {exc} 耗时={elapsed:.2f}s")
            results[f"retrieval:{query}"] = {"ok": False, "elapsed": round(elapsed, 2),
                                             "error": f"{type(exc).__name__}: {exc}"}
            all_ok = False
            continue
        elapsed = time.perf_counter() - started
        titles = [str(item.get("title") or "") for item in matches]
        top_title = titles[0] if titles else ""
        top_hit = bool(matches) and any(
            norm(alias) in norm(top_title) for alias in expected
        )
        print(f"query={query!r} 耗时={elapsed:.2f}s 命中={len(matches)} 条")
        for rank, item in enumerate(matches, 1):
            print(f"  #{rank} score={item.get('score'):.6f} title={item.get('title')!r} "
                  f"kp={item.get('knowledge_point_id')}")
        print(f"top1={top_title!r} 期望≈{expected} -> {'PASS' if top_hit else 'FAIL'}")
        all_ok = all_ok and top_hit
        collected.extend(matches)
        results[f"retrieval:{query}"] = {
            "ok": top_hit, "elapsed": round(elapsed, 2), "top1_title": top_title,
            "top1_score": matches[0]["score"] if matches else None,
            "items": [
                {"title": item.get("title"), "score": item.get("score"),
                 "knowledge_point_id": item.get("knowledge_point_id")}
                for item in matches
            ],
        }
    return all_ok, collected


async def do_hints(materials: list[dict]) -> bool:
    print("=" * 60)
    print("[3] 辅导步骤提示（可选）")
    # 优先取加减法相关资料，其次按检索顺序补齐
    ordered = sorted(
        materials,
        key=lambda item: 0
        if any(k in norm(str(item.get("title") or "")) for k in ("100以内", "加减", "退位"))
        else 1,
    )
    seen: set[str] = set()
    picked: list[dict] = []
    for item in ordered:
        title = str(item.get("title"))
        if title not in seen:
            seen.add(title)
            picked.append(item)
        if len(picked) >= 2:
            break
    print(f"provider={text_llm_provider()} model={text_llm_model()}")
    print(f"materials={[item.get('title') for item in picked]}")
    started = time.perf_counter()
    try:
        steps = await generate_step_hints(
            question_text="36 + 27 = ?",
            student_question="这道题怎么算？",
            materials=picked,
        )
    except Exception as exc:
        elapsed = time.perf_counter() - started
        print(f"FAIL 异常={type(exc).__name__}: {exc} 耗时={elapsed:.2f}s")
        results["hints"] = {"ok": False, "elapsed": round(elapsed, 2),
                            "error": f"{type(exc).__name__}: {exc}"}
        return False
    elapsed = time.perf_counter() - started
    joined = " ".join(steps)
    count_ok = 1 <= len(steps) <= 3
    # 不允许直接给出 63 或“最终答案是 63”这类答案泄漏
    leak = ("63" in joined) or bool(
        re.search(r"(最终|正确|标准)?答案[^。]{0,8}63", joined)
    )
    print(f"耗时={elapsed:.2f}s steps={len(steps)}")
    for index, step in enumerate(steps, 1):
        print(f"  步骤{index}: {step}")
    print(f"1-3条: {count_ok}; 泄露最终答案(63): {leak}")
    ok = count_ok and not leak
    print("PASS" if ok else "FAIL")
    results["hints"] = {"ok": ok, "elapsed": round(elapsed, 2), "steps": steps,
                        "count_ok": count_ok, "answer_leak": leak}
    return ok


async def main() -> int:
    rec_ok = do_recognition()
    ret_ok, materials = await do_retrieval()
    hint_ok = await do_hints(materials)
    print("=" * 60)
    print("[SUMMARY]")
    print(json.dumps(results, ensure_ascii=False, indent=2))
    required_ok = rec_ok and ret_ok
    print(f"required(recognition+retrieval)={'PASS' if required_ok else 'FAIL'}; "
          f"optional(hints)={'PASS' if hint_ok else 'FAIL'}")
    print("整体:", "PASS" if required_ok and hint_ok else "PASS(required)/FAIL(optional)"
          if required_ok else "FAIL")
    return 0 if required_ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
