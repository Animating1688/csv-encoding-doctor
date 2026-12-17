#!/usr/bin/env python3
"""Diagnose and convert CSV/TSV encoding and delimiter problems.

The script is deliberately offline and uses only the Python standard library.
It never modifies the input file; conversion writes a new file.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable


MAX_SAMPLE_BYTES = 256 * 1024
MAX_PREVIEW_ROWS = 20
MAX_CELL_CHARS = 120

# A small, practical frequency table. It is not a language model: it only
# helps choose between encodings that both decode without errors.
COMMON_CJK = set(
    "的一是在不了有和人这中大为上个国我以要他时来用们生到作地于出就分对成会可主发年动同工"
    "也能下过子说产种面而方后多定行学法所民得经十三之进着等部度家电力里如水化高自二理起"
    "小物现实加量都两体制机当使点从业本去把性好应开它合还因由其些然前外天政四日那社义事"
    "平形相全表间样与关各重新线内数正心反你明看原又么利比或但质气第向道命此变条只没结解"
    "问意建月公无系军很情者最立代想已通并提直题党程展五果料象员革位入常文总次品式活设及"
    "管特件长求老头基资边流路级少图山统接知较将组见计别她手角期根论运农指几九区强放决西"
    "被干做必战先回则任取据处队南给色光门即保治北造百规热领七海口东导器压志世金增争济阶"
    "油思术极交受联什认六共权收证改清己美再采转更单风切打白教速花带安场身车例真务具万每"
    "目至达走积示议声报斗完类八离华名确才科张信马节话米整空元况今集温传土许步群广石记需"
    "段研界拉林律叫且究观越织装影算低持音众书布复容儿须际商非验连断深难近矿千周委素技备"
    "半办青省列习响约支般史感劳便团往酸历市克何除消构府称太准精值号率族维划选标写存候毛"
    "亲快效斯院查江型眼王按格养易置派层片始却专状育厂京识适属圆包火住调满县局照参红细引"
    "听该铁价严龙飞"
    "這個們為來時說會對國學發後動種開還實點體問間樣關機電書見長頭經進東車門話達業務員"
    "與從無義氣業產權證務應開關設計劃標準寫識認語讀聽讓給帶總號數變條結問題風雲龍馬鳥魚"
)

ENCODING_LABELS = {
    "ascii": "ASCII",
    "utf-8-sig": "UTF-8 with BOM",
    "utf-8": "UTF-8",
    "gb18030": "GB18030 / GBK",
    "gbk": "GBK",
    "big5": "Big5",
    "utf-16": "UTF-16",
    "utf-16-le": "UTF-16 LE",
    "utf-16-be": "UTF-16 BE",
    "utf-32": "UTF-32",
    "utf-32-le": "UTF-32 LE",
    "utf-32-be": "UTF-32 BE",
    "latin-1": "Latin-1",
}

DELIMITER_LABELS = {
    ",": "comma",
    "\t": "tab",
    ";": "semicolon",
    "|": "pipe",
}


@dataclass
class Candidate:
    encoding: str
    label: str
    score: float
    reason: str = ""


@dataclass
class Report:
    path: str
    size_bytes: int
    bom: str | None
    encoding: str | None
    encoding_label: str | None
    encoding_candidates: list[dict]
    delimiter: str | None
    delimiter_label: str | None
    rows: int
    columns: int
    header: list[str]
    inconsistent_rows: list[dict]
    empty_rows: list[int]
    preview: list[list[str]]
    warnings: list[str] = field(default_factory=list)
    converted_to: str | None = None


def _detect_bom(data: bytes) -> str | None:
    if data.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    if data.startswith(b"\xff\xfe\x00\x00"):
        return "utf-32-le"
    if data.startswith(b"\x00\x00\xfe\xff"):
        return "utf-32-be"
    if data.startswith(b"\xff\xfe"):
        return "utf-16-le"
    if data.startswith(b"\xfe\xff"):
        return "utf-16-be"
    return None


def _bom_encoding(bom: str | None) -> str | None:
    if bom == "utf-8-sig":
        return bom
    if bom in {"utf-16-le", "utf-16-be"}:
        return "utf-16"
    if bom in {"utf-32-le", "utf-32-be"}:
        return "utf-32"
    return None


def _text_score(text: str) -> float:
    """Score decoded text for plausibility (0..1)."""
    if not text:
        return 0.0
    sample = text[:20000]
    total = 0
    good = 0
    cjk = 0
    control = 0
    replacement = 0
    for ch in sample:
        if ch == "\ufffd":
            replacement += 1
            total += 1
            continue
        code = ord(ch)
        if ch in "\r\n\t":
            good += 1
            total += 1
            continue
        if code < 32 or code == 127:
            control += 1
            total += 1
            continue
        total += 1
        if 0x4E00 <= code <= 0x9FFF or 0x3400 <= code <= 0x4DBF:
            cjk += 1
            # Common characters are much stronger evidence than rare CJK
            # code points, which both GB18030 and Big5 can produce.
            good += 1.0 if ch in COMMON_CJK else 0.55
        elif ch in COMMON_CJK:
            good += 1
        elif 32 <= code <= 126:
            good += 1
        elif code >= 0x80:
            # Any printable non-ASCII character is weak evidence, but better
            # than control characters or replacement characters.
            good += 0.35
    if total == 0:
        return 0.0
    score = good / total
    if replacement:
        score *= 0.2
    if control:
        score *= max(0.1, 1 - control / max(1, total))
    if cjk:
        score += min(0.15, cjk / max(1, total) * 0.3)
    return max(0.0, min(1.0, score))


def _candidate_encodings(data: bytes) -> list[Candidate]:
    bom = _detect_bom(data)
    if all(byte < 128 for byte in data[:MAX_SAMPLE_BYTES]):
        return [Candidate("ascii", ENCODING_LABELS["ascii"], 1.0, "ASCII bytes")]

    if bom:
        enc = _bom_encoding(bom)
        if enc:
            try:
                text = data.decode(enc)
                return [
                    Candidate(
                        enc,
                        ENCODING_LABELS.get(enc, enc),
                        1.0,
                        f"BOM {bom}",
                    )
                ]
            except UnicodeDecodeError:
                pass

    order = [
        ("utf-8", "UTF-8"),
        ("gb18030", "GB18030 / GBK"),
        ("big5", "Big5"),
        ("utf-16", "UTF-16"),
        ("utf-16-le", "UTF-16 LE"),
        ("utf-16-be", "UTF-16 BE"),
        ("latin-1", "Latin-1"),
    ]
    candidates: list[Candidate] = []
    for enc, label in order:
        try:
            text = data.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
        score = _text_score(text)
        if enc == "latin-1":
            # Latin-1 always decodes; keep it only as a low-confidence fallback.
            score *= 0.45
        candidates.append(Candidate(enc, label, round(score, 4)))
    candidates.sort(key=lambda item: (-item.score, order.index((item.encoding, item.label)) if (item.encoding, item.label) in order else 99))
    return candidates


def _decode_with(data: bytes, encoding: str | None) -> tuple[str, str]:
    if encoding:
        try:
            return data.decode(encoding), encoding
        except (UnicodeDecodeError, LookupError) as exc:
            raise ValueError(f"无法用 {encoding} 解码：{exc}") from exc
    candidates = _candidate_encodings(data)
    if not candidates:
        raise ValueError("无法识别文件编码")
    best = candidates[0]
    try:
        return data.decode(best.encoding), best.encoding
    except (UnicodeDecodeError, LookupError) as exc:
        raise ValueError(f"无法用 {best.encoding} 解码：{exc}") from exc


def _detect_delimiter(text: str, sample_lines: int = 30) -> tuple[str | None, str | None, list[str]]:
    lines = []
    for line in text.splitlines():
        if line.strip():
            lines.append(line)
        if len(lines) >= sample_lines:
            break
    if not lines:
        return None, None, []

    sample = "\n".join(lines)
    best_delim: str | None = None
    best_score = -1.0
    best_label: str | None = None
    notes: list[str] = []

    sniffer_hint = None
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
        sniffer_hint = dialect.delimiter
    except csv.Error:
        pass

    for delim in [",", "\t", ";", "|"]:
        try:
            rows = list(csv.reader(io.StringIO(sample), delimiter=delim))
        except csv.Error:
            continue
        widths = [len(row) for row in rows if row]
        if not widths:
            continue
        mode_width, mode_count = Counter(widths).most_common(1)[0]
        if mode_width <= 1:
            continue
        consistency = mode_count / len(widths)
        score = consistency * (mode_width - 1)
        if delim == sniffer_hint:
            score += 0.25
        if score > best_score:
            best_score = score
            best_delim = delim
            best_label = DELIMITER_LABELS.get(delim, repr(delim))

    if best_delim is None:
        return None, None, ["未检测到分隔符（可能是单列文件）"]
    return best_delim, best_label, notes


def _parse_rows(text: str, delimiter: str | None) -> list[list[str]]:
    if delimiter is None:
        return [[line] for line in text.splitlines()]
    return list(csv.reader(io.StringIO(text), delimiter=delimiter))


def _truncate(value: str, limit: int = MAX_CELL_CHARS) -> str:
    value = value.replace("\r", "\\r").replace("\n", "\\n")
    if len(value) <= limit:
        return value
    return value[: limit - 1] + "…"


def diagnose(
    path: Path,
    *,
    encoding: str | None = None,
    delimiter: str | None = None,
    preview_rows: int = 3,
) -> Report:
    data = path.read_bytes()
    warnings: list[str] = []
    bom = _detect_bom(data)
    if not data:
        return Report(
            path=str(path),
            size_bytes=0,
            bom=None,
            encoding=None,
            encoding_label=None,
            encoding_candidates=[],
            delimiter=None,
            delimiter_label=None,
            rows=0,
            columns=0,
            header=[],
            inconsistent_rows=[],
            empty_rows=[],
            preview=[],
            warnings=["文件为空"],
        )

    candidates = _candidate_encodings(data)
    chosen_encoding = encoding
    if chosen_encoding:
        try:
            text = data.decode(chosen_encoding)
        except (UnicodeDecodeError, LookupError) as exc:
            raise ValueError(f"无法用 {chosen_encoding} 解码：{exc}") from exc
    else:
        text, chosen_encoding = _decode_with(data, None)
        if len(candidates) > 1 and candidates[0].score - candidates[1].score < 0.08:
            warnings.append(
                "多个编码都能解码且得分接近，已按启发式选择；如有乱码请用 --encoding 指定"
            )

    if bom and chosen_encoding in {"utf-8-sig", "utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be"}:
        if chosen_encoding == "utf-8-sig":
            pass

    if chosen_encoding == "ascii":
        warnings.append("文件是纯 ASCII，无法唯一判断原始编码（UTF-8/GBK 均可）")
        chosen_encoding = "ascii"

    if delimiter is None:
        delimiter, delimiter_label, delimiter_notes = _detect_delimiter(text)
        warnings.extend(delimiter_notes)
    else:
        delimiter_label = DELIMITER_LABELS.get(delimiter, repr(delimiter))

    rows = _parse_rows(text, delimiter)
    if rows and any(rows):
        non_empty = [row for row in rows if any(cell.strip() for cell in row)]
        expected_width = len(non_empty[0]) if non_empty else 0
        header = non_empty[0] if non_empty else []
        inconsistent = []
        empty_rows = []
        for index, row in enumerate(rows, start=1):
            if not any(cell.strip() for cell in row):
                empty_rows.append(index)
                continue
            if len(row) != expected_width:
                inconsistent.append(
                    {
                        "row": index,
                        "fields": len(row),
                        "expected": expected_width,
                    }
                )
        if inconsistent:
            warnings.append(
                f"{len(inconsistent)} 行的列数与首行不一致（首行 {expected_width} 列）"
            )
        if empty_rows:
            warnings.append(f"{len(empty_rows)} 个空行")
        columns = expected_width
        total_rows = len(rows)
        preview = [
            [_truncate(cell) for cell in row]
            for row in rows[: max(0, preview_rows)]
        ]
    else:
        header = []
        inconsistent = []
        empty_rows = []
        columns = 0
        total_rows = 0
        preview = []

    return Report(
        path=str(path),
        size_bytes=len(data),
        bom=bom,
        encoding=chosen_encoding,
        encoding_label=ENCODING_LABELS.get(chosen_encoding or "", chosen_encoding),
        encoding_candidates=[asdict(item) for item in candidates[:5]],
        delimiter=delimiter,
        delimiter_label=delimiter_label,
        rows=total_rows,
        columns=columns,
        header=header,
        inconsistent_rows=inconsistent,
        empty_rows=empty_rows,
        preview=preview,
        warnings=warnings,
    )


def convert(
    path: Path,
    out_path: Path,
    *,
    encoding: str | None = None,
    delimiter: str | None = None,
    bom: bool = False,
    out_delimiter: str | None = None,
) -> Report:
    report = diagnose(path, encoding=encoding, delimiter=delimiter)
    if out_path.exists():
        raise FileExistsError(f"输出文件已存在，拒绝覆盖：{out_path}")
    data = path.read_bytes()
    text, chosen_encoding = _decode_with(data, encoding)
    if chosen_encoding == "utf-8-sig":
        text = text.lstrip("\ufeff")
    if out_delimiter:
        if delimiter is None:
            delimiter = report.delimiter
        rows = _parse_rows(text, delimiter)
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=out_delimiter, lineterminator="\n")
        writer.writerows(rows)
        text = buffer.getvalue()
    encoded = text.encode("utf-8-sig" if bom else "utf-8")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(encoded)
    report.converted_to = str(out_path)
    return report


def render_text(report: Report) -> str:
    lines = [
        f"文件: {report.path}",
        f"大小: {report.size_bytes} bytes",
        f"BOM: {report.bom or '无'}",
        f"编码: {report.encoding} ({report.encoding_label})",
        f"分隔符: {report.delimiter_label or '未检测到'} ({repr(report.delimiter) if report.delimiter else 'N/A'})",
        f"行数: {report.rows}，列数: {report.columns}",
    ]
    if report.header:
        lines.append("表头: " + " | ".join(_truncate(cell, 40) for cell in report.header))
    if report.inconsistent_rows:
        lines.append("列数不一致的行（前 10 个）:")
        for item in report.inconsistent_rows[:10]:
            lines.append(
                f"  - 第 {item['row']} 行: {item['fields']} 列（期望 {item['expected']} 列）"
            )
    if report.empty_rows:
        lines.append(f"空行: {', '.join(map(str, report.empty_rows[:10]))}")
    if report.preview:
        lines.append("预览（前几行）:")
        for row in report.preview:
            lines.append("  " + " | ".join(_truncate(cell, 40) for cell in row))
    if report.warnings:
        lines.append("警告:")
        for warning in report.warnings:
            lines.append(f"  - {warning}")
    if report.converted_to:
        lines.append(f"已转换写入: {report.converted_to}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="诊断 CSV/TSV 的编码、BOM、分隔符和列数问题；默认只读，不修改原文件。"
    )
    parser.add_argument("path", type=Path, help="CSV/TSV 文件路径")
    parser.add_argument("--encoding", help="强制指定输入编码（如 gb18030、utf-8-sig）")
    parser.add_argument("--delimiter", help="强制指定分隔符（如 ','、';'、'\\t'、'|'）")
    parser.add_argument("--json", action="store_true", help="输出 JSON 报告")
    parser.add_argument("--preview", type=int, default=3, help="预览行数（默认 3）")
    parser.add_argument("--write-utf8", type=Path, help="解码后写入新的 UTF-8 文件")
    parser.add_argument("--write-utf8-bom", type=Path, help="解码后写入新的 UTF-8 BOM 文件")
    parser.add_argument("--out-delimiter", help="转换时输出分隔符（如 ','、';'、'\\t'）")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    path: Path = args.path
    if not path.is_file():
        print(f"错误: 文件不存在或不是普通文件: {path}", file=sys.stderr)
        return 2
    try:
        delimiter = args.delimiter
        if delimiter == "\\t":
            delimiter = "\t"
        out_delimiter = args.out_delimiter
        if out_delimiter == "\\t":
            out_delimiter = "\t"
        if args.write_utf8 and args.write_utf8_bom:
            print("错误: 不能同时指定 --write-utf8 和 --write-utf8-bom", file=sys.stderr)
            return 2
        if args.write_utf8:
            report = convert(
                path,
                args.write_utf8,
                encoding=args.encoding,
                delimiter=delimiter,
                bom=False,
                out_delimiter=out_delimiter,
            )
        elif args.write_utf8_bom:
            report = convert(
                path,
                args.write_utf8_bom,
                encoding=args.encoding,
                delimiter=delimiter,
                bom=True,
                out_delimiter=out_delimiter,
            )
        else:
            report = diagnose(
                path,
                encoding=args.encoding,
                delimiter=delimiter,
                preview_rows=max(0, min(args.preview, MAX_PREVIEW_ROWS)),
            )
    except (OSError, ValueError, FileExistsError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    else:
        print(render_text(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
