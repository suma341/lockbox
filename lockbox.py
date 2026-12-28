import os
import sys
import time
import platform
import subprocess
from datetime import datetime
import json

LOCK_FILE = os.path.expanduser("~/.lockbox_until")
PID_FILE = os.path.expanduser("~/.lockbox_watch.pid")
IS_WINDOWS = platform.system() == "Windows"

if IS_WINDOWS:
    try:
        import pygetwindow as gw
    except ImportError:
        gw = None

CONFIG_FILE = os.path.expanduser("~/.lockbox_config.json")
DEFAULT_CONFIG = {
    "apps": ["Discord"],
    "urls": ["chrome://extensions"]
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, ensure_ascii=False, indent=2)
        return DEFAULT_CONFIG
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return DEFAULT_CONFIG

def get_unlock_time():
    if not os.path.exists(LOCK_FILE):
        return None
    try:
        with open(LOCK_FILE, "r") as f:
            return float(f.read().strip())
    except Exception:
        return None

def is_locked():
    unlock_time = get_unlock_time()
    return unlock_time is not None and time.time() < unlock_time

def is_watch_running():
    """すでに監視プロセスが裏で動いているか確認する（二重起動防止）"""
    if not os.path.exists(PID_FILE):
        return False
    try:
        with open(PID_FILE, "r") as f:
            pid = int(f.read().strip())
        os.kill(pid, 0)  # プロセスが存在するかチェック（終了はさせない）
        return True
    except (ValueError, OSError):
        return False

def start_watch_background():
    """watch をターミナルから切り離してバックグラウンドで自動起動する"""
    if is_watch_running():
        print("（監視プロセスはすでにバックグラウンドで稼働中です）")
        return

    script_path = os.path.abspath(__file__)

    if IS_WINDOWS:
        python_exe = sys.executable.replace("python.exe", "pythonw.exe")
        subprocess.Popen(
            [python_exe, script_path, "watch"],
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
    else:
        subprocess.Popen(
            [sys.executable, script_path, "watch"],
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
    print("監視プロセスをバックグラウンドで起動しました。")

def cmd_run():
    try:
        hours_input = input("何時間ロックしますか？（0でもOK）: ").strip()
        minutes_input = input("何分ロックしますか？（0でもOK）: ").strip()

        hours = int(hours_input) if hours_input else 0
        minutes = int(minutes_input) if minutes_input else 0
        total_seconds = (hours * 3600) + (minutes * 60)

        if total_seconds <= 0:
            print("1分以上の時間を指定してください。")
            return

        unlock_time = time.time() + total_seconds
        unlock_str = datetime.fromtimestamp(unlock_time).strftime("%Y/%m/%d %H:%M:%S")

        print(f"\nロック時間: {hours}時間{minutes}分間")
        print(f"解除予定時刻: {unlock_str}")
        confirm = input("この指定時間でよろしいですか？ (y/n): ").strip().lower()

        if confirm == "y":
            with open(LOCK_FILE, "w") as f:
                f.write(str(unlock_time))
            print("🔒 ロックを開始しました。")
            start_watch_background()
        else:
            print("キャンセルしました。")
    except ValueError:
        print("半角の数字（整数）で入力してください。")

def cmd_status():
    unlock_time = get_unlock_time()
    if unlock_time is None:
        print("現在はロックされていません。")
        return

    remaining = unlock_time - time.time()
    if remaining <= 0:
        print("現在はロックされていません（解除済みです）。")
    else:
        hours = int(remaining // 3600)
        minutes = int((remaining % 3600) // 60)
        seconds = int(remaining % 60)
        unlock_str = datetime.fromtimestamp(unlock_time).strftime("%Y/%m/%d %H:%M:%S")

        print("🔒 ロック中")
        print(f"残り時間: {hours}時間 {minutes}分 {seconds}秒")
        print(f"解除予定: {unlock_str}")

def notify_unlocked():
    title = "lockbox ロック解除"
    message = "指定時間が経過しました。Discordと拡張機能を利用できます。"
    if IS_WINDOWS:
        ps_script = f'''
        Add-Type -AssemblyName System.Windows.Forms
        [System.Windows.Forms.MessageBox]::Show("{message}", "{title}")
        '''
        subprocess.Popen(["powershell", "-Command", ps_script],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        script = f'display notification "{message}" with title "{title}" sound name "Glass"'
        subprocess.run(["osascript", "-e", script],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def kill_blocked_apps(apps):
    for app in apps:
        if IS_WINDOWS:
            exe_name = app if app.lower().endswith(".exe") else f"{app}.exe"
            subprocess.run(["taskkill", "/F", "/IM", exe_name],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run(["killall", app],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def block_blocked_urls(urls):
    if not urls:
        return
    if IS_WINDOWS:
        # Windowsはウィンドウタイトルにキーワードが含まれていたら閉じる簡易版
        if gw is None:
            return
        try:
            active = gw.getActiveWindow()
            if active and "Google Chrome" in active.title:
                for keyword in urls:
                    if keyword.lower() in active.title.lower():
                        subprocess.run(["taskkill", "/F", "/IM", "chrome.exe"],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        break
        except Exception:
            pass
    else:
        # macOS: アクティブなタブのURLがどれかに一致したらタブだけ閉じる
        url_conditions = " or ".join([f'currentURL starts with "{u}"' for u in urls])
        script = f'''
        tell application "System Events"
            if exists process "Google Chrome" then
                tell application "Google Chrome"
                    if (count of windows) > 0 then
                        set currentURL to URL of active tab of front window
                        if {url_conditions} then
                            close active tab of front window
                        end if
                    end if
                end tell
            end if
        end tell
        '''
        subprocess.run(["osascript", "-e", script],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def cmd_watch():
    # 自分のプロセスIDを記録（二重起動の防止用）
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))

    was_locked = is_locked()
    print("監視を開始しました...")
    try:
        while True:
            currently_locked = is_locked()
            if currently_locked:
                config = load_config()
                kill_blocked_apps(config["apps"])
                block_blocked_urls(config["urls"])
            elif was_locked and not currently_locked:
                notify_unlocked()
            was_locked = currently_locked
            time.sleep(1)
    finally:
        if os.path.exists(PID_FILE):
            os.remove(PID_FILE)

def cmd_timer():
    unlock_time = get_unlock_time()
    if unlock_time is None or time.time() >= unlock_time:
        print("現在はロックされていません。")
        return

    unlock_str = datetime.fromtimestamp(unlock_time).strftime("%Y/%m/%d %H:%M:%S")
    print(f"解除予定: {unlock_str}（Ctrl+C で表示のみ終了）")

    try:
        while True:
            remaining = unlock_time - time.time()
            if remaining <= 0:
                print("\r残り: 0時間 0分 0秒 — ロックが解除されました！   ")
                break

            hours = int(remaining // 3600)
            minutes = int((remaining % 3600) // 60)
            seconds = int(remaining % 60)
            # \r で行頭に戻し、end="" と flush=True で同じ行を上書き表示する
            print(f"\r残り: {hours}時間 {minutes:02d}分 {seconds:02d}秒   ", end="", flush=True)
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nタイマー表示を終了しました（ロックと監視は継続中）。")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使い方:")
        print("  lockbox run     ロックを開始する（監視も自動起動）")
        print("  lockbox status  残り時間を確認する")
        print("  lockbox watch   監視プロセスを起動する")
        sys.exit(0)

    command = sys.argv[1]
    if command == "run":
        cmd_run()
    elif command == "status":
        cmd_status()
    elif command == "watch":
        cmd_watch()
    elif command == "help":
        print("使い方:")
        print("  lockbox run     ロックを開始する（監視も自動起動）")
        print("  lockbox status  残り時間を確認する")
        print("  lockbox watch   監視プロセスを起動する")
    elif command == "timer":
        cmd_timer()
    else:
        print(f"不明なコマンドです: {command}")
        print("使用可能: run / status / watch")