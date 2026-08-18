# 動画生成モジュール
#
# 入力: output/<slug>/script.json
#   voice.py（未実装）が各行に以下のフィールドを埋めた状態を前提とする。
#     - duration:    float。その行の音声の長さ（秒）
#     - audio_path:  str。script.json からの相対パス（例: "audio/001.wav"）
#   duration / audio_path が欠けている行があれば、AIが推測することなく停止する
#   （CLAUDE.md 推測禁止ルール）。
#
# 出力: output/<slug>/video.mp4（--dry-run 時は output/<slug>/video_dryrun.mp4）
#
# CLAUDE.md 不変ルール:
#   - from moviepy.editor import * は禁止。from moviepy import ... を使う。
#   - set_* 系メソッドは禁止。with_* を使う。
#   - TextClip の font は絶対パス必須。

import argparse
import json
import sys
from pathlib import Path

import yaml
from moviepy import (
    AudioFileClip,
    ColorClip,
    CompositeVideoClip,
    ImageClip,
    TextClip,
    concatenate_audioclips,
    concatenate_videoclips,
)
from moviepy.video.fx import Resize

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.yaml"

DRY_RUN_LINE_COUNT = 3


def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_script(script_path: Path) -> dict:
    if not script_path.is_file():
        print(f"NG: script.json が見つかりません: {script_path}")
        sys.exit(1)
    with open(script_path, encoding="utf-8") as f:
        return json.load(f)


def build_background_clip(config: dict, width: int, height: int, duration: float):
    """config の background 設定に従って背景クリップを作る（単色 or 画像1枚。動画背景は非対応）。"""
    bg_config = config.get("background", {}) or {}
    bg_type = bg_config.get("type", "color")

    if bg_type == "color":
        color = tuple(bg_config.get("color", [0, 0, 0]))
        return ColorClip(size=(width, height), color=color).with_duration(duration)

    if bg_type == "image":
        image_path = bg_config.get("image_path", "") or ""
        if not image_path:
            print("NG: background.type が image ですが image_path が未設定です。")
            sys.exit(1)
        if not Path(image_path).is_file():
            print(f"NG: 背景画像が見つかりません: {image_path}")
            sys.exit(1)
        return (
            ImageClip(image_path)
            .with_effects([Resize(new_size=(width, height))])
            .with_duration(duration)
        )

    print(f"NG: background.type が不正です（color / image のみ対応）: {bg_type}")
    sys.exit(1)


def build_subtitle_clip(text: str, config: dict, width: int, height: int, duration: float, font_path: str):
    subtitle_config = config.get("subtitle", {}) or {}
    font_size = subtitle_config.get("font_size", 60)
    color = subtitle_config.get("color", "white")
    position_from_bottom = subtitle_config.get("position_from_bottom", 80)

    subtitle_width = 1600
    clip = TextClip(
        font=font_path,
        text=text,
        font_size=font_size,
        color=color,
        method="caption",
        size=(subtitle_width, None),
        text_align="center",
    ).with_duration(duration)

    x = (width - subtitle_width) // 2
    y = height - position_from_bottom - clip.h
    return clip.with_position((x, y))


def build_scene(line: dict, script_dir: Path, config: dict, width: int, height: int, fps: int, font_path: str, margin_sec: float):
    line_id = line.get("id")

    duration = line.get("duration")
    if duration is None:
        print(f"NG: line id={line_id} に duration がありません。voice.py を先に実行してください。")
        sys.exit(1)

    audio_path_value = line.get("audio_path")
    if not audio_path_value:
        print(f"NG: line id={line_id} に audio_path がありません。voice.py を先に実行してください。")
        sys.exit(1)

    audio_path = script_dir / audio_path_value
    if not audio_path.is_file():
        print(f"NG: 音声ファイルが見つかりません: {audio_path}")
        sys.exit(1)

    subtitle = line.get("subtitle", "")

    scene_duration = duration + margin_sec

    background = build_background_clip(config, width, height, scene_duration)
    subtitle_clip = build_subtitle_clip(subtitle, config, width, height, scene_duration, font_path)
    video_clip = CompositeVideoClip([background, subtitle_clip]).with_duration(scene_duration)

    audio_clip = AudioFileClip(str(audio_path))

    return video_clip, audio_clip


def build_video(script: dict, script_dir: Path, config: dict, dry_run: bool) -> tuple:
    video_config = config.get("video", {}) or {}
    width = video_config.get("width", 1920)
    height = video_config.get("height", 1080)
    fps = video_config.get("fps", 30)
    margin_sec = video_config.get("margin_sec", 0.0)

    font_path = (config.get("font", {}) or {}).get("path", "") or ""
    if not font_path:
        print("NG: config.yaml の font.path が未設定です（STATE.mdでは FONT_PATH が未測定）。")
        print("AIが推測で埋めることはできません。人間がフォントの絶対パスを設定してください。")
        sys.exit(1)
    if not Path(font_path).is_absolute() or not Path(font_path).is_file():
        print(f"NG: font.path が不正、またはファイルが存在しません: {font_path}")
        sys.exit(1)

    lines = script.get("lines", [])
    if dry_run:
        lines = lines[:DRY_RUN_LINE_COUNT]

    if not lines:
        print("NG: script.json の lines が空です。")
        sys.exit(1)

    video_clips = []
    audio_clips = []
    for line in lines:
        video_clip, audio_clip = build_scene(
            line, script_dir, config, width, height, fps, font_path, margin_sec
        )
        video_clips.append(video_clip)
        audio_clips.append(audio_clip)

    final_video = concatenate_videoclips(video_clips)
    final_audio = concatenate_audioclips(audio_clips)
    final_video = final_video.with_audio(final_audio)

    return final_video, fps


def main():
    parser = argparse.ArgumentParser(description="動画生成モジュール")
    parser.add_argument("slug", help="output/<slug>/ のslug")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=f"lines を先頭{DRY_RUN_LINE_COUNT}行だけに絞って短時間で確認する",
    )
    args = parser.parse_args()

    config = load_config()
    output_dir = BASE_DIR / config["output_dir"]
    script_dir = output_dir / args.slug
    script_path = script_dir / "script.json"

    script = load_script(script_path)

    final_video, fps = build_video(script, script_dir, config, args.dry_run)

    out_filename = "video_dryrun.mp4" if args.dry_run else "video.mp4"
    out_path = script_dir / out_filename

    final_video.write_videofile(
        str(out_path),
        fps=fps,
        codec="libx264",
        audio_codec="aac",
    )

    print(f"動画を出力しました: {out_path}")


if __name__ == "__main__":
    main()
