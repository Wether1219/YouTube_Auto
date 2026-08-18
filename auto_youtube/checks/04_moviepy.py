"""
MoviePyチェック: 3秒の黒背景＋日本語テキストのmp4を1本出力する。
単体実行: python checks/04_moviepy.py
moviepy>=2.0 のAPIのみを使用する（from moviepy.editor import * は禁止、v1系メソッドも禁止）。
FONT_PATHが未設定（未測定）の場合は、AIが推測せず停止する（推測禁止ルール）。
修復は行わない。
"""

import os
import sys

import yaml
from moviepy import ColorClip, CompositeVideoClip, TextClip

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.yaml")
OUTPUT_PATH = os.path.join(BASE_DIR, "output", "moviepy_check.mp4")
TEST_TEXT = "日本語テスト"
DURATION_SEC = 3


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main() -> int:
    print("=== 04_moviepy: MoviePy動作チェック ===")

    config = load_config()
    font_path = (config.get("font", {}) or {}).get("path", "") or ""
    video_conf = config.get("video", {}) or {}
    width = video_conf.get("width", 1920)
    height = video_conf.get("height", 1080)
    fps = video_conf.get("fps", 30)

    if not font_path:
        print("NG: config.yaml の font.path が未設定です（STATE.mdでは FONT_PATH が未測定）。")
        print("AIが推測で埋めることはできません。人間がフォントの絶対パスを設定してください。")
        return 1

    if not os.path.isabs(font_path) or not os.path.isfile(font_path):
        print(f"NG: font.path が不正、またはファイルが存在しません: {font_path}")
        return 1

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    try:
        background = ColorClip(size=(width, height), color=(0, 0, 0)).with_duration(DURATION_SEC)
        text_clip = (
            TextClip(font=font_path, text=TEST_TEXT, font_size=80, color="white")
            .with_duration(DURATION_SEC)
            .with_position("center")
        )
        composite = CompositeVideoClip([background, text_clip])
        composite.write_videofile(OUTPUT_PATH, fps=fps, codec="libx264", audio=False, logger=None)
    except Exception as e:
        print(f"NG: MoviePyでの動画生成に失敗しました。原因: {e}")
        return 1

    if not os.path.isfile(OUTPUT_PATH):
        print("NG: mp4ファイルが出力されませんでした。")
        return 1

    print(f"OK: mp4を出力しました: {OUTPUT_PATH}")
    print("結果: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
