# lockbox

指定した時間内、設定ファイルに登録したアプリおよびGoogle Chrome上の特定URL（`chrome://extensions/` や任意サイト）へのアクセスをローカルでブロックする自分専用CLIツール。

## 機能

- `lockbox run` : 何時間何分ロックするか指定し、`y` で確認後にロックを開始（未起動なら監視プロセスも自動でバックグラウンド起動）
- `lockbox status` : 現在のロック状態・残り時間・解除予定時刻を表示
- `lockbox watch` : バックグラウンド監視プロセスを起動（ロック中はブロック、解除時に通知）
- `lockbox help` : 使い方を表示

## 前提条件

- Python 3
- macOS / Linux / Windows
- WindowsでChromeのURLブロックを使う場合のみ、事前に `pip install pygetwindow` を実行

## ファイル構成

任意のフォルダに `lockbox.py` を1つ配置する。実行時に以下のファイルがホームディレクトリに自動生成される。

- `~/.lockbox_until` : ロック解除予定時刻（Unixタイムスタンプ）
- `~/.lockbox_watch.pid` : 監視プロセスのPID（二重起動防止用）
- `~/.lockbox_config.json` : ブロック対象のアプリ名・URL一覧

## ブロック対象の設定（`~/.lockbox_config.json`）

初回ロック実行時に自動生成される。以下のように `"apps"` と `"urls"` を書き換えるだけで対象を増減できる（監視プロセスの再起動は不要）。
```json
{
  "apps": [
    "Discord",
    "Slack"
  ],
  "urls": [
    "chrome://extensions",
    "https://x.com",
    "https://www.youtube.com"
  ]
}
```
- `apps` : 終了させるアプリ名（macOSは `killall` で指定する名前、Windowsはプロセス名 / `.exe` 省略可）
- `urls` : Chromeで開いたらタブを閉じるURL（macOSは前方一致、Windowsはウィンドウタイトルへの部分一致でChromeごと終了）

## 使い方

### 1. コマンドのエイリアス登録（macOS / Linux）

どのディレクトリからでも `lockbox` コマンドを使えるようにするため、`~/.zshrc`（または `~/.bash_profile`）に追記する。

echo "alias lockbox='python3 /Users/あなた/lockbox.py'" >> ~/.zshrc
source ~/.zshrc

※ `/Users/あなた/lockbox.py` は実際のフルパスに書き換える。

### 2. 基本操作

ロックを開始する（監視プロセスも自動でバックグラウンド起動されるため、`nohup` 等は不要）:
lockbox run

時間・分を入力し、確認プロンプトで `y` を入力するとロックが開始される。そのままターミナルを閉じても監視は続く。

残り時間を確認する:
lockbox status

### 3. バックグラウンド自動再起動の登録（macOS / launchd・任意）

`lockbox run` だけで自動起動するため通常は不要だが、強制終了（kill）やPC再起動後も自動復帰させたい場合は `~/Library/LaunchAgents/com.user.discordlock.plist` を作成する。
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
※ `/Users/あなた/lockbox.py` および Python のパス（`which python3` で確認）は環境に合わせて書き換える。

登録コマンド:
launchctl load ~/Library/LaunchAgents/com.user.discordlock.plist

スクリプトを書き換えた場合（再読み込み）:
launchctl unload ~/Library/LaunchAgents/com.user.discordlock.plist
launchctl load ~/Library/LaunchAgents/com.user.discordlock.plist

稼働確認:
launchctl list | grep discordlock
ps aux | grep lockbox.py

## 通知について

指定時刻を過ぎてロック中から解除へ切り替わったタイミングで、1回だけデスクトップ通知（macOSはサウンド付き）が表示される。PCがスリープしていた場合は、復帰して解除判定が通ったタイミングで通知される。

## 解除のハードルを上げる小技

- スクリプトや `~/.lockbox_until`、`~/.lockbox_config.json` の読み書き権限を制限する（`chmod` や macOS の `sudo chflags uchg` など）。
- ブラウザ版Discord（`discord.com` 等）も塞ぎたい場合は、`hosts` ファイルに `127.0.0.1 discord.com` などを追記する。
- Chromeのポリシー（macOSの `URLBlocklist` やWindowsレジストリ）で `chrome://extensions` をブロックすると、スクリプト停止時も設定画面を開けなくなる。
- 解除手順のメモを手元に残さない。

## 注意事項

- ローカル完結のため、OSの管理者権限やセーフモードを用いれば技術的には解除可能。
- `lockbox run` 実行時、`~/.lockbox_watch.pid` によって二重起動を防止している（`launchd` で常駐している場合も重複しない）。
- 監視プロセス（`watch`）は指定時間経過後も待機状態で動き続ける（CPU・メモリ消費はほぼゼロ）。