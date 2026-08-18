"""
YouTube認証チェック: OAuth認証を通し、自分のチャンネル名を表示するだけ。
単体実行: python checks/05_youtube_auth.py
アップロードは一切行わない。修復は行わない。
"""

import os
import sys

import yaml
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/youtube.readonly"]

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.yaml")


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_path(path: str) -> str:
    if os.path.isabs(path):
        return path
    return os.path.join(BASE_DIR, path)


def main() -> int:
    print("=== 05_youtube_auth: YouTube OAuth認証チェック ===")

    config = load_config()
    youtube_conf = config.get("youtube", {}) or {}
    client_secrets_path = resolve_path(youtube_conf.get("client_secrets_path", "client_secrets.json"))
    token_path = resolve_path(youtube_conf.get("token_path", "token.json"))

    if not os.path.isfile(client_secrets_path):
        print(f"NG: client_secrets.json が見つかりません: {client_secrets_path}")
        print("Google Cloud ConsoleからOAuthクライアントの認証情報をダウンロードして配置してください。")
        return 1

    credentials = None
    if os.path.isfile(token_path):
        try:
            credentials = Credentials.from_authorized_user_file(token_path, SCOPES)
        except ValueError as e:
            print(f"NG: token.json の読み込みに失敗しました。原因: {e}")
            return 1

    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            try:
                credentials.refresh(Request())
            except Exception as e:
                print(f"NG: トークンのリフレッシュに失敗しました。原因: {e}")
                return 1
        else:
            try:
                flow = InstalledAppFlow.from_client_secrets_file(client_secrets_path, SCOPES)
                credentials = flow.run_local_server(port=0)
            except Exception as e:
                print(f"NG: OAuth認証フローに失敗しました。原因: {e}")
                return 1

        with open(token_path, "w", encoding="utf-8") as f:
            f.write(credentials.to_json())

    try:
        youtube = build("youtube", "v3", credentials=credentials)
        response = youtube.channels().list(part="snippet", mine=True).execute()
    except Exception as e:
        print(f"NG: YouTube APIの呼び出しに失敗しました。原因: {e}")
        return 1

    items = response.get("items", [])
    if not items:
        print("NG: チャンネル情報が取得できませんでした。")
        return 1

    channel_title = items[0]["snippet"]["title"]
    print(f"OK: 認証に成功しました。チャンネル名: {channel_title}")
    print("結果: OK（アップロードは行っていません）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
