from __future__ import annotations

import asyncio
import base64
import json
import re
from pathlib import Path

import dashscope
import edge_tts
import httpx
from dashscope import MultiModalConversation
from langchain_openai import ChatOpenAI

from app.core.config import settings
from app.core.logging import get_logger
from . import AIUnavailable
from .ocr import extract_text_ocr, normalize_numbers

logger = get_logger(__name__)

_RECOGNITION_PROMPT = """
你是小学二年级数学题目的识别器。请只输出 JSON，不要输出 Markdown 或解释。
字段：
{
  "stem": "题干原文",
  "numbers": ["题目中的数字"],
  "symbols": ["+", "−", "×", "÷", "=", "(", ")"],
  "handwriting_answer": "学生手写答案，没有就 null",
  "diagram_relations": ["图示关系描述，没有就空数组"],
  "uncertain_fields": ["不确定的字段名"]
}
如果图片中有多道题，在 uncertain_fields 中加入 "multiple_questions"。
"""


def text_llm_provider() -> str:
    return settings.llm.text_provider.strip().lower()


def text_llm_model() -> str:
    if text_llm_provider() == "ollama":
        return settings.llm.ollama_text_model
    return settings.llm.text_model


def build_text_model() -> ChatOpenAI:
    provider = text_llm_provider()
    if provider == "ollama":
        return ChatOpenAI(
            model=settings.llm.ollama_text_model,
            api_key="ollama",
            base_url=f"{settings.llm.ollama_base_url.rstrip('/')}/v1",
            temperature=0.2,
            timeout=120,
        )
    if provider == "dashscope":
        if not settings.llm.dashscope_api_key:
            raise AIUnavailable("未配置 DASHSCOPE_API_KEY")
        return ChatOpenAI(
            model=settings.llm.text_model,
            api_key=settings.llm.dashscope_api_key,
            base_url=settings.llm.dashscope_base_url,
            temperature=0.2,
            timeout=30,
        )
    raise AIUnavailable(f"不支持的 TEXT_PROVIDER：{provider}")


def vlm_provider() -> str:
    return settings.llm.vlm_provider.strip().lower()


def tts_provider() -> str:
    return settings.llm.tts_provider.strip().lower()


def tts_model() -> str:
    if tts_provider() == "edge":
        return settings.llm.edge_tts_voice
    return settings.llm.tts_model


def tts_available() -> bool:
    provider = tts_provider()
    if provider == "edge":
        return True
    if provider == "dashscope":
        return bool(settings.llm.dashscope_api_key)
    return False


def vlm_model() -> str:
    if vlm_provider() == "ollama":
        return settings.llm.ollama_vlm_model
    return settings.llm.vlm_model


def _ensure_key() -> str:
    if not settings.llm.dashscope_api_key:
        raise AIUnavailable("未配置 DASHSCOPE_API_KEY")
    return settings.llm.dashscope_api_key


def _join_content(content) -> str:
    parts: list[str] = []
    for item in content or []:
        if isinstance(item, dict) and item.get("text"):
            parts.append(str(item["text"]))
    return "".join(parts).strip()


def _strip_code_fence(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _parse_recognition(text: str) -> dict:
    if not text:
        raise AIUnavailable("题目图片未识别到文字")
    try:
        data = json.loads(_strip_code_fence(text))
    except json.JSONDecodeError:
        return {
            "stem": text,
            "numbers": [],
            "symbols": [],
            "handwriting_answer": None,
            "diagram_relations": [],
            "uncertain_fields": ["structured_output"],
        }
    return {
        "stem": data.get("stem") or "",
        "numbers": data.get("numbers") or [],
        "symbols": data.get("symbols") or [],
        "handwriting_answer": data.get("handwriting_answer"),
        "diagram_relations": data.get("diagram_relations") or [],
        "uncertain_fields": data.get("uncertain_fields") or [],
    }


def _recognize_with_ollama(image_path: Path) -> dict:
    with image_path.open("rb") as image:
        encoded = base64.b64encode(image.read()).decode("ascii")
    payload = {
        "model": settings.llm.ollama_vlm_model,
        "messages": [
            {
                "role": "user",
                "content": _RECOGNITION_PROMPT,
                "images": [encoded],
            }
        ],
        "stream": False,
        "format": "json",
        "options": {"num_ctx": 4096, "temperature": 0.1},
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
        logger.warning(f"Ollama VLM 调用异常：{exc}")
        raise AIUnavailable("本地视觉模型识别失败") from exc
    text = (data.get("message") or {}).get("content") or ""
    return _parse_recognition(text)


def _recognize_with_dashscope(image_path: Path) -> dict:
    api_key = _ensure_key()
    messages = [
        {
            "role": "user",
            "content": [
                {"image": f"file://{image_path.as_posix()}"},
                {"text": _RECOGNITION_PROMPT},
            ],
        }
    ]
    try:
        response = MultiModalConversation.call(
            api_key=api_key,
            model=settings.llm.vlm_model,
            messages=messages,
        )
    except Exception as exc:
        logger.warning(f"Qwen-VL 调用异常：{exc}")
        raise AIUnavailable("题目图片识别失败") from exc
    if getattr(response, "status_code", 500) != 200 or not response.output:
        logger.warning(f"Qwen-VL 识别失败：{response}")
        raise AIUnavailable("题目图片识别失败")
    return _parse_recognition(
        _join_content(response.output.choices[0].message.content)
    )


def _cross_check_with_ocr(image_path: Path, recognition: dict) -> dict:
    """双通道交叉校验：结构化 VLM 与独立 OCR 的数字集合比对。

    为什么：结构化识别一次产出 JSON，数字错读会被结构掩盖；OCR 通道只抄写
    文字，两条通道数字一致时结果更可信。OCR 是辅助校验，任何失败都降级为
    ocr_cross_check=unavailable，绝不打断主识别链路。只新增字段，不改原有字段。
    """

    try:
        ocr = extract_text_ocr(image_path)
    except AIUnavailable as exc:
        logger.info("OCR 交叉校验不可用", reason=exc.message)
        return {"ocr_cross_check": "unavailable"}
    except Exception as exc:  # 兜底：OCR 通道任何异常都不影响主结果
        logger.warning(f"OCR 交叉校验异常降级：{exc}")
        return {"ocr_cross_check": "unavailable"}

    vlm_numbers = normalize_numbers(recognition.get("numbers") or [])
    ocr_numbers = normalize_numbers(ocr.get("numbers") or [])
    if set(vlm_numbers) == set(ocr_numbers):
        logger.info(
            "OCR 交叉校验通过", vlm_numbers=vlm_numbers, ocr_numbers=ocr_numbers
        )
        return {"ocr_cross_check": "matched"}

    uncertain = [str(item) for item in (recognition.get("uncertain_fields") or [])]
    if "ocr_mismatch" not in uncertain:
        uncertain.append("ocr_mismatch")
    logger.info(
        "OCR 交叉校验不一致",
        vlm_numbers=vlm_numbers,
        ocr_numbers=ocr_numbers,
    )
    return {
        "ocr_cross_check": "mismatch",
        "ocr_numbers": ocr_numbers,
        "uncertain_fields": uncertain,
    }


def recognize_math_image(image_path: Path) -> dict:
    if vlm_provider() == "ollama":
        recognition = _recognize_with_ollama(image_path)
        recognition.update(_cross_check_with_ocr(image_path, recognition))
        return recognition
    if vlm_provider() == "dashscope":
        return _recognize_with_dashscope(image_path)
    raise AIUnavailable(f"不支持的 VLM_PROVIDER：{vlm_provider()}")


def transcribe_audio(audio_path: Path) -> str:
    api_key = _ensure_key()
    messages = [
        {"role": "user", "content": [{"audio": f"file://{audio_path.as_posix()}"}]}
    ]
    try:
        responses = MultiModalConversation.call(
            api_key=api_key,
            model=settings.llm.asr_model,
            messages=messages,
            result_format="message",
            asr_options={"language": "zh", "enable_lid": True},
            stream=True,
            incremental_output=True,
        )
        parts: list[str] = []
        for chunk in responses:
            if getattr(chunk, "output", None) and chunk.output.choices:
                parts.append(_join_content(chunk.output.choices[0].message.content))
    except Exception as exc:
        logger.warning(f"qwen3-asr 调用异常：{exc}")
        raise AIUnavailable("语音转写失败") from exc
    text = "".join(parts).strip()
    if not text:
        raise AIUnavailable("语音转写失败")
    return text


def _synthesize_with_dashscope(
    text: str, output_path: Path, voice: str | None
) -> None:
    api_key = _ensure_key()
    try:
        response = MultiModalConversation.call(
            api_key=api_key,
            model=settings.llm.tts_model,
            text=text,
            voice=voice or "Cherry",
            stream=False,
            language_type="Chinese",
        )
        if getattr(response, "status_code", 500) != 200 or not response.output:
            raise AIUnavailable("语音合成失败")
        audio_url = getattr(response.output.audio, "url", None)
        if not audio_url:
            raise AIUnavailable("语音合成未返回音频地址")
        with httpx.Client(trust_env=False, timeout=30.0) as client:
            audio = client.get(audio_url)
            audio.raise_for_status()
            output_path.write_bytes(audio.content)
    except AIUnavailable:
        raise
    except Exception as exc:
        logger.warning(f"qwen-tts 调用异常：{exc}")
        raise AIUnavailable("语音合成失败") from exc


async def synthesize_speech(
    text: str, output_path: Path, voice: str | None = None
) -> None:
    provider = tts_provider()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if provider == "edge":
        try:
            await edge_tts.Communicate(
                text, voice or settings.llm.edge_tts_voice
            ).save(str(output_path))
        except Exception as exc:
            logger.warning(f"edge-tts 调用异常：{exc}")
            raise AIUnavailable("语音合成失败") from exc
        if not output_path.exists() or output_path.stat().st_size == 0:
            raise AIUnavailable("语音合成未返回音频")
        return

    if provider == "dashscope":
        await asyncio.to_thread(
            _synthesize_with_dashscope, text, output_path, voice
        )
        return

    raise AIUnavailable(f"不支持的 TTS_PROVIDER：{provider}")
