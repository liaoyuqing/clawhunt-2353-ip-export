"""时间码工具：SRT 时间戳与章节时间显示。"""
from __future__ import annotations


def format_srt_timestamp(milliseconds: int) -> str:
    """毫秒 -> HH:MM:SS,mmm。"""
    if milliseconds < 0:
        raise ValueError("时间戳不能为负")
    hours, remainder = divmod(int(milliseconds), 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, millis = divmod(remainder, 1_000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def format_clock(milliseconds: int) -> str:
    """毫秒 -> mm:ss（超过一小时用 h:mm:ss），用于章节时间轴与金句出处。"""
    total_seconds = max(0, int(milliseconds)) // 1_000
    hours, remainder = divmod(total_seconds, 3_600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours:d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"
