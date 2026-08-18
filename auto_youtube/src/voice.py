# VOICEVOX音声合成モジュール
#
# 入力: output/<slug>/script.json（script_gen.py が出力した状態。各行に speech / subtitle）
# 出力:
#   - output/<slug>/audio/<3桁連番>.wav（各行の音声）
#   - output/<slug>/script.json を上書き。各行に duration（秒） / audio_path（script.json
#     からの相対パス）を追加し、description 先頭にクレジット表記を挿入する。
#     video.py はこの duration / audio_path を前提に読む。
#
# CLAUDE.md 不変ルール:
#   - VOICEVOXは http://127.0.0.1:50021 に常駐している前提。疎通確認に失敗したら
#     「VOICEVOXを起動してください」と表示して終了する（自動起動は試みない）。
#   - 合成は必ず2段階（/audio_query → /synthesis）。
#   - speaker ID は config.yaml（STATE.md由来）の値のみを使う。コード内にハードコードしない。
#   - クレジット表記文字列は省略禁止で動画説明文の先頭に挿入する。

import argparse
import json
import sys
import wave
from pathlib import Path

import requests
import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.yaml"

DRY_RUN_LINE_COUNT = 3
REQUEST_TIMEOUT_SEC = 30


def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_script(script_path: Path) -> dict:
    if not script_path.is_file():
        print(f"NG: script.json が見つかりません: {script_path}")
        sys.exit(1)
    with open(script_path, encoding="utf-8") as f:
        return json.load(f)


def check_engine(base_url: str) -> None:
    """VOICEVOXエンジンの疎通確認。失敗しても自動起動は試みず、案内して終了する。"""
    try:
        res = requests.get(f"{base_url}/version", timeout=5)
    except requests.exceptions.ConnectionError:
        print(f"NG: {base_url} に接続できません。")
        print("VOICEVOXを起動してください。")
        sys.exit(1)
    except requests.exceptions.Timeout:
        print(f"NG: {base_url} への接続がタイムアウトしました。")
        print("VOICEVOXを起動してください。")
        sys.exit(1)

    if res.status_code != 200:
        print(f"NG: /version が異常なステータスコードを返しました: {res.status_code}")
        print("VOICEVOXを起動してください。")
        sys.exit(1)


def synthesize(base_url: str, speaker_id: int, text: str) -> bytes:
    """2段階合成: /audio_query でクエリ取得 → /synthesis でwavバイト列取得。"""
    query_res = requests.post(
        f"{base_url}/audio_query",
        params={"text": text, "speaker": speaker_id},
        timeout=REQUEST_TIMEOUT_SEC,
    )
    if query_res.status_code != 200:
        print(f"NG: /audio_query が異常なステータスコードを返しました: {query_res.status_code}")
        sys.exit(1)
    query_json = query_res.json()

    synth_res = requests.post(
        f"{base_url}/synthesis",
        params={"speaker": speaker_id},
        json=query_json,
        timeout=REQUEST_TIMEOUT_SEC,
    )
    if synth_res.status_code != 200:
        print(f"NG: /synthesis が異常なステータスコードを返しました: {synth_res.status_code}")
        sys.exit(1)

    return synth_res.content


def wav_duration_sec(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return frames / float(rate)


def insert_credit(description: str, credit_text: str) -> str:
    """動画説明文の先頭にクレジット表記を必ず挿入する（省略禁止）。"""
    if "{credit}" in description:
        return description.replace("{credit}", credit_text, 1)
    return f"{credit_text}\n\n{description}"


def main():
    parser = argparse.ArgumentParser(description="VOICEVOX音声合成モジュール")
    parser.add_argument("slug", help="output/<slug>/ のslug")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            f"lines を先頭{DRY_RUN_LINE_COUNT}行だけに絞って音声合成を試す"
            "（script.json への書き込みは行わない）"
        ),
    )
    args = parser.parse_args()

    config = load_config()
    voicevox_config = config.get("voicevox", {}) or {}
    host = voicevox_config.get("host", "127.0.0.1")
    port = voicevox_config.get("port", 50021)
    speaker_id = voicevox_config.get("speaker_id")
    credit_text = voicevox_config.get("credit_text", "") or ""
    base_url = f"http://{host}:{port}"

    if speaker_id is None:
        print("NG: config.yaml の voicevox.speaker_id が未設定です（STATE.mdでは未測定の可能性）。")
        print("AIが推測で埋めることはできません。人間が値を設定してください。")
        sys.exit(1)
    if not credit_text:
        print("NG: config.yaml の voicevox.credit_text が未設定です。")
        print("AIが推測で埋めることはできません。人間が値を設定してください。")
        sys.exit(1)

    output_dir = BASE_DIR / config["output_dir"]
    script_dir = output_dir / args.slug
    script_path = script_dir / "script.json"

    script = load_script(script_path)
    lines = script.get("lines", [])
    if not lines:
        print("NG: script.json の lines が空です。")
        sys.exit(1)

    target_lines = lines[:DRY_RUN_LINE_COUNT] if args.dry_run else lines

    check_engine(base_url)

    audio_dir = script_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    for line in target_lines:
        line_id = line["id"]
        speech = line.get("speech", "")
        if not speech:
            print(f"NG: line id={line_id} に speech がありません。")
            sys.exit(1)

        wav_bytes = synthesize(base_url, speaker_id, speech)

        wav_filename = f"{line_id:03d}.wav"
        wav_path = audio_dir / wav_filename
        with open(wav_path, "wb") as f:
            f.write(wav_bytes)

        duration = wav_duration_sec(wav_path)

        print(f"OK: line id={line_id} 音声合成完了（{duration:.2f}秒）: {wav_path}")

        if not args.dry_run:
            line["audio_path"] = f"audio/{wav_filename}"
            line["duration"] = duration

    if args.dry_run:
        print("dry-run: script.json への書き込みは行いませんでした。")
        return

    script["description"] = insert_credit(script.get("description", ""), credit_text)

    with open(script_path, "w", encoding="utf-8") as f:
        json.dump(script, f, ensure_ascii=False, indent=2)

    print(f"script.json を更新しました: {script_path}")


if __name__ == "__main__":
    main()
