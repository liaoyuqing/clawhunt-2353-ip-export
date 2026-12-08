"""SRT 校验脚本：时间码从 00:00:00,000 起、严格单调递增、格式合法。

用法:
    python scripts/verify_srt.py samples/ip-0f2b7c1e-20261208.zip

逐条检查：
  1) 压缩包内每份 .srt 从 1 开始连续编号；
  2) 第一条字幕 start 必须等于 00:00:00,000；
  3) 每条的 end > start，且下一条 start >= 上一条 end（单调递增、不重叠）；
  4) 时间码格式必须是 HH:MM:SS,mmm。
"""
from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

TIMECODE = re.compile(r'^(\d{2}):(\d{2}):(\d{2}),(\d{3})$')
CUE_LINE = re.compile(r'^(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})$')


def to_milliseconds(value: str) -> int:
    match = TIMECODE.match(value)
    if not match:
        raise ValueError(f'非法时间码: {value}')
    hours, minutes, seconds, millis = (int(part) for part in match.groups())
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis


def parse_srt(text: str) -> list[dict[str, object]]:
    cues: list[dict[str, object]] = []
    blocks = [block for block in text.replace('\r\n', '\n').strip().split('\n\n') if block.strip()]
    for block in blocks:
        lines = block.split('\n')
        if len(lines) < 3:
            raise ValueError(f'字幕块少于 3 行: {block[:60]!r}')
        index = lines[0].strip()
        timing = CUE_LINE.match(lines[1].strip())
        if not timing:
            raise ValueError(f'时间码行非法: {lines[1]!r}')
        cues.append(
            {
                'index': index,
                'start_ms': to_milliseconds(timing.group(1)),
                'end_ms': to_milliseconds(timing.group(2)),
                'start_text': timing.group(1),
                'end_text': timing.group(2),
                'text': '\n'.join(lines[2:]).strip(),
            }
        )
    return cues


def verify_file(name: str, payload: bytes, failures: list[str]) -> None:
    try:
        cues = parse_srt(payload.decode('utf-8'))
    except (UnicodeDecodeError, ValueError) as exc:
        failures.append(f'{name}: 解析失败 {exc}')
        return
    if not cues:
        failures.append(f'{name}: 没有字幕')
        return
    expected_index = 1
    for cue in cues:
        if str(cue['index']) != str(expected_index):
            failures.append(f'{name}: 第 {expected_index} 条序号为 {cue["index"]}')
        expected_index += 1
        if int(cue['end_ms']) <= int(cue['start_ms']):
            failures.append(f'{name}: 第 {cue["index"]} 条 end <= start')
    if cues[0]['start_ms'] != 0:
        failures.append(f'{name}: 首条不是 00:00:00,000（实际 {cues[0]["start_text"]}）')
    for previous, current in zip(cues, cues[1:]):
        if int(current['start_ms']) < int(previous['end_ms']):
            failures.append(
                f'{name}: 第 {current["index"]} 条与上一条重叠 '
                f'({previous["end_text"]} -> {current["start_text"]})'
            )
    print(
        f'{name}: {len(cues)} 条 | 首条 {cues[0]["start_text"]} | 末条结束 {cues[-1]["end_text"]}'
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='校验 SRT 字幕包时间码')
    parser.add_argument('archives', nargs='+', help='一个或多个 srt 字幕 zip')
    args = parser.parse_args(argv)
    failures: list[str] = []
    for archive_path in args.archives:
        path = Path(archive_path)
        if not path.is_file():
            failures.append(f'{path}: 文件不存在')
            continue
        with zipfile.ZipFile(path) as archive:
            names = sorted(name for name in archive.namelist() if name.endswith('.srt'))
            if not names:
                failures.append(f'{path.name}: 压缩包内没有 .srt')
            for name in names:
                verify_file(f'{path.name}!{name}', archive.read(name), failures)
    if failures:
        print('校验失败:')
        for item in failures:
            print(f'  - {item}')
        return 1
    print('校验通过: 全部字幕文件从 00:00:00,000 起且时间码单调递增')
    return 0


if __name__ == '__main__':
    sys.exit(main())
