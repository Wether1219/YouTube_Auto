"""
フォントチェック: config.yaml の font.path で指定されたフォントで
「日本語テスト」という文字列をPNGに描画し、豆腐化していないか目視確認できるようにする。
単体実行: python checks/03_font.py
ImageMagickは使わずPillowで描画する（CLAUDE.md不変ルール）。
FONT_PATHが未設定（未測定）の場合は、AIが推測せず停止する（推測禁止ルール）。
修復は行わない。
"""

import os
import sys

import yaml
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.yaml")
OUTPUT_PATH = os.path.join(BASE_DIR, "output", "font_check.png")
TEST_TEXT = "日本語テスト"


def load_font_path() -> str:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    return (config.get("font", {}) or {}).get("path", "") or ""


def main() -> int:
    print("=== 03_font: フォントチェック ===")

    font_path = load_font_path()
    if not font_path:
        print("NG: config.yaml の font.path が未設定です（STATE.mdでは FONT_PATH が未測定）。")
        print("AIが推測で埋めることはできません。人間がフォントの絶対パスを設定してください。")
        return 1

    if not os.path.isabs(font_path):
        print(f"NG: font.path は絶対パスで指定してください。現在の値: {font_path}")
        return 1

    if not os.path.isfile(font_path):
        print(f"NG: 指定されたフォントファイルが存在しません: {font_path}")
        return 1

    try:
        font = ImageFont.truetype(font_path, size=64)
    except OSError as e:
        print(f"NG: フォントファイルの読み込みに失敗しました: {font_path} 原因: {e}")
        return 1

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    image = Image.new("RGB", (640, 200), color="white")
    draw = ImageDraw.Draw(image)
    draw.text((20, 60), TEST_TEXT, font=font, fill="black")
    image.save(OUTPUT_PATH)

    print(f"OK: フォント読み込み成功: {font_path}")
    print(f"OK: PNGを出力しました: {OUTPUT_PATH}")
    print("目視確認: 出力されたPNGを開き、文字が豆腐（□）になっていないか確認してください。")
    print("結果: OK（目視確認は人間が行うこと）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
