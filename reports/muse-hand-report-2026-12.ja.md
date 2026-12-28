プログラミングの経験はゼロです。コードは一行も書けません。

それでも、自分のMacをAIに手伝わせるための小さな道具「Muse Hand（ミューズ・ハンド）」を、AIと二人三脚で作り始めました。要件を決める、設計の判断をする、実機でテストする、権限をどこまで与えるか決める——それが私の役目。コードを書くのはAIの役目です。

道具そのものは完成の手前まで来ました。HTTPの応答も、認証も、アプリの起動も動きます。でも最後のところで、macOS 27の権限の仕組みに阻まれました。画面収録と「他のアプリの制御」の許可を、システム設定で確かに与えたはずなのに、プログラム側からは「許可されていない」と返ってくるのです。

この記録は、その開発の全過程を公開するものです。構成も、コードも、失敗も、セキュリティの考え方も、全部出します。行き詰まっている論点がはっきりしているので、詳しい方から実質的な助言をいただけたら、それがいちばんの収穫です。

## はじめに：なぜ作ったか

私は大阪在住の個人で、AIアシスタント「Muse」を日常の作業全般に使っています。調べ物、文章の作成、定型作業の自動化。ただ、Museは原則としてブラウザとAPIの世界でしか動けません。Macのネイティブアプリを開く、画面を見て判断する、ボタンを押す——そういう「手」の部分は、最後は人間がやることになります。

だったら、Mac側に小さな受け口を作ればいい。Mac上で小さなHTTPサーバーを動かし、Museがそこへ頼みごとを送る。サーバーは頼まれた操作だけを実行して、結果を返す。これがMuse Handの発想です。

設計の優先順位は最初に決めました。無料であること、軽くて単純であること、消費するリソースが小さいこと。速度は最後でいい。

そして安全側の線引きも先に決めました。対象は自分のMacだけ。パスワードの入力、支払い、ファイルの削除は、機能として存在させない。止めたくなったら即座に止められる仕組みを、最初から入れる。この線引きは最後まで変えていません。

## Muse Handとは何か

全体像はこうです。

**Muse（AI） → Tailscale（暗号化された私設ネットワーク） → Mac上のHTTPサーバー（server.py） → macOSのAPI（Accessibility / CoreGraphics） → アプリの操作**

Museは別のマシンから、Tailscale経由でMacのサーバーにJSONを送ります。サーバーはトークンで相手を確認し、頼まれた操作を自分のプロセスの中で実行します。画面のPNG、画面要素の一覧（UIツリー）といった結果が、JSONで返ります。

外部のライブラリは使っていません。Pythonの標準ライブラリと、ctypesで直接呼ぶmacOS標準フレームワーク（CoreFoundation、ApplicationServices、CoreGraphics）だけです。

### API一覧

| メソッド | パス | 役割 | トークン |
|---|---|---|---|
| GET | /ping | 生存確認。アプリ名とバージョンだけを返す | 不要 |
| POST | /health | 自己診断。権限の状態（後述）を含む | 必要 |
| POST | /screenshot | 画面をPNGで取得。長辺1,568pxへ縮小し、ピクセル寸法とポイント寸法を併記 | 必要 |
| POST | /get_ui_tree | 最前面アプリのUIツリーをテキストで取得（読み取り専用） | 必要 |
| POST | /click_element | 要素を名前で探してクリック。見つからなければ何も押さない | 必要 |
| POST | /open_app | 許可リスト内のアプリだけを起動 | 必要 |
| POST | /click | 座標指定のクリック | 必要 |
| POST | /type | 文字入力。1回500字まで。長い数字の並びは拒否 | 必要 |
| POST | /key | 名前付きキー（Return、Tab、矢印など）の押下。ESCは送信不可 | 必要 |
| OPTIONS | （全パス） | 204を返す | — |

/healthが返す権限状態が、このプロジェクトの主役になりました。`ax_trusted`（Accessibilityの信頼状態）と`screen_capture`（画面収録の許可状態）を、その場でOSに問い合わせて返すのです。おかげで診断は1回の呼び出しで済む設計になりました——皮肉なことに、その診断機能だけは最後まで完璧に動いています。

## APPの構成

インストール後の姿はこうなっています。

```
~/Applications/
└── MuseHand.app/
    └── Contents/
        ├── Info.plist        （bundle ID: jp.mlucky.musehand）
        └── MacOS/
            └── MuseHand      （shランチャ、全文6行）

$HOME/Library/Application Support/MuseHand/
├── server.py                 （本体、1,134行）
├── token.txt                 （トークン。権限0600）
├── operations.log            （操作ログ）
├── server.out                （ランチャの出力先）
└── STOP                      （このファイルがある間、全アクションを拒否）
```

| コンポーネント | 役割 |
|---|---|
| MuseHand.app | macOSに「アプリ」として認識されるための器。Info.plistにbundle IDと、権限の利用目的文言（NSAccessibilityUsageDescription等）を記載 |
| ランチャ（sh） | アプリの実行ファイル。所定のフォルダへ移動し、システムのpython3でserver.pyを起動する。今回の問題の震源地（後述） |
| server.py | HTTPサーバー本体。全アクションを自プロセス内で実行する |
| token.txt | 初回起動時に暗号論的乱数で生成されるトークン。すべてのリクエストで照合される |
| STOPファイル | 緊急停止スイッチ。存在する間、アクションは423で拒否される。/healthだけは応答し続ける |
| operations.log | すべてのアクションの成否を、Macの中だけに記録する |
| インストールスクリプト | 旧プロセスの停止、ファイルの配置、アプリの起動、起動後のヘルスチェックまでを案内する。トークンは変更しない |
| 停止スクリプト | プロセスを止めるための小さなスクリプト。STOPファイルと三連ESCのスイッチは、これとは独立に働く |

配布はzipパッケージで、アプリ本体、サーバー、インストール用・停止用スクリプト、変更履歴（PATCH-NOTES）を同梱しています。インストールは本人がターミナルでスクリプトを実行する形で、所要は約1分です。

## コード

要点だけを抜粋します。全文（server.py、v1.4.1、1,134行）はこちらに置きました。

[server.py 全文（v1.4.1）](assets-musehand/server_v141.py.txt)

### ランチャ全文

アプリの実行ファイルは、この6行のシェルスクリプトです。

```sh
#!/bin/sh
# Muse Hand launcher: run the helper with the system python3,
# keeping its output in server.out next to the token file.
DIR="$HOME/Library/Application Support/MuseHand"
mkdir -p "$DIR"
exec /usr/bin/python3 "$DIR/server.py" >> "$DIR/server.out" 2>&1
```

最後の行の`exec`が曲者でした。プロセスの実体が、この行でpython3そのものに置き換わります。「アプリとして起動した」という身分は、ここで消える。これが第7章の話です。

### トークンの照合

リクエストのたびにトークンファイルを読み直し、定数時間比較で照合します。ファイルが差し替われば、古いトークンはその場で無効になります。

```python
    @staticmethod
    def _token_ok(supplied) -> bool:
        if not isinstance(supplied, str):
            return False
        try:
            token = (TOKEN_FILE.read_text(encoding="utf-8").strip()
                     if TOKEN_FILE.exists() else "")
        except Exception:
            return False
        return bool(token) and hmac.compare_digest(
            supplied.encode("utf-8"), token.encode("utf-8"))
```

### トークンの生成

初回起動時だけ、権限0600で原子的に作ります。「作ってから権限を締める」のではなく、最初から0600で生やすのがv1.4.1の直しどころでした。

```python
    if not TOKEN_FILE.exists():
        import secrets
        try:
            fd = os.open(TOKEN_FILE,
                         os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(secrets.token_urlsafe(32))
```

### バインドアドレスの決定

待ち受けアドレスは、環境変数`MUSE_HAND_BIND`が最優先。次に`ifconfig`の出力から100.64.0.0/10（Tailscaleのアドレス帯）を探します。見つからなければ0.0.0.0にフォールバックしますが、その場合は操作ログと起動メッセージの両方に警告を出します。127.0.0.1を既定にしないのは、接続してくるのが別のTailscaleデバイスだからです。

### リクエストの入口：サイズ上限、認証、/health、直列化

```python
        if length > MAX_REQUEST_BODY:
            log("request",
                f"oversize body rejected ({length} bytes)", False)
            return self._send(413, {"ok": False,
                                    "error": "request body too large"})
```

```python
        if not self._token_ok(req.get("token")):
            log("auth", self.path, False)
            return self._send(403, {"ok": False, "error": "bad token"})

        action = self.path.strip("/")
        if action == "health":
            return self._send(200, {
                "ok": True, "app": "muse-hand", "version": VERSION,
                "ax_trusted": ax_trusted(),
                "screen_capture": screen_capture_ok(),
                "stopped": STOP_FILE.exists(),
            })

        if STOP_FILE.exists():
            log("blocked-stop", self.path, False)
            return self._send(423, {"ok": False,
                                    "error": "STOP switch is on"})

        _ACTION_LOCK.acquire()
```

リクエストボディは64KB（65,536バイト）まで。それを超えたら本体を読む前に413で断ります。認証を通り、緊急停止が掛かっていないことを確かめてから、グローバルなロックを取ってアクションを直列に実行します。同時に二つの操作が割り込んで、画面の状態が食い違うことを防ぐためです。

### 権限状態の自己診断

```python
def ax_trusted() -> bool:
    if not _FW_OK:
        return False
    try:
        return bool(AS.AXIsProcessTrusted())
    except Exception:
        return False


def screen_capture_ok() -> bool:
    if not _FW_OK:
        return False
    try:
        return bool(CG.CGPreflightScreenCaptureAccess())
    except Exception:
        return False
```

OSへの問い合わせそのものです。ここがfalseを返し続けた、というのが今回の症状でした。

### スクリーンショットの縮小

撮った画像は、そのままでは大きすぎます。PNGのヘッダから実寸を読み、長辺が1,568pxを超えていたら`sips`で縮小します。あわせて画面のポイント寸法も返し、画像座標からクリック座標へ換算できるようにしています。

```python
        width, height = _png_dimensions(out)
        if (width is not None and height is not None
                and max(width, height) > SCREENSHOT_MAX_EDGE):
            resized = run(["sips", "-Z", str(SCREENSHOT_MAX_EDGE),
                           str(out)], timeout=30)
            if resized.returncode != 0:
                return False, (resized.stderr.strip()
                               or "screenshot resize failed")
            width, height = _png_dimensions(out)
```

一時ファイルは固定名ではなく都度ユニークに作り、撮影前に消し、終わったら必ず消します。失敗した撮影が、前回の画像を「新しいもの」として返す事故を防ぐためです。

### インストールスクリプト全文（install_v141.sh）

Macの上で本人が実行する導入スクリプトです。旧プロセスの停止、server.pyの配置、アプリの設置と起動、起動後のヘルスチェックまでを1本で案内します。トークンは変更しません。なお冒頭のコメントには「アプリプロセスの中で処理する」というv1.4時点の設計意図が書かれていますが、実体はランチャの`exec`のままだった——この落差が第7章の問題につながります。

```bash
#!/bin/bash
# Muse Hand v1.4.1.1 upgrade - run ON the Mac, by the user (~1 minute).
# What changes vs v1.3: clicks, typing and UI reading now happen
# inside the app process itself (no osascript middleman), so the
# Accessibility permission granted to "Muse Hand" covers the
# process that actually does the work. The token is NOT changed.
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/Library/Application Support/MuseHand"
mkdir -p "$DEST" "$HOME/Applications"

echo "1/4 Stopping the old helper..."
pkill -f "MuseHand/server.py" 2>/dev/null || true
sleep 1

echo "2/4 Installing the new server code (token kept as is)..."
cp "$SRC/server.py" "$DEST/server.py"
rm -f "$DEST/STOP"

echo "3/4 Installing MuseHand.app into ~/Applications..."
rm -rf "$HOME/Applications/MuseHand.app"
cp -R "$SRC/MuseHand.app" "$HOME/Applications/MuseHand.app"
chmod +x "$HOME/Applications/MuseHand.app/Contents/MacOS/MuseHand"
# This is our own build: clear the download quarantine and ad-hoc sign
# it, so macOS gives it a stable identity for the permission lists.
xattr -dr com.apple.quarantine "$HOME/Applications/MuseHand.app" 2>/dev/null || true
codesign --force --deep --sign - "$HOME/Applications/MuseHand.app" 2>/dev/null || true

echo "4/4 Launching Muse Hand as an app..."
open "$HOME/Applications/MuseHand.app"
sleep 2
echo "Health check (ax_trusted / screen_capture show the permissions):"
TSIP=$(ifconfig 2>/dev/null | awk '/inet 100\./{print $2; exit}'); curl -s -X POST http://${TSIP:-127.0.0.1}:8765/health -H 'Content-Type: application/json' \
  -d "{\"token\": \"$(cat "$DEST/token.txt")\"}" || true
echo
echo "Next (user, one time only):"
echo "- If a system dialog asked about controlling the computer, allow it."
echo "- System Settings > Privacy & Security > Accessibility:"
echo "  turn ON \"Muse Hand\"."
echo "- System Settings > Privacy & Security > Screen Recording:"
echo "  turn ON \"Muse Hand\" as well."
echo "- No Mac restart is needed. If a switch was flipped after the"
echo "  health check above, Muse can simply re-check from its side."
echo "- Kill switches are unchanged: touch \"$DEST/STOP\","
echo "  or press ESC three times in a row (once Accessibility is on)."
```

### 停止スクリプト全文（stop.sh）

ヘルパーのプロセスを止めるための小さなスクリプトです。STOPファイルと三連ESCのスイッチは、これとは独立に働きます。

```bash
#!/bin/bash
# Stop the Muse Hand helper process. (The STOP-file switch and the
# triple-ESC switch keep working independently of this script.)
pkill -f "MuseHand/server.py" 2>/dev/null && echo "Muse Hand stopped." \
  || echo "Muse Hand was not running."
```

## 開発の経緯

| 日付 | 版 | 出来事 |
|---|---|---|
| 2026年12月23日 | v1 | 本体を作成。トークン認証、STOPファイルによる緊急停止、操作ログ、開けるアプリの許可リスト（8つ）、長い数字列の入力拒否を最初から実装 |
| 同日 | v1.1 | UIツリーの読み取り（get_ui_tree）と、名前で要素をクリックする機能（click_element）を追加 |
| 同日 | v1.2 | 三連ESCの緊急停止を追加。ESCを0.8秒以内の間隔で3回続けて押すとSTOPファイルが作られる。長押しの自動リピートは1回と数える |
| 12月23日 夜 | v1.2 実機 | 初インストール。health、open_app（Calculator、TextEdit）、screenshotが動作。ただしscreenshotは画面収録をターミナル側に許可して通したもので、文字入力はosascript経由だったため拒否された。macOS 27でアクセシビリティ設定画面の仕様が変わっていることにも、この夜に直面した |
| 12月23日 深夜 | v1.3 | .app化（bundle ID: jp.mlucky.musehand）。エラーが「MuseHandには補助アクセスは許可されません（-25211）」とアプリ名を名指しするようになり、身分は認識された。ところが実際の動作を担うosascriptが名指しで拒否され続け、設定のアクセシビリティ一覧にMuse Handは最後まで現れなかった |
| 12月24日 未明 | v1.4 | 教訓を受け、全アクションをプロセス内実装に書き換え。UIツリーと名前クリックはAXUIElement、クリックとキー入力はCGEventを、ctypesで直接呼ぶ形にした。実測ではhealthがfalseのまま、許可ダイアログも出なかった。署名（codesign）は正常だった。同日、検証コストの問題から、私がプロジェクトの一時停止を決めた |
| 12月27日 | v1.4.1 | 別のAI（Claude）のレビューを起点にしたパッチ。スクリーンショット縮小と座標換算、一時ファイルの一意化、Tailscale優先バインド、定数時間のトークン照合、ボディ上限64KB、アクションの直列化、トークンファイルの原子的生成、トークン不要の/pingとOPTIONS 204——の8項目。アプリ本体とスクリプト類はv1.4のものをそのまま使い、インストール時のヘルスチェック先だけをTailscaleアドレスに直した |
| 12月27日 | v1.4.1 実機 | 本人がインストール。Tailscaleアドレス上でhealthが応答し、バージョン1.4.1を確認。画面収録はMuseHandにON。制御の許可は、新方式の画面でGoogle Chromeだけに限定した。再起動と手動での再起動のあと、/pingの応答も確認 |
| 12月27日 夜 | v1.4.1 実戦 | /health、トークン認証、open_appは動作。しかしscreenshotとget_ui_treeは失敗し、/healthはax_trusted:false、screen_capture:falseを返した。この夜、私はv1.5（後述）を作らず、一時停止を再確認した |
| 12月28日 | — | Claudeによる外部分析を受け取る。本記録を公開。プロジェクトは一時停止中 |

## macOS 27.3.1で起きたこと

### 症状

実機はmacOS 27.3.1です。与えた許可は二つあります。

- 画面収録：設定の一覧でMuseHandをONにした。
- 他のアプリの制御：macOS 27の新しい方式「システムとアプリの保護の上書き」で、対象をGoogle Chromeだけに限定して許可した。全面的な上書きも提示されましたが、最小限に絞る判断で断りました。

それでも/healthは`ax_trusted: false`、`screen_capture: false`を返し、screenshotとget_ui_treeは動きませんでした。一方で、権限の要らない/health自体、トークン認証、open_appの許可リスト判定は正常に動いています。サーバーが壊れているのではなく、許可が「届いていない」のです。

### 原因の分析

ランチャはシェルスクリプトで、最後に`exec /usr/bin/python3`を実行します。execの時点でプロセスの実体はpython3に置き換わり、MuseHand.appとしてのコード署名の身分はプロセスに残りません。

macOSのTCC（Transparency, Consent, and Control）は、許可をプロセスの署名身分に紐づけて管理します。設定で許可を与えた相手はMuseHand.appでも、実際に画面収録やAccessibilityを要求しているプロセスは素のpython3です。許可が実行プロセスに届かない、というのが現在の分析です。

12月に一部の機能が動いた時期があるのは、ターミナル経由など、別の帰属経路で許可が効いていたためだった可能性が高いと考えています。

### 外部レビューで分かったこと

2026年12月28日、別のAI（Claude）にこの問題を分析してもらいました。得られた知見は次の通りです。

1. macOS 27.3は「他のアプリの制御」を、従来のアクセシビリティの枠から新しい設定ページへ分離した。
2. 対象を絞った授与（Choose Apps）でも、通常はAXIsProcessTrusted()はtrueを返すはずだ。私たちのfalseは、範囲の問題ではなく、帰属そのものが失敗している裏づけになる。
3. 現在の署名はad-hoc署名で、その指定要求はcdhashである。再ビルドのたびにハッシュが変わるため、許可はその都度失効する。安定した署名の身分（Apple Development証明書など）が要る。
4. 仮に帰属が直っても、上書きの対象に選んだアプリ以外はkAXErrorAPIDisabled（-25211）で拒否される。Chromeだけに絞った現状では、許可リストの他のアプリ（Finder、TextEditなど）は対象に入っていない。
5. 安価な中間策がある。Swift製のランチャがexecせず、Processでpythonを子プロセスとして起動し続ける方式なら、子プロセスの「責任プロセス」がランチャになり、帰属を救える可能性がある。
6. 長期的には、小さなコンパイル済みヘルパーとIPC（権限0600のUnixソケット）で分けるか、インタプリタを同梱してプロセス内に取り込むか、の二つが候補になる。
7. 切り分けの検証手順——実働プロセスのcodesign確認、TCCログの読み取り、ターミナルから同じコードを動かす対照実験——は、まだ実施していない。

正直に書くと、5の方式には不安もあります。v1.3のとき、間に立ったosascriptへの帰属は認められませんでした。「子プロセスにすれば継承される」と「間に入った者は認められない」の、どちらが今回のケースに当てはまるのか。ここが最大の論点です。

## セキュリティ設計

「AIに自分のMacの操作を頼む」道具なので、守りは最初から仕様に入れました。

- **トークン認証**：初回起動時に暗号論的乱数で生成。全リクエストで照合し、比較は定数時間（hmac.compare_digest）。トークンファイルは権限0600で原子的に作られ、読み取りは持ち主のアカウントだけ。照合のたびにファイルを読み直すので、差し替えれば旧トークンは即座に失効する。
- **待ち受けの限定**：Tailscaleのアドレスを優先して待ち受ける。0.0.0.0へのフォールバックは、警告をログと画面に出すときだけ。
- **リクエストボディ上限**：64KBを超えるリクエストは、本体を読む前に413で拒否する。
- **アクションの直列化**：グローバルなロックで、操作は一度に一つだけ。
- **緊急停止は三重**：STOPファイルを置く（全アクションが423で拒否、/healthのみ応答）、ESC三連打（物理キーだけのスイッチ。APIからはESCを送れない設計にしてある）、プロセス自体の停止。
- **開けるアプリの許可リスト**：Finder、TextEdit、Calculator、Notes、Calendar、Music、Preview、System Settingsの8つだけ。
- **入力の制限**：文字入力は1回500字まで。空白とハイフンを除いて12桁以上の数字の並びは、カード番号や口座番号に見えるため入力を拒否する。
- **存在しない機能**：パスワードの入力、支払い、ファイルの削除を行うコードは、そもそも書いていない。
- **読み取りの上限**：UIツリーは読み取り専用で、深さ6、要素数500まで。
- **操作ログ**：すべてのアクションの成否を、Mac内のファイルにだけ記録する。
- **/pingの最小性**：トークンなしで答えるのは生存確認だけで、返すのはアプリ名とバージョンのみ。
- **権限の最小化**：制御の許可はChromeだけに限定し、全面的な上書きは断った（本人の判断）。
- **秘密の扱い**：トークンの実値は、本レポートを含む公開文書、コード、ログのいずれにも書かない。

## コンプライアンスへの配慮

- 操作の対象は、本人の機器だけです。他人のコンピュータを操作する用途は想定していません。
- 権限はすべて、本人がシステム設定の画面で明示的に与えたものだけを使います。
- TCCの回避、偽装、すり抜けはしません。許可が届かないなら届かないとして記録し、仕組みの側を直すのが筋だと考えています。プラットフォームから警告を受けた方式を、形を変えて続けるようなこともしない方針です。
- 認証情報そのものを扱う機能（パスワード入力など）は作っていません。トークンはMac内のファイルにのみ置き、公開物には実値を残しません。
- ログはMacの外に出しません。

## 現在の状態と未解決の課題

プロジェクトは、2026年12月27日の本人の判断で一時停止しています。再開の条件は決めていません。

残っている問いは、はっきりしています。

- execをやめ、ランチャが子プロセスとしてpythonを起動し続ける方式で、TCCの帰属は本当に救えるのか。v1.3のosascriptの経験は、悲観材料として残っています。
- ad-hoc署名から安定した署名へ移す実務の手順と、既に与えた許可の記録への影響はどうなるのか。
- 「対象を絞った授与でもAXIsProcessTrusted()はtrueを返すはず」という外部分析を、実機でどう裏づければいいか。
- /healthにプロセスID、sys.executable、CGPreflightPostEventAccessの結果を足すと、切り分けはどこまで進むか。
- 長期的に、コンパイル済みヘルパー＋IPCと、インタプリタ同梱のプロセス内蔵では、個人プロジェクトの保守にはどちらが向くか。
- macOS 27.3のTCCログで、許可の帰属先を読み取る具体的な方法。

詳しい方へ、お願いです。上記のどれか一つでも、実務の知見をお持ちでしたら教えていただけると助かります。特に最初の問い——責任プロセスの継承がこのケースで効くのかどうか——は、再開するかどうかを決める分岐点になっています。

## 附记：对标产品 Skydive——硅谷101 访谈要点

本项目开发时，心里一直有一个参照物。2026年12月14日，OpenAI 发布了桌面操控产品 Skydive：它看着你的屏幕，听你说话，直接替你操作 Mac。Muse Hand 想做的事与它属于同一类——给 AI 一双能看屏幕、能动手的手。因此把播客《硅谷101》E265 的访谈要点附记于此，作为对标记录。该期节目于2026年12月21日发布（录制于12月17日），主播泓君，嘉宾为黄东旭（Llama Ventures 合伙人、PingCAP 联合创始人兼 CTO）与 Henry Yin（MoE Capital 创始合伙人）。

Skydive 最引人注目的是速度：相比旧版 Computer Use 方案，操作响应提升了17到26倍，而底层运行的只是中档模型 GPT-6.1 Terra。嘉宾黄东旭给出的拆解是「大小脑」架构：前端的小脑是一个专门调校的决策分类器，不再逐字生成文本，而是直接输出屏幕坐标、点击和移动轨迹；遇到复杂推理，才异步交给后台的大模型思考，再把结论回插给前端执行。再加上全双工流式推理——边听指令、边看画面、边执行、随时可以打断——才有了「话还没说完，操作已经完成」的体感。访谈中提到的用法也已经超出办公自动化：躺着用语音翻论文、划重点存笔记，看外文漫画时让它把中文译文实时排在原文旁边。黄东旭本人正在用千问等开源模型亲手复刻这套系统，把输出端换成直接吐出鼠标轨迹与动作事件的控制器，并指出复刻门槛最高的一环是底层推理引擎。

与本项目的经历正好对照的是权限问题。Skydive 同样是彻底的本地产品，需要用户交出 macOS 辅助功能（Accessibility）级别的控制权。但它是一款正规签名的原生应用，权限归属天然成立；而 Muse Hand 的启动器是脚本、干活的是系统 Python，授权落不到实际进程上——这正是本报告前面记录的那道墙。差别不在功能清单，而在应用的身份与打包形态。

访谈还谈到代价：这类全权接管式 Agent 的前提是让渡隐私，常驻登录的邮箱、聊天软件都在它的视野之内；微信桌面端一旦被这类工具操作，甚至会自动触发风控、退出登录。对本项目而言，这篇访谈的意义在于确认方向本身没有错：桌面操控正在成为大厂正面投入的产品形态。若 Muse Hand 将来重启，第一步要解决的也不是多加功能，而是先把应用的身份与形态做对——这正是 Skydive 已经成立、而本项目倒下的地方。

来源：

- 节目页（声湃）：[https://wav.pub/e/WPTK_QSqJtqxrkJ5Y6vbc](https://wav.pub/e/WPTK_QSqJtqxrkJ5Y6vbc)
- 全文文字稿（读简）：[https://www.dujian.net/content/8a35c401d?column=ai-featured-weekly&issue=2026-W52&entry=8a35c401d](https://www.dujian.net/content/8a35c401d?column=ai-featured-weekly&issue=2026-W52&entry=8a35c401d)

## 免責事項

- 本レポートは個人プロジェクトの開発記録であり、内容の正確性や、紹介したコードの動作を保証するものではありません。
- 挙動はmacOSのバージョンに強く依存します。ここに書かれた結果はmacOS 27.3.1の個人環境での実験結果であり、他の環境に一般化はできません。
- 本プロジェクトは個人の取り組みであり、Apple、Meta、その他のいかなる組織とも関係がありません。文中の製品名・サービス名は各権利者の商標です。
- コードの全文を公開していますが、利用は自己責任でお願いします。特に、認証や権限に関わる部分は、ご自身の環境と責任で評価してください。
- 本レポートに、トークンなどの認証情報の実値は含まれていません。
