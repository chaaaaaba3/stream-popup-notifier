# Stream Popup Notifier v0.9.0

Current version: v0.9.0
Supported platforms: Kick / YouTube / TwitCasting / ふわっち
Distribution: Windows installer and ZIP releases
Security: API keys and tokens are stored in OS keyring, not JSON
Architecture: provider-based platform modules

Kick / YouTube / TwitCasting / ふわっち の配信開始を検知して、OSネイティブ通知と可愛い独自ポップアップで知らせるPythonデスクトップアプリです。v0.9.0では、ふわっちを公開Web情報を使った試験的対応として追加しました。`app/platforms/base.py` に共通の `LiveStatus` と `StreamProvider` を置いているため、プラットフォームごとの処理を差し替えやすい構成です。

## 機能

- システムトレイ常駐
- Kick配信者の追加、編集、削除
- Kick URL または slug で配信者を登録
- YouTubeチャンネルID、channel URL、handle URLで配信者を登録
- YouTube登録時のチャンネル名自動取得
- TwitCasting URL または screen_id で配信者を登録
- ふわっちURL または ユーザーIDで配信者を登録（試験的対応）
- 30〜300秒のチェック間隔
- 配信開始時のOSネイティブ通知
- customtkinter製の独自ポップアップ
- 同じ配信IDの重複通知防止
- `keyring` によるKick API認証情報の安全な保存
- `keyring` によるYouTube APIキーの安全な保存
- `keyring` によるTwitCasting Access Tokenの安全な保存
- ログ表示画面
- 最終確認時刻とチェック失敗表示
- 配信中、お気に入り、通常、無効の順で表示
- 配信者ごとのお気に入りとメモ
- サムネイルがない時の可愛いデフォルト画像
- 独自ポップアップ表示時だけ鳴る通知音ON/OFF
- 独自ポップアップの表示位置選択（右下、右上、左下、左上）
- 設定画面からのテーマ切り替え
- APIに接続しない通知テスト
- JSON破損時の自動初期化と `.broken` バックアップ
- 素材ファイル欠落時の安全な代替表示
- Windows向けPyInstaller onedirビルド
- 二重起動防止
- 配布用ZIP作成
- Inno SetupによるWindowsインストーラー作成
- ゆめふわ系のアプリアイコンとトレイアイコン
- 設定画面から開ける「このアプリについて」

## v0.9.0のふわっち試験的対応

v0.9.0では、ふわっちを試験的に追加しました。これは「ふわっち公式外部API対応」ではありません。ログイン不要で取得できる公開Web情報を使い、公開profileの `live` 情報から配信中かどうかを確認します。

ふわっち対応ではログインCookie、個人アカウント情報、セッション情報は使いません。コメント取得、視聴参加系POST、アイテム関連処理、録画系処理も行いません。配信中の場合だけ公開live詳細を取得し、配信ID、配信者名、配信タイトル、配信URL、サムネイルURLを既存の通知へ渡します。

ふわっちは公開Web情報を使った試験的対応のため、ふわっち側の仕様変更で検知できなくなる可能性があります。チェック間隔は最低でも5〜10分以上を推奨します。アプリ全体のチェック間隔が短い場合でも、ふわっちProvider側で同じ配信者への短時間連続アクセスを抑制します。取得失敗時もKick / YouTube / TwitCastingのチェックは止めません。

登録例:

```text
https://whowatch.tv/profile/w:example
https://whowatch.tv/w:example
w:example
t:example
```

## v0.8.0のテーマ切り替え

設定画面の「テーマ」から、アプリの見た目を切り替えられます。選択したテーマは `data/config.json` に保存され、未設定の場合は `ゆめふわ` が使われます。テーマ選択欄には小さなプレビューカードがあり、背景、カード、ボタン、バッジ、文字色の雰囲気を確認できます。

選べるテーマ:

- `ゆめふわ`: 既定テーマです。ピンク、白、淡い光、雲、羽、きらめきを控えめに使います。
- `ゆめふわライト`: 淡いピンク背景とグレー文字の明るいテーマです。配信者一覧と配信なしカードにやさしいクリーム色を使います。
- `病みかわ`: 紫とピンクを基調にした暗背景テーマです。メインボタンは紫寄りにして、少しネオン感を足しつつ文字の読みやすさを優先します。
- `シンプルダーク`: 装飾を抑えた実用重視の暗色テーマです。白いメインボタンとグレー文字で、長時間使っても疲れにくい配色を目指しています。
- `レトロPC`: 青い見出し、淡いパネル、ぷっくりしたボタンを使うオリジナルのレトロPC風テーマです。

テーマを保存すると、メイン画面は再描画され、次に開く設定画面、About画面、配信者追加画面、独自ポップアップにも反映されます。OSネイティブ通知の見た目はWindows側に従います。

## Python環境の作り方

Python 3.11以上を用意してください。

```powershell
cd stream_popup_notifier
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 起動方法

Windowsでは、`start_app.bat` をダブルクリックすると起動できます。初回だけ `.venv` の作成と必要ライブラリのインストールを行い、次回からはそのままアプリを起動します。既存の `.venv` が壊れている場合は、自動で作り直します。

手動で起動する場合は以下です。

```powershell
python -m app.main
```

初回起動時は設定画面が開きます。ウィンドウの×ボタンでは終了せず、トレイに隠れて監視を続けます。

## Windows exe版の作り方

v0.4ではPyInstallerのonedir形式でWindows向けexeを作れます。onefile化、インストーラー作成、コード署名はまだ行いません。

```powershell
cd stream_popup_notifier
.\build_windows.bat
```

`build_windows.bat` は必要に応じてビルド専用の `.build-venv` を作成し、`requirements-dev.txt` のPyInstallerをインストールしてからビルドします。既存の `build` と対象の `dist/StreamPopupNotifier` は作り直します。

ビルド後は以下を起動してください。

```text
dist/StreamPopupNotifier/StreamPopupNotifier.exe
```

配布するときは `StreamPopupNotifier.exe` だけではなく、`dist/StreamPopupNotifier` フォルダごと渡してください。PyInstallerのonedir形式では、exe以外の内部ファイルも実行に必要です。

黒いコンソール画面なしの通常版は `build_windows.bat`、起動ログを見たいデバッグ版は以下を使います。

```powershell
.\build_windows_debug.bat
```

デバッグ版は `dist/StreamPopupNotifierDebug/StreamPopupNotifierDebug.exe` に出力します。

## Windows ZIP版の作り方

配布用ZIPは以下で作成します。

```powershell
cd stream_popup_notifier
.\package_windows.bat
```

作成されるZIP:

```text
release/StreamPopupNotifier_v0.9.0_windows.zip
```

ZIPを展開すると `StreamPopupNotifier` フォルダができます。その中の `StreamPopupNotifier.exe` をダブルクリックして起動してください。ZIPには開発中の `data` や `logs` を入れません。必要な `data/config.json`、`data/streamers.json`、`data/state.json`、`logs/app.log` は初回起動時にアプリが作成します。

展開後の `StreamPopupNotifier` フォルダは好きな場所へ移動して構いません。`assets`、`data`、`logs` はexeの近くで解決されます。

## Windowsインストーラー版の作り方

v0.6.0以降ではInno Setup 6を使って、Windowsの通常のアプリ一覧からアンインストールできるインストーラーを作れます。先にInno Setup 6をインストールしてください。

```powershell
cd stream_popup_notifier
.\build_windows.bat
.\build_installer.bat
```

`build_installer.bat` は `dist/StreamPopupNotifier/StreamPopupNotifier.exe` がない場合、先に `build_windows.bat` を実行します。その後、Inno Setupの `ISCC.exe` をPATHまたは標準的なインストール場所から探して、以下を作成します。

```text
release/StreamPopupNotifier_v0.9.0_setup_windows.exe
```

インストーラー版の既定インストール先は以下です。

```text
%LOCALAPPDATA%\Programs\StreamPopupNotifier
```

管理者権限なしで扱いやすい場所を使います。インストーラーには個人の `data/config.json`、`data/streamers.json`、`data/state.json`、`logs/app.log`、APIキーやTokenは含めません。初回起動時に必要な `data` と `logs` はアプリが作成します。既にインストール先に `data` や `logs` がある場合も、インストーラーはそれらを上書きしません。

インストール時はスタートメニューショートカットを作成します。デスクトップショートカットはインストーラー内の選択項目をONにした場合だけ作成します。Windows起動時の自動起動はv0.9.0でも追加していません。

コード署名はまだ行っていないため、友人に渡した時や初回実行時にWindows SmartScreenの警告が出る可能性があります。配布する場合は、GitHub Releaseに `StreamPopupNotifier_v0.9.0_setup_windows.exe` と `StreamPopupNotifier_v0.9.0_windows.zip` の両方を置くと選びやすいです。

## インストーラー版とZIP版の違い

インストーラー版は、スタートメニュー登録、選択式のデスクトップショートカット、Windowsのアプリ一覧からのアンインストールに対応します。インストール先は `%LOCALAPPDATA%\Programs\StreamPopupNotifier` です。

ZIP版は、展開したフォルダをそのまま使う方式です。USBメモリや任意フォルダに置きたい場合、またはインストール操作を避けたい場合に向いています。ZIP版も引き続きサポートします。

どちらの形式でも、APIキー、Client Secret、Access TokenはJSONや配布物には入りません。秘密情報はOSのkeyringに保存されます。

## exe版のdata / logs / assets

exe版でも保存が必要なファイルはexe内部ではなく、実行フォルダ側に作成します。

- `dist/StreamPopupNotifier/data/config.json`
- `dist/StreamPopupNotifier/data/streamers.json`
- `dist/StreamPopupNotifier/data/state.json`
- `dist/StreamPopupNotifier/logs/app.log`

JSONが空、壊れている、不正な形式の場合は、Python実行時と同じく初期値で作り直し、可能なら `.broken` バックアップを残します。

素材は `dist/StreamPopupNotifier/assets` を優先して読み込みます。`assets/default_thumbnail.png`、`assets/notification.wav`、`assets/app_icon.ico`、`assets/decor/*.png` が見つからない場合でも、アプリは落ちずに代替表示またはログ記録を行います。PyInstaller同梱側のassetsもフォールバックとして使います。

素材を差し替える場合は、`assets/default_thumbnail.png`、`assets/notification.wav`、`assets/app_icon.png`、`assets/app_icon.ico` を同じファイル名で置き換えてください。装飾PNGを差し替える場合は `assets/decor/` に透明背景PNGを置いてください。画像はPNGまたはICO、音声はWAVを推奨します。素材を削除しても起動はできますが、通知音は鳴らず、サムネイル、トレイアイコン、装飾はアプリ内の代替表示または非表示になります。

macOS版はWindowsで作ったexeを流用できません。macOS向けにする場合は、macOS上で別途PyInstallerビルドが必要です。

## Kick API設定方法

Kick Developerでアプリを作成し、Client ID と Client Secret を取得してください。設定画面の「Kick API設定」に入力して保存すると、値はJSONファイルではなくOSのkeyringへ保存されます。

保存済みの場合、設定画面には秘密情報そのものではなく「Client ID：保存済み」「Client Secret：保存済み」と表示します。変更したい場合だけ「変更する」から新しい値を入力してください。空欄で保存しても既存のkeyring保存値は削除されません。削除したい場合は「保存済み情報を削除」を押します。

「接続テスト」では保存済みのClient ID / Client Secretを使ってKick APIへ接続できるか確認できます。

このアプリはKick公式Public APIの以下を使います。

- App Access Token: `https://id.kick.com/oauth/token`
- Channels: `https://api.kick.com/public/v1/channels`
- Livestreams: `https://api.kick.com/public/v1/livestreams`

Kick側のアプリ設定で公開データ取得に必要な権限が不足している場合は、設定画面やログにやさしい日本語のエラーを表示します。

## YouTube API設定方法

Google Cloud ConsoleでYouTube Data API v3を有効化し、APIキーを作成してください。設定画面の「YouTube API設定」に入力して保存すると、APIキーはJSONファイルではなくOSのkeyringへ保存されます。

保存済みの場合、設定画面にはAPIキーそのものではなく「YouTube APIキー：保存済み」と表示します。変更したい場合だけ「変更する」から新しい値を入力してください。空欄で保存しても既存のkeyring保存値は削除されません。削除したい場合は「保存済み情報を削除」を押します。

「接続テスト」では保存済みのYouTube APIキーを使ってYouTube Data API v3へ接続できるか確認できます。YouTube側のクォータ上限、APIキー未保存、APIキーの設定ミス、通信エラーは画面上ではやさしい日本語で表示し、詳細はログへ残します。

YouTube Data APIはリクエストごとにクォータを消費します。YouTubeの配信チェックは `search.list`、ハンドルURLや表示名の解決は `channels.list` を使います。チェック間隔を短くしすぎたり、「今すぐチェック」を連続で押したりするとクォータを早く消費します。v0.3.1では短時間の連打を防ぐ簡単なガードを入れています。

v0.5ではYouTube APIのエラー表示を細かく分けています。APIキー未保存、APIキーの設定ミス、YouTube Data API v3が有効でない可能性、クォータ超過、チャンネルID不正、通信エラーは画面上では短く表示し、詳細は `logs/app.log` に残します。ライブ配信が見つからないだけの場合はエラー扱いにせず、配信者カードには `配信なし` と表示します。

## YouTubeチャンネルIDの登録方法

配信者追加 / 編集画面でプラットフォームに `YouTube` を選び、YouTubeチャンネルIDを入力してください。`UC...` で始まるチャンネルID、`https://www.youtube.com/channel/UC...` 形式、`https://www.youtube.com/@example` のようなハンドルURLに対応しています。

ハンドルURLを登録する場合は、保存済みのYouTube APIキーを使ってチャンネルIDへ変換します。APIキーが未保存の場合は、先に設定画面でYouTube APIキーを保存するか、`UC...` で始まるチャンネルIDを入力してください。カスタムURLや動画URLからの完全な自動解決はv0.3.1では未対応です。

表示名が空欄の場合、YouTube APIキーが保存されていればチャンネル名を取得して表示名として保存します。通信エラーやクォータ上限などで取得できない場合でも、登録画面は落ちず、チャンネルIDで保存できる場合は画面上に案内を表示します。

## TwitCasting API設定方法

TwitCastingのAPIv2で使うAccess Tokenを用意し、設定画面の「TwitCasting API設定」に入力して保存してください。Access TokenはJSONファイルではなくOSのkeyringへ保存されます。

OAuthでAccess Tokenを取得する場合は、Client ID、Client Secret、Redirect URIを `.env` に保存します。Client Secretは `data/config.json` やログには保存しません。

```powershell
Copy-Item .env.example .env
```

`.env` には以下を設定してください。Redirect URIはTwitCastingのアプリ設定に登録した値と完全に一致させます。

```text
TWITCASTING_CLIENT_ID=...
TWITCASTING_CLIENT_SECRET=...
TWITCASTING_REDIRECT_URI=http://localhost:17873/callback
```

通常は、以下の `login` コマンドを使います。小さなlocalhost受け取りサーバーを一時的に起動し、ブラウザで許可した後に戻ってきた `code` を自動でAccess Tokenへ交換します。

```powershell
python -m scripts.twitcasting_oauth login
```

成功するとAccess Tokenをkeyringへ保存し、`GET /verify_credentials` で接続確認します。Token値は画面にもログにも表示しません。

ブラウザで `localhost 接続が拒否されました` と表示される場合は、TwitCastingから戻ってくる先に受け取りサーバーが起動していない状態です。`authorize` だけでURLを開いた場合に起きやすいため、まずは `login` を使ってください。

手動で確認したい場合だけ、認可URLを作成してから戻りURLの `code` を自分で渡します。

```powershell
python -m scripts.twitcasting_oauth authorize
```

表示されたURLをブラウザで開いて許可し、戻ってきたURLの `state` が表示された値と一致することを確認してください。その後、戻ってきたURL全体、または `code` だけを使ってAccess Tokenを取得します。

```powershell
python -m scripts.twitcasting_oauth exchange --code "戻ってきたURLまたはcode"
```

保存済みTokenだけを確認したい場合は以下です。

```powershell
python -m scripts.twitcasting_oauth verify
```

保存済みの場合、設定画面にはTokenそのものではなく「TwitCasting Access Token：保存済み」と表示します。変更したい場合だけ「変更する」から新しい値を入力してください。空欄で保存しても既存の保存値は削除されません。削除したい場合は「保存済み情報を削除」を押します。

このアプリはTwitCasting APIv2の以下を使います。

- 公式ドキュメント: `https://apiv2-doc.twitcasting.tv/`
- API Base URL: `https://apiv2.twitcasting.tv`
- 認可URL: `https://apiv2.twitcasting.tv/oauth2/authorize`
- Token URL: `https://apiv2.twitcasting.tv/oauth2/access_token`
- 認証確認: `GET /verify_credentials`
- ユーザー確認: `GET /users/:user_id`
- 現在のライブ確認: `GET /users/:user_id/current_live`

Access Token取得に失敗する場合は、以下を確認してください。

- Redirect URIがTwitCastingのアプリ設定と完全一致している
- `code` が期限切れ、使用済みではない
- `code` ではなくエラーページURLを渡していない
- Client ID / Client Secretが `.env` に正しく保存されている
- `localhost 接続が拒否されました` と表示される場合は `python -m scripts.twitcasting_oauth login` を先に実行している
- `.env` をGitHubにコミットしていない

## TwitCasting配信者の登録方法

配信者追加 / 編集画面でプラットフォームに `TwitCasting` を選び、TwitCasting URLまたはIDを入力してください。通常の `example` 形式に加えて、`c:example` 形式のURLにも対応しています。

例:

```text
https://twitcasting.tv/example
https://twitcasting.tv/c:example
example
c:example
```

配信中の場合はTwitCastingの配信ID、配信者名、タイトル、URL、サムネイルURLを既存の通知ポップアップへ渡します。同じ配信IDでは重複通知しません。

## v0.5のTwitCasting対応

v0.5ではKick / YouTube / TwitCastingを同じ定期チェックの中で扱います。どれか1つのAPIでエラーが出ても、他のプラットフォームのチェックは続けます。

配信者カードには `Kick`、`YouTube`、`TwitCasting` のバッジを表示します。チェック失敗時は `APIキー未設定`、`Token未設定`、`クォータ超過`、`通信エラー`、`ID確認` など短い状態を表示します。

## v0.5.1の安定化

v0.5.1ではKick / YouTube / TwitCastingを混在登録した状態で、登録、編集、チェック、通知、配信なし表示、APIエラー時の継続チェックを再確認しました。

YouTubeとTwitCastingでライブ配信が見つからないだけの場合はエラー扱いにせず、配信者カードには `配信なし` と表示します。どれか1つのプラットフォームでAPIキー未設定、Token未設定、通信エラー、クォータ超過などが起きても、他のプラットフォームのチェックは続きます。

重複通知防止は `state.json` の `last_notified` に `platform:streamer_id` 形式で保存します。Kick、YouTube、TwitCastingで同じID文字列があっても別々に扱われます。

Kickでも壊れたslugやAPIエラー時に `ID確認`、`API未設定`、`認証エラー`、`通信エラー`、`制限中`、`APIエラー` などの短い状態を表示するようにしました。チェック失敗したカードは、古い配信中状態だけで上に残らないようにしています。

## v0.6.0のWindowsインストーラー化

v0.6.0ではInno Setup用の `installer/StreamPopupNotifier.iss` と `build_installer.bat` を追加しました。既存のPyInstaller onedirビルドとZIP配布は残し、インストーラー版とZIP版の両方を選べるようにしています。

インストーラーには `dist/StreamPopupNotifier` のアプリ本体と `assets/default_thumbnail.png`、`assets/notification.wav`、`assets/app_icon.ico` を含めます。個人の `data`、`logs`、APIキー、Tokenは含めません。

インストーラー版の確認チェックリスト:

- インストーラーを起動できる
- インストールできる
- スタートメニューから起動できる
- デスクトップショートカットを選んだ場合だけ作られる
- Kick API接続テストができる
- YouTube API接続テストができる
- TwitCasting API接続テストができる
- 通知テストができる
- 完全終了できる
- アンインストールできる
- アンインストール後に必要ならkeyring情報を手動削除できる
- `logs/app.log` にAPIキーやTokenが出ない

## v0.7.1のポップアップ安定化

v0.7.1では、v0.7.0の見た目を維持したまま、独自ポップアップのマウス操作とフォーカス挙動を安定化しました。

通知テストや短時間の連続通知でポップアップが複数重なりすぎないよう、新しい独自ポップアップを出す前に既存のポップアップを閉じます。また、表示直後だけ前面に出し、その後は `topmost` を解除して他の作業を邪魔しにくくしています。

OS標準通知の表示位置や動作はWindows側の通知設定に従います。v0.7.1で調整しているのは、アプリ独自のcustomtkinter製ポップアップです。

## v0.7.0の見た目強化

v0.7.0では、ピンク、暗め背景、白文字を維持しながら、白い雲、天使の羽、きらめき、やわらかい光を取り入れたゆめふわ系デザインに寄せています。派手さより可読性を優先し、Windowsで自然に読める日本語フォント、揃ったボタン寸法、余白を広めに取った配信者カードへ調整しています。

装飾PNGは `assets/decor/` から読み込みます。透明背景PNGを前提に、空状態画面、About画面、通知ポップアップの角など、読みやすさを邪魔しない場所にだけ控えめに表示します。ファイルがない、または読み込めない場合でもアプリは落ちず、装飾なしで表示します。

`app/ui/theme.py` に色定義をまとめ、将来的に紫＋ピンク系の別バリエーションも試しやすいように候補色を整理しました。v0.7.0ではテーマ切り替え機能までは追加していません。

`assets/app_icon.png` と `assets/app_icon.ico` を追加し、PyInstallerビルド、Inno Setupインストーラー、スタートメニューショートカット、デスクトップショートカット、トレイアイコンに反映します。アイコンが見つからない場合でも、アプリやビルドが落ちないように既存のフォールバックを残しています。

通知ポップアップは余白、角丸、ボタン配置、プラットフォームバッジを調整し、「いますぐ見る」ボタンを目立たせました。配信者カードは配信中のカードだけ軽い縁取りで目立つようにし、Kick / YouTube / TwitCasting のバッジと状態表示を読みやすくしています。

設定画面には「このアプリについて」を追加しました。バージョン、対応プラットフォーム、APIキーやTokenがkeyringへ保存されること、GitHub Releaseで配布していることを確認できます。

## v0.3のYouTube対応

YouTubeProviderはYouTube Data API v3の `search.list` で `type=video`、`eventType=live`、`channelId` を指定してライブ中の動画を探します。ライブ中の動画が見つかった場合は `videos.list` で `snippet` と `liveStreamingDetails` を取得し、既存の通知ポップアップへ配信者名、タイトル、サムネイル、YouTube配信URLを渡します。

重複通知防止はKickと同じ `state.json` の仕組みを使い、`platform + streamer_id` ごとに最後に通知したYouTube動画IDを保存します。

## v0.3.1の仕上げ

v0.3.1では、Kick / YouTube混在時の表示、YouTube登録時の表示名自動取得、通知ポップアップのプラットフォーム表記、ボタン見切れ対策、完全終了時の監視ループ停止を調整しました。

YouTube APIクォータを守るため、「今すぐチェック」は短時間の連打を抑制します。YouTubeのチェック間隔は短くしすぎず、まずは60秒以上で様子を見ることをおすすめします。

ログにはKick Client Secret、Kick Access Token、YouTube APIキー、TwitCasting Access Token、Bearerトークンが出ないようマスク処理を行います。APIキーやトークンはJSONにも保存せず、OSのkeyringへ保存します。

## v0.4のWindows exe化

v0.4では `build_windows.bat` と `build_windows_debug.bat` を追加し、Windows向けonedirビルドを作れるようにしました。

exe版を複数回ダブルクリックしても、二重起動しないようにしています。通知や定期チェックが重複して見える場合は、古いexeプロセスが残っていないかタスクマネージャーで確認してください。

exe版の動作確認チェックリスト:

- exeをダブルクリックで起動できる
- 黒いコンソール画面が出ない
- Kick API接続テストができる
- YouTube API接続テストができる
- TwitCasting API接続テストができる
- Kick配信者を登録できる
- YouTube配信者を登録できる
- TwitCasting配信者を登録できる
- 通知テストができる
- サムネイルと通知音が使える
- 完全終了できる
- タスクマネージャーにプロセスが残らない
- `logs/app.log` にAPIキーやトークンが出ない

## v0.4.1の配布前チェック

v0.4.1では `package_windows.bat` を追加し、`dist/StreamPopupNotifier` を配布用ZIPへまとめられるようにしました。ZIP作成時は開発用の `.venv`、`.build-venv`、`build`、`__pycache__` を含めず、`data` と `logs` は初期状態にします。

配布前チェックリスト:

- `dist/StreamPopupNotifier/StreamPopupNotifier.exe` をダブルクリックで起動できる
- 黒いコンソール画面が出ない
- `data/config.json`、`data/streamers.json`、`data/state.json` が作られる
- `logs/app.log` が作られる
- JSONが壊れていても `.broken` バックアップが作られ、初期値で起動できる
- `assets/default_thumbnail.png` や `assets/notification.wav` がなくても落ちない
- トレイメニューの「完全終了」でプロセスが残らない
- メイン画面右上の「完全終了」でプロセスが残らない
- `logs/app.log` にAPIキー、Client Secret、Access Token、Bearerトークンが出ない
- `release/StreamPopupNotifier_v0.9.0_windows.zip` を展開してexeを起動できる

トラブル時は、まず `logs/app.log` を確認してください。配信チェックや通知、JSON修復、完全終了のログが残ります。

## トレイ常駐

トレイ右クリックメニューから以下を操作できます。

- 開く
- 今すぐチェック
- 通知を一時停止 / 再開
- 設定
- ログを開く
- 完全終了

## 完全終了の方法

トレイ右クリックメニューの「完全終了」を選ぶと、監視ループ、GUI、トレイを停止してプロセスを終了します。通常の×ボタンでは終了しません。

トレイアイコンが見つからない場合は、メイン画面右上の「完全終了」ボタンから終了できます。

## 保存ファイル

- `data/config.json`: チェック間隔、初回起動フラグ、keyring上のキー名
- `data/streamers.json`: 登録した配信者、platform、お気に入り、メモ
- `data/state.json`: 最後に通知した配信ID
- `logs/app.log`: アプリログ
- `assets/default_thumbnail.png`: サムネイルがない時のデフォルト画像
- `assets/notification.wav`: 通知音をONにした時の音声ファイル

APIキー、Client Secret、トークンはJSONやログに出さない設計です。

`data/config.json`、`data/streamers.json`、`data/state.json` が空、壊れている、不正な形式の場合は、アプリが落ちないよう初期値で作り直します。元ファイルを退避できた場合は、同じフォルダに `.broken` 付きのバックアップを残します。

## GitHub保存時の注意

GitHubにはソースコード、README、サンプル設定、素材、ビルド用スクリプトを保存します。APIキー、Client Secret、アクセストークン、YouTube APIキー、TwitCasting Access TokenはOSのkeyringに保存されるため、GitHubへ入れないでください。

以下は個人環境の実行データなので、通常コミットしません。

- `data/config.json`
- `data/streamers.json`
- `data/state.json`
- `data/*.broken`
- `logs/`
- `*.log`
- `dist/`
- `release/`
- `build/`
- `.venv/`
- `.build-venv/`

GitHubには代わりに、秘密情報や登録配信者を含まない `data/config.example.json`、`data/streamers.example.json`、`data/state.example.json` を置いています。

Gitに入るファイルを確認する時は、以下を使います。

```powershell
git status
git diff --stat
git ls-files
```

友人に渡すインストーラーやZIPは、リポジトリに直接コミットするより、GitHub Releaseに `release/StreamPopupNotifier_v0.9.0_setup_windows.exe` と `release/StreamPopupNotifier_v0.9.0_windows.zip` を添付する運用が向いています。

## v0.2の表示と通知

メイン画面の配信者カードには「最終確認 HH:mm」を表示します。チェックに失敗した場合は「最終確認 失敗」と表示し、詳しい内容はログへ出します。画面上部には最後の全体チェック時刻も表示します。

お気に入りをONにした配信者はカードに `★` が表示され、通常の配信者より上に並びます。配信中の配信者はさらに上に表示されます。

設定画面の「通知音を鳴らす」は初期値OFFです。ONにすると、customtkinter製の独自ポップアップを表示した時だけ `assets/notification.wav` を鳴らします。音声ファイルが見つからない、または再生に失敗した場合でもアプリは終了せず、ログに記録します。

「通知テスト」はKick APIへ接続せず、サンプルの配信者名、タイトル、デフォルトサムネイルでOSネイティブ通知と独自ポップアップを表示します。独自ポップアップは設定画面で右下、右上、左下、左上から表示位置を選べます。OSネイティブ通知の位置はWindows側の通知設定に従います。

## v0.2.1の仕上げ

v0.2.1では、見た目と壊れにくさを中心に整えました。カード間隔、ボタン高さ、空状態の案内、黄色アクセントの使い方を調整し、ふんわり可愛い雰囲気を保ちながら読みやすくしています。

`assets/default_thumbnail.png` がない、または読み込めない場合でも、アプリ内で代替サムネイルを生成して表示します。`assets/notification.wav` がない、または再生できない場合でもアプリは終了せず、ログに記録します。

素材を差し替える場合は、同じファイル名で置き換えるのが簡単です。画像はPNG、音声はWAVを推奨します。サイズや形式が合わない場合でも可能な範囲で代替表示しますが、読み込み失敗時はログに記録されます。

## アンインストール方法

Python版、exe版、ZIP版は不要なレジストリ書き込みをしません。完全終了してから、Python版なら `stream_popup_notifier` フォルダ、exe版なら `dist/StreamPopupNotifier` フォルダ、ZIP展開版なら展開した `StreamPopupNotifier` フォルダを削除すればアンインストールできます。

インストーラー版はWindowsの「インストールされているアプリ」またはコントロールパネルからアンインストールできます。アンインストール前にトレイメニューまたはメイン画面右上の「完全終了」でアプリを終了してください。登録配信者や設定を守るため、インストーラー版でもkeyring情報は自動削除しません。アプリが後から作った `data` や `logs` が残る場合があります。完全に消したい場合は、アンインストール後にインストール先フォルダを確認して削除してください。

keyringに保存したKick API情報、YouTube APIキー、TwitCasting Access Tokenも削除したい場合は、OSの資格情報管理ツールから `stream-popup-notifier` の項目を削除してください。

## 注意

まずはテスト用途のv0.9.0アプリとして作っています。API仕様変更に備え、Kick固有処理は `app/platforms/kick.py`、YouTube固有処理は `app/platforms/youtube.py`、TwitCasting固有処理は `app/platforms/twitcasting.py`、ふわっち固有処理は `app/platforms/whowatch.py` に閉じ込めています。
