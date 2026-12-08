"""SRT 字幕渲染：每条切片一份，时间码相对切片起点。"""
from __future__ import annotations

from dataclasses import dataclass

from app.models import IpSlice, IpSliceLine
from app.services.timecode import format_srt_timestamp


@dataclass(frozen=True)
class Cue:
    """一条字幕，时间相对切片起点（毫秒）。"""

    start_ms: int
    end_ms: int
    text: str


def normalize_cues(slice_item: IpSlice) -> list[Cue]:
    """把切片内的绝对时间戳换算成相对时间，并保证从 0 起、单调递增。"""
    raw: list[list[object]] = []
    for line in sorted(slice_item.lines, key=lambda item: item.seq):
        _append_raw(raw, line, slice_item.start_ms)
    if not raw:
        return []
    raw.sort(key=lambda item: (int(item[0]), int(item[1])))
    shift = int(raw[0][0])
    if shift:
        for item in raw:
            item[0] = max(0, int(item[0]) - shift)
            item[1] = max(int(item[0]) + 1, int(item[1]) - shift)
    cues: list[Cue] = []
    previous_end = 0
    for start, end, text in raw:
        start_ms = max(int(start), previous_end)
        end_ms = max(int(end), start_ms + 1)
        cues.append(Cue(start_ms=start_ms, end_ms=end_ms, text=str(text)))
        previous_end = end_ms
    return cues


def _append_raw(raw: list[list[object]], line: IpSliceLine, slice_start_ms: int) -> None:
    """单条字幕的绝对时间换算成相对时间；空文本直接丢弃。"""
    text = (line.text or '').strip()
    if not text:
        return
    start = max(0, int(line.start_ms) - slice_start_ms)
    end = max(start + 1, int(line.end_ms) - slice_start_ms)
    raw.append([start, end, text])


def render_srt(cues: list[Cue]) -> str:
    """渲染成标准 SRT 文本（UTF-8，序号从 1 起）。"""
    blocks: list[str] = []
    for index, cue in enumerate(cues, start=1):
        blocks.append(
            f'{index}\n'
            f'{format_srt_timestamp(cue.start_ms)} --> {format_srt_timestamp(cue.end_ms)}\n'
            f'{cue.text}\n'
        )
    return '\n'.join(blocks)
