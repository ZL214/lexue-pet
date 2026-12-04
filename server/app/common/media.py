"""媒体文件轻量解析：在不引入额外依赖的前提下探测音频时长。

只支持能可靠解析的最常见容器：
- WAV（RIFF/PCM）：按 fmt 的 byte_rate 与 data 大小计算；
- M4A / MP4（含 mvhd）：按 mvhd 的 timescale 与 duration 计算。
其它格式返回 None，由调用方保留「只校验大小」的降级策略。
"""

from __future__ import annotations

import struct


def _u32(data: bytes, pos: int) -> int:
    return struct.unpack_from("<I", data, pos)[0]


def _u64(data: bytes, pos: int) -> int:
    return struct.unpack_from("<Q", data, pos)[0]


def _wav_seconds(data: bytes) -> float | None:
    pos = 12
    byte_rate: int | None = None
    data_size: int | None = None
    while pos + 8 <= len(data):
        chunk_id = data[pos : pos + 4]
        size = _u32(data, pos + 4)
        body = pos + 8
        if chunk_id == b"fmt ":
            if size >= 12 and body + 16 <= len(data):
                byte_rate = _u32(data, body + 8)
        elif chunk_id == b"data":
            data_size = min(size, len(data) - body)
            break
        pos = body + size + (size & 1)
    if not byte_rate or data_size is None:
        return None
    return data_size / byte_rate


def _mp4_seconds(data: bytes) -> float | None:
    index = data.find(b"mvhd")
    if index < 0:
        return None
    pos = index + 4
    if pos + 20 > len(data):
        return None
    version = data[pos]
    try:
        if version == 0:
            timescale = _u32(data, pos + 12)
            duration = _u32(data, pos + 16)
        elif version == 1:
            timescale = _u32(data, pos + 20)
            duration = _u64(data, pos + 24)
        else:
            return None
    except struct.error:
        return None
    if not timescale:
        return None
    return duration / timescale


def probe_audio_seconds(data: bytes) -> float | None:
    """返回音频秒数；无法可靠解析时返回 None。"""
    if len(data) < 12:
        return None
    try:
        if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
            return _wav_seconds(data)
        if data[4:8] == b"ftyp":
            return _mp4_seconds(data)
    except struct.error:
        return None
    return None