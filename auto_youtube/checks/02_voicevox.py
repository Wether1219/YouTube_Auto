"""
VOICEVOXチェック: エンジンへの疎通確認と /speakers の一覧表示。
単体実行: python checks/02_voicevox.py
起動確認に失敗した場合は「VOICEVOXを起動してください」と表示して終了する。
自動起動は試みない（CLAUDE.md不変ルール）。
修復は行わない。
"""

import sys

import requests

VOICEVOX_BASE_URL = "http://127.0.0.1:50021"


def main() -> int:
    print("=== 02_voicevox: VOICEVOX疎通チェック ===")

    try:
        res = requests.get(f"{VOICEVOX_BASE_URL}/speakers", timeout=5)
    except requests.exceptions.ConnectionError:
        print(f"NG: {VOICEVOX_BASE_URL} に接続できません。")
        print("VOICEVOXを起動してください。")
        return 1
    except requests.exceptions.Timeout:
        print(f"NG: {VOICEVOX_BASE_URL} への接続がタイムアウトしました。")
        print("VOICEVOXを起動してください。")
        return 1

    if res.status_code != 200:
        print(f"NG: /speakers が異常なステータスコードを返しました: {res.status_code}")
        return 1

    speakers = res.json()
    if not speakers:
        print("NG: /speakers のレスポンスが空です。")
        return 1

    print(f"OK: VOICEVOXエンジンに接続できました（{VOICEVOX_BASE_URL}）")
    print("--- speaker一覧 (ID / 名前 / スタイル名) ---")
    for speaker in speakers:
        name = speaker.get("name", "不明")
        for style in speaker.get("styles", []):
            style_id = style.get("id")
            style_name = style.get("name", "不明")
            print(f"ID={style_id}\tキャラ名={name}\tスタイル={style_name}")

    print("結果: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
