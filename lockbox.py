import os
import sys
import time
import platform
import subprocess
from datetime import datetime

LOCK_FILE = os.path.expanduser("~/.lockbox_until")
IS_WINDOWS = platform.system() == "Windows"

if IS_WINDOWS:
    try:
        import pygetwindow as gw
    except ImportError:
        gw = None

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

def kill_discord():
    if IS_WINDOWS:
        subprocess.run(["taskkill", "/F", "/IM", "Discord.exe"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.run(["killall", "Discord"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def block_chrome_extensions():
    if IS_WINDOWS:
        if gw is None:
            return
        try:
            active = gw.getActiveWindow()
            if active and "Google Chrome" in active.title:
                if "拡張機能" in active.title or "Extensions" in active.title:
                    subprocess.run(["taskkill", "/F", "/IM", "chrome.exe"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
    else:
        script = '''
        tell application "System Events"
            if exists process "Google Chrome" then
                tell application "Google Chrome"
                    if (count of windows) > 0 then
                        set currentURL to URL of active tab of front window
                        if currentURL starts with "chrome://extensions" then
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
    was_locked = is_locked()
    print("監視を開始しました...")
    while True:
        currently_locked = is_locked()
        if currently_locked:
            kill_discord()
            block_chrome_extensions()
        elif was_locked and not currently_locked:
            notify_unlocked()
        was_locked = currently_locked
        time.sleep(1)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使い方:")
        print("  lockbox run     ロックを開始する")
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
        print("  lockbox run     ロックを開始する")
        print("  lockbox status  残り時間を確認する")
        print("  lockbox watch   監視プロセスを起動する")
    else:
        print(f"不明なコマンドです: {command}")
        print("使用可能: run / status / watch")