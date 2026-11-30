[English](../qa-computer.md) | [Korean](../ko/qa-computer.md) | [Japanese](../ja/qa-computer.md)

# 別のコンピューターでの QA

テストビームでは DAQ コンピューターが raw ファイルを書き、別の QA コンピューターが rsync でコピーしたファイルを解析します。DAQ コンピューターからは読み取るだけです。サンドボックスも同じように分けられます。セッションは一台のコンピューターで動かし、アライメントと QA は別のコンピューターでセッションディレクトリのコピーに対して行います。どちらのコンピューターにも Docker が必要で、QA コンピューターにはフルイメージ（`--acquisition-only` ではない `scripts/build_session.sh`）が必要です。

## セッションディレクトリの書き出し

`--export` がなければ、セッションディレクトリ `/tmp/session-run` はセッションコンテナーの中にしかありません。`--export` を付けると Docker ボリュームまたはホストのディレクトリに置きます。

```bash
# 名前付きボリューム（macOS で推奨）。
scripts/start_session.sh --setup configs/setups/default.ini --name public-session --export public-session-data
# ホストのディレクトリ: スラッシュを含む値。
scripts/start_session.sh --setup configs/setups/default.ini --name public-session --export ./session-data
```

ボリュームまたはディレクトリは新しいか空でなければならず、新しいセッションには新しいものが必要です。セッションコンテナーは引き続きネットワークなしで動き、セッションは `--export` なしのときと同じように動作します。Linux ではホストのディレクトリのファイルの所有者はコンテナーのユーザーである root です。コンテナーを削除してもボリュームは残るので、`docker volume rm public-session-data` で削除します。

ディレクトリにはほかのファイルとともに `run<N>.raw`、`run<N>.conf`、`a.conf`、`status.json`、`setup.json`、`session.json`、`analysis-geometry.conf` とオフのタイルの mask ファイル（`<NAME>-tiles-off.txt`）、`beam-runs.jsonl`、`session-mode`、`command-history.jsonl`、`alignment/`、`qa/` があります。ソケット（`control.sock`、`source.sock`、nestDAQ モードの `nestdaq/*.ctl`）はコンテナーの中でだけ使うので、コピーからは外します（下の `--exclude '*.sock' --exclude '*.ctl'`）。

DAQ コンピューターの別のコンテナーはこのディレクトリを読み取り専用でマウントできます。ボリュームやディレクトリを指定して（`-v public-session-data:/session:ro`）、またはセッションコンテナーを通して（`--volumes-from public-session:ro`、マウント先は `/tmp/session-run`）マウントします。

## 読み取り専用の rsync エンドポイント

エンドポイントは sshd が動く別のコンテナーです。セッションディレクトリを読み取り専用でマウントし、アカウントは `session` 一つで、登録された鍵では `rrsync -ro` しか実行できません。セッションディレクトリからのコピーはできますが、その外のパス、書き込み、シェル、フォワーディングは拒否されます。そのために rsync 3.1.3 の `rrsync` を変更しています。macOS の rsync クライアントの `--dirs` を受け付け、`--files-from` を拒否し、ワイルドカードを展開した後のすべてのパスを検査します（`docker/rsync/patch-rrsync.sh`）。イメージを一度ビルドし、`--export` で開始したセッションに対してエンドポイントを開始します。

```bash
scripts/build_session.sh --rsync
scripts/serve_session.sh public-session --key ~/.ssh/qa_computer.pub [--port 2222] [--address 0.0.0.0]
```

`--key` は QA コンピューターの公開鍵を一つ以上含むファイルで、一行にオプションなしの鍵を一つずつ書きます。コマンドは最初の接続で照合するホスト鍵のフィンガープリントを表示します。ホスト鍵はボリューム `session-rsync-host-keys` に残り、後のセッションでも同じです。QA コンピューターでは次のようにします。

```bash
rsync -a --delete --exclude '*.sock' --exclude '*.ctl' -e 'ssh -p 2222' session@DAQ_HOST: ./session-copy/
```

同じコマンドをもう一度実行するとコピーが最新になります。書き込み中の raw ファイルは書かれたところまでコピーされ、QA とアライメントはそのうち完全なイベントだけを使います。エンドポイントは `scripts/serve_session.sh public-session --stop` で止めます。ポートを公開するのはエンドポイントのコンテナーで、セッションコンテナーはネットワークなしのままです。

## コピーでのアライメントと QA

```bash
scripts/align_session.sh --session-dir ./session-copy [--out ./session-copy-qa] [--run NUMBER] [--save alignment.json]
scripts/analyze_session.sh --session-dir ./session-copy [--out ./session-copy-qa] [--run NUMBER | --list] [--alignment alignment.json]
```

各コマンドはフルイメージでネットワークなしのコンテナーを起動し、コピーを読み取り専用でマウントして、`alignment/` と `qa/` を出力ディレクトリに書きます。出力ディレクトリの既定はコピーのパスに `-qa` を付けたもの（ボリュームなら `./NAME-qa`）で、結果ファイルの所有者はコマンドを実行したユーザーになります。コピー自体は変わらないので、`rsync --delete` が結果を消すことはありません。`--session-dir` にはボリューム名も指定できます。QA は出力ディレクトリのアライメントを先に使い、なければセッションディレクトリのものを使います。デバイスに合わないアライメントはメッセージを出してスキップします。コピーに対するアライメントはイベントが増えるのを待たず、コピーされたままの run を使います。結果ページ（`--page`）にはセッションコンテナーが必要です。コンテナーの中ではモジュールも同じオプションを受け付けます: `python -m session_setup.analyze --session-dir DIR --out DIR`、`python -m session_setup.align --session-dir DIR --out DIR`。

QA は `analysis-geometry.conf` とその mask ファイル、`setup.json`、raw ファイルとその `run<N>.conf`、`beam-runs.jsonl`（変更された設定を示すための run ごとのビーム rate）、`session-mode`、`session.json`、あれば `alignment/alignment.json` を読みます。アライメントは同じファイルと `status.json` を読みます。`a.conf` は次の run の設定なので読みません。

## アライメントの再利用

アライメントには 1 イベントあたり約 10 ms かかります。同じセットアップの後のセッションはアライメントを再利用できます。隠れた位置のずれは `offset_draw` と各デバイスの取り付け状態で決まるので、そのセットアップのどのセッションでも同じです。`--save FILE` でアライメントを保存し、`scripts/start_session.sh --alignment FILE` または `scripts/analyze_session.sh --session-dir DIR --alignment FILE` に渡します。デバイスが同じときだけ使われます（[アライメント](alignment.md)）。`offset_draw` も変えないでください。変えるとデバイスの一覧はそのままでデバイスが動きます。

## セッション id とオフのタイル

`session.json` にはセッション id があり、QA の結果とアライメントはこの値を `session_id` として書きます（[自動実行](automation.md)）。QA の結果はオフのタイルを `tiles_off` と `tiles_off_ids` に書きます（[操作画面ガイド](operator-screen.md)）。
