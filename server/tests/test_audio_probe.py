"""音频时长解析单测：不依赖外部音频库，用合成容器验证 WAV / M4A(mvhd) 解析。"""

import struct

from app.common.media import probe_audio_seconds


def _wav_header(byte_rate: int, data_size: int) -> bytes:
    fmt = struct.pack("<HHIIHH", 1, 1, byte_rate, byte_rate, 1, 8)  # PCM, mono, 8-bit
    fmt_chunk = b"fmt " + struct.pack("<I", len(fmt)) + fmt
    data_chunk = b"data" + struct.pack("<I", data_size) + b"\x00" * data_size
    body = b"WAVE" + fmt_chunk + data_chunk
    return b"RIFF" + struct.pack("<I", len(body)) + body


def _mp4_header(timescale: int, duration: int) -> bytes:
    mvhd = b"mvhd" + bytes([0, 0, 0, 0])  # version 0 + flags
    mvhd += struct.pack("<II", 0, 0)  # creation / modification
    mvhd += struct.pack("<II", timescale, duration)
    box = struct.pack(">I", len(mvhd)) + mvhd
    return b"\x00\x00\x00\x18ftypM4A " + b"\x00\x00\x00\x08free" + box


def test_wav_duration():
    data = _wav_header(byte_rate=8000, data_size=16000)
    assert probe_audio_seconds(data) == 2.0


def test_m4a_duration():
    data = _mp4_header(timescale=44100, duration=44100 * 3)
    assert probe_audio_seconds(data) == 3.0


def test_unknown_format_returns_none():
    assert probe_audio_seconds(b"\x00" * 32) is None
    assert probe_audio_seconds(b"") is None