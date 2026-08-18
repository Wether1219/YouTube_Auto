# 台本生成モジュール
# 現段階では文章生成ロジックは未実装。テーマとlines数を受け取り、
# 固定フォーマットのダミー台本(script.json)を出力してI/Oを固める。

import argparse
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.yaml"

TITLE_MAX_ZENKAKU = 32  # 全角換算の最大文字数
TAG_MAX_COUNT = 10
TAG_MAX_LEN = 30
SPEECH_MAX_SECONDS = 12
# ダミー生成時の目安。日本語の読み上げ速度を概ね 1秒=6文字 として、
# 12秒以内に収まる文字数の上限を余裕を持って設定する。
SPEECH_MAX_CHARS = 60


def load_config() -> dict:
    """config.yaml を読み込む。"""
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def zenkaku_len(text: str) -> int:
    """全角換算の文字数を返す（半角文字は0.5文字として計算）。"""
    total = 0.0
    for ch in text:
        east_asian_width = unicodedata.east_asian_width(ch)
        total += 1.0 if east_asian_width in ("F", "W", "A") else 0.5
    return total


def truncate_to_zenkaku(text: str, max_zenkaku: int) -> str:
    """全角換算で max_zenkaku 文字以内になるよう先頭から切り詰める。"""
    result = ""
    for ch in text:
        candidate = result + ch
        if zenkaku_len(candidate) > max_zenkaku:
            break
        result = candidate
    return result


def make_slug(theme: str) -> str:
    """テーマ文字列と生成時刻から出力ディレクトリ用のslugを作る。
    日本語テーマはファイルパスに使えない/扱いにくい文字を含むため、
    タイムスタンプを主体にし、テーマから抽出できたASCII英数字があれば付加する。
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ascii_part = re.sub(r"[^0-9A-Za-z]+", "", theme).lower()[:20]
    if ascii_part:
        return f"{timestamp}_{ascii_part}"
    return timestamp


def split_speech(text: str, max_chars: int) -> list[str]:
    """speech用テキストを max_chars 以内のチャンクに分割する。"""
    chunks = []
    remaining = text
    while remaining:
        chunks.append(remaining[:max_chars])
        remaining = remaining[max_chars:]
    return chunks or [""]


def build_dummy_lines(theme: str, line_count: int) -> list[dict]:
    """テーマとlines数からダミーの台本行を生成する。
    speech（読み上げ用）とsubtitle（画面表示用）は別々に持たせる。
    """
    lines = []
    for i in range(1, line_count + 1):
        speech = f"これはダミー台本の{i}行目です。テーマは{theme}についてです。"
        subtitle = f"[ダミー {i}行目] テーマ: {theme}"

        for chunk in split_speech(speech, SPEECH_MAX_CHARS):
            lines.append(
                {
                    "id": len(lines) + 1,
                    "speech": chunk,
                    "subtitle": subtitle,
                }
            )
    return lines


def build_script(theme: str, line_count: int) -> dict:
    title = truncate_to_zenkaku(f"{theme}について徹底解説", TITLE_MAX_ZENKAKU)

    description = (
        "{credit}\n\n"
        f"この動画では「{theme}」について解説します。\n"
        "（ダミー説明文。文章生成の実装は後回し）"
    )

    tags = [theme[:TAG_MAX_LEN], "ゆっくり解説"[:TAG_MAX_LEN]]
    tags = tags[:TAG_MAX_COUNT]

    lines = build_dummy_lines(theme, line_count)

    return {
        "theme": theme,
        "title": title,
        "description": description,
        "tags": tags,
        "lines": lines,
    }


def main():
    parser = argparse.ArgumentParser(description="台本生成モジュール（ダミー実装）")
    parser.add_argument("theme", help="テーマ文字列")
    parser.add_argument(
        "--lines", type=int, default=5, help="生成するダミー行数（既定: 5）"
    )
    args = parser.parse_args()

    config = load_config()
    output_dir = BASE_DIR / config["output_dir"]

    slug = make_slug(args.theme)
    out_path = output_dir / slug / "script.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    script = build_script(args.theme, args.lines)

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(script, f, ensure_ascii=False, indent=2)

    print(f"台本を出力しました: {out_path}")


if __name__ == "__main__":
    main()
