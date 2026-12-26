# lockbox

指定した時間内、DiscordアプリおよびGoogle Chromeの拡張機能管理画面（`chrome://extensions/`）へのアクセスをローカルでブロックする自分専用CLIツール。

## 機能

- `lockbox run` : 何時間何分ロックするか指定し、`y` で確認後にロックを開始
- `lockbox status` : 現在のロック状態・残り時間・解除予定時刻を表示
- `lockbox watch` : バックグラウンド監視プロセスを起動（ロック中はブロック、解除時に通知）

## 前提条件

- Python 3
- macOS / Linux / Windows
- WindowsでChrome拡張機能のブロックを使う場合のみ、事前に `pip install pygetwindow` を実行

## ファイル構成

任意のフォルダに `lockbox.py` を1つ配置する。

- ロック状態（解除予定のUnixタイムスタンプ）は `~/.lockbox_until` に保存される。

## 使い方

### 1. コマンドのエイリアス登録（macOS / Linux）

どのディレクトリからでも `lockbox` コマンドを使えるようにするため、`~/.zshrc`（または `~/.bash_profile`）に以下を追記する。
```zsh
echo "alias lockbox='python3 /Users/あなた/lockbox.py'" >> ~/.zshrc
```
※ `/Users/あなた/lockbox.py` は実際のフルパスに書き換える。

追記後、以下で設定を反映する。
```zsh
source ~/.zshrc
```
### 2. バックグラウンド自動再起動の登録（macOS / launchd）

ターミナルを閉じても動作し続け、強制終了（kill）やPC再起動後も自動復帰するように `~/Library/LaunchAgents/com.user.discordlock.plist` を作成する。

```plist
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.user.discordlock</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/Users/あなた/lockbox.py</string>
        <string>watch</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>
```

※ `/Users/あなた/lockbox.py` は実際のフルパスに書き換える。

作成後、以下のコマンドで登録する。
```zsh
launchctl load ~/Library/LaunchAgents/com.user.discordlock.plist
```

#### スクリプトを書き換えた場合（再読み込み）
```zsh
launchctl unload ~/Library/LaunchAgents/com.user.discordlock.plist
launchctl load ~/Library/LaunchAgents/com.user.discordlock.plist
```

#### launchd を使わず一時的にバックグラウンド実行する場合

macOS / Linux:
```zsh
nohup python3 /Users/あなた/lockbox.py watch > /dev/null 2>&1 &
```
Windows:
```powershell
start "" pythonw C:\path\to\lockbox.py watch
```
動作確認（macOS / Linux）:
`ps aux | grep lockbox.py`

## 基本操作

### ロックを開始する

`lockbox run`

時間・分を入力し、確認プロンプトで `y` を入力するとロックが開始される。

### 残り時間を確認する

`lockbox status`

### 通知について

指定時刻を過ぎてロック中から解除へ切り替わったタイミングで、1回だけデスクトップ通知（macOSはサウンド付き）が表示される。PCがスリープしていた場合は、復帰して解除判定が通ったタイミングで通知される。

## 解除のハードルを上げる小技

- スクリプトや `~/.lockbox_until` の読み書き権限を制限する（`chmod` や macOS の `sudo chflags uchg` など）。
- ブラウザ版Discord（`discord.com` 等）も塞ぎたい場合は、`hosts` ファイルに `127.0.0.1 discord.com` などを追記する。
- Chromeのポリシー（macOSの `URLBlocklist` やWindowsレジストリ）で `chrome://extensions` をブロックすると、スクリプト停止時も設定画面を開けなくなる。
- 解除手順のメモを手元に残さない。

## 注意事項

- ローカル完結のため、OSの管理者権限やセーフモードを用いれば技術的には解除可能。
- `lockbox run` 実行時、同じディレクトリに `lockbox.py` があり `watch` が常駐していれば、即座に監視・ブロックが適用される。
- スクリプトの監視プロセス（`watch`）は指定時間経過後も待機状態で動き続ける（CPU・メモリ消費はほぼゼロ）。# lockbox
