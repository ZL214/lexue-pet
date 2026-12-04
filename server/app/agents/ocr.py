"""独立 OCR 文本通道：用本地视觉模型只做「抄写文字」，不输出结构化 JSON。

为什么要单独一条通道：结构化 VLM 一次输出 JSON，数字错读会被 JSON 结构
掩盖；本通道只让模型逐行抄写图中文字，再与结构化识别的数字集合做交叉
校验。通道完全复用本地 Ollama 视觉模型，不引入付费云 OCR、不新增依赖。
"""

from __future__ import annotations

import base64
import re
import time
import unicodedata
from pathlib import Path
from typing import Iterable

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from . import AIUnavailable

logger = get_logger(__name__)

# 只要求抄写，不要求理解：减少模型“脑补”题目内容，数字才可用来交叉校验
_OCR_PROMPT = """你是 OCR 文字提取器。请把图片中出现的文字、数字、符号逐行抄写出来。
要求：
1. 只输出图片中真实存在的字符，按从上到下、从左到右的顺序逐行输出。
2. 不要解释、不要描述图片、不要计算、不要判断对错、不要输出 JSON 或 Markdown。
3. 手写内容也照原样抄写。
4. 如果图片里没有任何文字，只输出 EMPTY。
不要输出任何多余内容。"""

_NUMBER_PATTERN = re.compile(r"\d+(?:\.\d+)?")

# 视觉模型输出的运算符字形不统一（全角/半角/Unicode 变体），统一成识别链路里用的写法
_SYMBOL_CANONICAL = {
    "+": "+",
    "＋": "+",
    "-": "−",
    "－": "−",
    "−": "−",
    "–": "−",
    "—": "−",
    "*": "×",
    "×": "×",
    "/": "÷",
    "÷": "÷",
    "=": "=",
    "（": "(",
    "(": "(",
    "）": ")",
    ")": ")",
    "?": "?",
    "？": "?",
}


def normalize_text(raw: str) -> str:
    """统一全角字符与各种横线，避免同一张图在不同通道里比出假差异。"""

    text = unicodedata.normalize("NFKC", raw or "")
    text = re.sub(r"[−–—－]", "-", text)
    return text


def normalize_numbers(values: Iterable[object]) -> list[str]:
    """把各来源的数字统一成规范字符串（去前导零、去末尾零、去重保序）。

    结构化 VLM 与 OCR 通道的数字格式不一致（"36" / 36 / "36个" / "036"），
    交叉校验前必须先归一化，否则会误报不一致。
    """

    normalized: list[str] = []
    seen: set[str] = set()
    for value in values or []:
        token = normalize_text(str(value)).strip()
        match = _NUMBER_PATTERN.search(token)
        if not match:
            continue
        token = match.group(0)
        integer, _, fraction = token.partition(".")
        integer = integer.lstrip("0") or "0"
        fraction = fraction.rstrip("0")
        token = f"{integer}.{fraction}" if fraction else integer
        if token not in seen:
            seen.add(token)
            normalized.append(token)
    return normalized


def _numbers_in_text(text: str) -> list[str]:
    return normalize_numbers(_NUMBER_PATTERN.findall(text))


def _symbols_in_text(text: str) -> list[str]:
    symbols: list[str] = []
    for char in text:
        canonical = _SYMBOL_CANONICAL.get(char)
        if canonical and canonical not in symbols:
            symbols.append(canonical)
    return symbols


def _elapsed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


def extract_text_ocr(image_path: Path) -> dict:
    """只做 OCR：返回 {"text", "numbers", "symbols"}；失败或空结果抛 AIUnavailable。

    异常边界由调用方负责兜底——本通道是辅助校验，任何时候都不应打断主识别链路。
    """

    started = time.perf_counter()
    try:
        with image_path.open("rb") as image:
            encoded = base64.b64encode(image.read()).decode("ascii")
    except OSError as exc:
        logger.warning("OCR 通道读取图片失败", ocr_ms=_elapsed_ms(started), error=str(exc))
        raise AIUnavailable("题目图片读取失败") from exc

    payload = {
        "model": settings.llm.ollama_vlm_model,
        "messages": [
            {
                "role": "user",
                "content": _OCR_PROMPT,
                "images": [encoded],
            }
        ],
        "stream": False,
        # 与结构化识别不同，这里不要 format=json：只取纯文本，避免模型把文字塞进 JSON 字段
        "options": {"num_ctx": 4096, "temperature": 0},
    }
    try:
        with httpx.Client(trust_env=False, timeout=180.0) as client:
            response = client.post(
                f"{settings.llm.ollama_base_url.rstrip('/')}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
    except Exception as exc:
        logger.warning("OCR 通道调用异常", ocr_ms=_elapsed_ms(started), error=str(exc))
        raise AIUnavailable("本地 OCR 通道调用失败") from exc

    text = normalize_text((data.get("message") or {}).get("content") or "").strip()
    ocr_ms = _elapsed_ms(started)
    if not text or text.upper().strip(".。") == "EMPTY":
        logger.warning("OCR 通道未识别到文字", ocr_ms=ocr_ms)
        raise AIUnavailable("本地 OCR 通道未识别到文字")

    numbers = _numbers_in_text(text)
    symbols = _symbols_in_text(text)
    # 没有数字就无从交叉校验，按空结果处理（不能拿空集合去比，否则会误报不一致）
    if not numbers:
        logger.warning(
            "OCR 通道未识别到数字", ocr_ms=ocr_ms, ocr_text=text[:120]
        )
        raise AIUnavailable("本地 OCR 通道未识别到数字")

    logger.info(
        "OCR 通道识别完成",
        ocr_ms=ocr_ms,
        ocr_numbers=numbers,
        ocr_symbols=symbols,
        ocr_text=text[:200],
    )
    return {"text": text, "numbers": numbers, "symbols": symbols}