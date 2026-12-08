"""纯函数单测：时间码、SRT 归一化、脱敏标记。"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.services.markers import MARKER_PATTERN
from app.services.srt_export import normalize_cues, render_srt
from app.services.timecode import format_clock, format_srt_timestamp


def _slice(start_ms: int, lines: list[tuple[int, int, str]]):
    return SimpleNamespace(
        start_ms=start_ms,
        lines=[
            SimpleNamespace(seq=index, start_ms=start, end_ms=end, text=text)
            for index, (start, end, text) in enumerate(lines, start=1)
        ],
    )


def test_format_srt_timestamp():
    assert format_srt_timestamp(0) == '00:00:00,000'
    assert format_srt_timestamp(4_200) == '00:00:04,200'
    assert format_srt_timestamp(3_661_001) == '01:01:01,001'
    with pytest.raises(ValueError):
        format_srt_timestamp(-1)


def test_format_clock():
    assert format_clock(0) == '00:00'
    assert format_clock(640_000) == '10:40'
    assert format_clock(3_661_000) == '1:01:01'


def test_normalize_cues_rebases_to_slice_start():
    cues = normalize_cues(_slice(640_000, [(640_000, 649_000, 'a'), (652_000, 660_000, 'b')]))
    assert [(cue.start_ms, cue.end_ms) for cue in cues] == [(0, 9_000), (12_000, 20_000)]


def test_normalize_cues_clamps_overlap():
    cues = normalize_cues(_slice(1_000, [(1_000, 3_000, 'a'), (2_000, 2_500, 'b')]))
    assert [(cue.start_ms, cue.end_ms) for cue in cues] == [(0, 2_000), (2_000, 2_001)]


def test_normalize_cues_drops_blank_text():
    cues = normalize_cues(_slice(0, [(0, 1_000, 'a'), (1_000, 2_000, '   ')]))
    assert [cue.text for cue in cues] == ['a']


def test_render_srt_block_shape():
    cues = normalize_cues(_slice(0, [(0, 4_200, '第一句'), (4_200, 8_000, '第二句')]))
    text = render_srt(cues)
    assert text == (
        '1\n00:00:00,000 --> 00:00:04,200\n第一句\n'
        '\n'
        '2\n00:00:04,200 --> 00:00:08,000\n第二句\n'
    )


def test_marker_pattern():
    assert MARKER_PATTERN.findall('联系 [PHONE_1] 或 [EMAIL_2]，编号 [ID_CARD_12]') == [
        '[PHONE_1]', '[EMAIL_2]', '[ID_CARD_12]',
    ]
    assert MARKER_PATTERN.findall('正常的方括号 [备注] 与 [A] 不算标记') == []
    assert MARKER_PATTERN.findall('小写 [phone_1] 不是约定格式') == []
