# 不変ルール（変更禁止・毎回参照すること）

## MoviePy
- moviepy>=2.0 を使う。requirements.txt でバージョン固定する。
- `from moviepy.editor import *` は **禁止**（v2で削除済み）。`from moviepy import VideoFileClip, TextClip, ...` を使う。
- v1系メソッドは使用禁止。対応表:
  - set_duration  → with_duration
  - set_position  → with_position
  - set_audio     → with_audio
  - set_start     → with_start
  - subclip       → subclipped
  - resize/crop等 → with_effects([Resized(...), Crop(...)])
- TextClip は `font=` に **フォントファイルの絶対パス** が必須。省略するとPillowのデフォルトフォントになり日本語が豆腐になる。
- ImageMagickは不要（v2はPillowで描画する）。ImageMagickの設定コードを書かないこと。

## VOICEVOX
- エンジンは http://127.0.0.1:50021 で常駐している前提。起動確認に失敗したら「VOICEVOXを起動してください」と出して終了する（勝手に起動を試みない）。
- 合成は必ず2段階:
  1. POST /audio_query  params={"text":..., "speaker":...}   → クエリJSON取得
  2. POST /synthesis    params={"speaker":...} json=クエリ    → wavバイト列
- speaker ID は STATE.md の値のみ使う。コード内にハードコードしない。
- 生成音声のクレジット表記文字列は STATE.md の値を、動画説明文の先頭に必ず挿入する。省略は規約違反。

## YouTube
- `status.privacyStatus` の既定は必ず "private"。"public" はCLIの明示フラグでしか指定できないようにする。
- `status.selfDeclaredMadeForKids` は必須項目。config で指定する。
- 合成音声・AI生成を含むため `status.containsSyntheticMedia` を True にする。
- クォータ: videos.insert = 1600 units / 既定上限 10,000 per day。アップロード前に本日の実行回数をローカルカウンタで確認し、超える場合は実行前に停止する。

## セキュリティ
- client_secrets.json, token.json, *.wav, output/ は .gitignore に入れる。
- APIキー・トークンをログやコミットに出さない。

## 推測禁止
- STATE.md に「未測定」と書かれた値は、AIが埋めてはならない。人間の入力を待って停止する。

## 言語設定
- 常に日本語で会話・応答する
- コードコメントも日本語で記述する
- エラーメッセージの説明も日本語で行う