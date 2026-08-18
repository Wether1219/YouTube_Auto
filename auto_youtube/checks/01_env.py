"""
環境チェック: Pythonバージョンと必要パッケージのimport可否を確認する。
単体実行: python checks/01_env.py
修復は行わない。OK/NGと原因のみを表示する。
"""

import sys

REQUIRED_PYTHON = (3, 10)

REQUIRED_PACKAGES = [
    ("moviepy", "moviepy"),
    ("requests", "requests"),
    ("yaml", "PyYAML"),
    ("PIL", "Pillow"),
    ("google.auth", "google-auth"),
    ("google_auth_oauthlib", "google-auth-oauthlib"),
    ("googleapiclient", "google-api-python-client"),
]


def check_python_version() -> bool:
    current = sys.version_info[:2]
    if current >= REQUIRED_PYTHON:
        print(f"OK: Pythonバージョン {sys.version.split()[0]} (要求: {REQUIRED_PYTHON[0]}.{REQUIRED_PYTHON[1]}以上)")
        return True
    print(
        f"NG: Pythonバージョンが不足しています。"
        f" 現在: {sys.version.split()[0]} / 要求: {REQUIRED_PYTHON[0]}.{REQUIRED_PYTHON[1]}以上"
    )
    return False


def check_packages() -> bool:
    all_ok = True
    for module_name, package_name in REQUIRED_PACKAGES:
        try:
            __import__(module_name)
            print(f"OK: {package_name} をimportできました（モジュール名: {module_name}）")
        except ImportError as e:
            all_ok = False
            print(f"NG: {package_name} のimportに失敗しました（モジュール名: {module_name}）。原因: {e}")
    return all_ok


def main() -> int:
    print("=== 01_env: 環境チェック ===")
    ok_version = check_python_version()
    ok_packages = check_packages()

    if ok_version and ok_packages:
        print("結果: OK")
        return 0

    print("結果: NG（上記の原因を確認してください。修復はこのスクリプトでは行いません）")
    return 1


if __name__ == "__main__":
    sys.exit(main())
