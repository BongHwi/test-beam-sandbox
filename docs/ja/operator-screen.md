[English](../operator-screen.md) | [Korean](../ko/operator-screen.md) | [Japanese](operator-screen.md)

# オペレーター画面

セッションはビームがオフの状態で始まります。`scripts/start_session.sh`で起動するか、`--no-attach`で起動してから`scripts/attach_session.sh`で引き継ぎます。画面から離れてもセッションは続きます。

![run 中の操作画面の RunControl ウィンドウです。](../images/runcontrol-screen.png)

## ウィンドウと操作

公開 launcher は `rc`（RunControl）、`rp`（基準面 producer）、`dp`（DUT producer）、`sp`（補助プロセス）、`dc`（collector）、`log`（ログ出力）、`perf`（性能出力）のウィンドウを作成します。`log` ウィンドウでは公開 EUDAQ の log collector が動き、RunControl、producer、collector のログ行が表示されます。run の開始ごとに `RUN #NUMBER is started` の行が表示され、同じ内容は `EUDAQLog*.log` ファイルに保存され、このファイルは `/tmp/session-run` にあります。`perf` ウィンドウでは `htop` が動きます。`Ctrl-b n`と`Ctrl-b p`で移動し、`Ctrl-b 0`で RunControl に戻り、`Ctrl-b d`で画面から離れます。RunControl 画面には各プロセスの接続と状態、現在の設定、イベントの進行状況が表示されます。producer や collector の行のイベント数は、状態応答ごとに約 1 秒に 1 回変わります。公開 EUDAQ は状態要求に次の要求が来るまで応答しないことがあり、イベント数が数秒間変わらずにその後まとめて増えていました。`docker/base/eudaq-command-wakeup.patch` がこれを修正します（[公開スタック](public-stack.md)）。データが届いているかを確かめるには、下の解析を再度実行して完全なイベント数を比べます。

`S` はこの run だけを停止して次の run をすぐに開始し、終了するには `T` の後に `Q` を送ります。

RunControl では `S` で現在の run を停止して次の設定に進み、`R` で現在の設定を繰り返し、`T` で一連の処理を終了し、終了後に `Q` で画面を閉じます。公開 RunControl のキーをそのまま使います。

画面が状態の行を描き直す瞬間にキーを押すと、公開 RunControl が完全に止まることがあります。画面が変わらなくなり、状態ファイルと raw ファイルも書かれなくなり、状態ファイルの `updated_monotonic_ns` が増えず、制御 socket への要求に応答がなくなります。その場合は `docker rm -f public-session` でセッションを削除し、起動し直します。`scripts/session_control.sh public-session stop`、`repeat`、`terminate` のコマンドは画面を経由しないため、この影響を受けません。練習用には、`rc-freeze` で RunControl が応答しない状態を必要なときに作れます。[応答しなくなった RunControl](#応答しなくなった-runcontrol) を参照してください。


nestDAQ セッションでは `NESTDAQ:runners` に接続します。七つのウィンドウは `redis`、`webctl`、`slowdash`、`runners`、`sources`、`sink`、`dqm` です。[nestDAQ モード](nestdaq.md)を参照してください。

## ビームと解析

別のターミナルで `scripts/session_control.sh public-session on`、`off`、`beam-status`を使います。各コマンドは直近の変更五件を UTC の時刻とともに表示し、コンテナー内の全履歴のパスを示します。`on` または `off` が受け付けられてビームの状態が変わった場合、一覧の最後の行がその変更です。プログラム用の応答には `--json` を付けます。ビームは run の切り替えに関係なく維持されます。

`scripts/session_control.sh public-session stop`、`repeat`、`terminate` は RunControl の要求 `stop_next`、`repeat`、`terminate` を送ります。画面で `S`、`R`、`T` を押すのと同じです。各コマンドは RunControl の JSON 応答を表示し、要求が受け付けられると終了コード 0、そうでなければ 1 で終わります。RunControl が 5 秒以内に応答しないときも 1 です。`--id ID` は要求の id を決め、応答と `/tmp/session-run/status.json` の `last_intent` にその id がそのまま現れます。指定しない場合の id は `operator-stop`、`operator-repeat`、`operator-terminate` です。id は英字、数字、`.`、`-`、`_` からなる 1–64 文字です。それ以外の id は送らず、終了コード 2 で終わります。同じ `--id ID` を `on` と `off` にも使えます。

`scripts/analyze_session.sh public-session`で現在の run のその時点までを解析します。繰り返すと後のデータを解析でき、`--run NUMBER`を付けると終了した run を選べます。結果はコンテナー内の別々のディレクトリに保存されます。コマンド出力の最後に、公開解析がログに書いた値をそのまま表示します。スナップショットの完全なイベント数、最後のイベント進行行、トラックの行、DUT ごとの `Total efficiency of detector ...` の行です。解析後に一時的な raw のコピーは削除し、`snapshot.json` と結果は残します。`scripts/analyze_session.sh public-session --list` は raw ファイルの run 番号を古い順に表示します。run の開始時には `log` ウィンドウにも run 番号が表示されます。解析中も収集は続きます。制限と復旧方法は[セッションソースとデバイス喪失](session-core.md)を参照してください。

QA とアライメントは、それぞれ `Corryvreckan configuration: PATH (in the container)` という行を一行表示します。QA の最初の行はコンテナー内の結果ディレクトリを示し、そこの `analysis/output/histograms.root` にヒストグラムがあります。`docker cp` でコピーして ROOT で開きます。実際のテストビームで解析した後と同じです。アライメントの設定ファイルは `/tmp/session-run/alignment/corryvreckan/` に残り、アライメントが実行した段階を示します。それらが読むスナップショットはアライメントが終わると削除されます。[公式 Corryvreckan リポジトリ](https://gitlab.cern.ch/corryvreckan/corryvreckan)の master commit `22fca3e43ceec7ba6263a5cf179cd57d5fff42fe` からビルドします。

## 次の run の設定

公開 RunControl は run の前に毎回設定ファイルを読み直します。`--setup` で開始したセッションでは、`scripts/session_control.sh public-session set` が次の run の設定を一つ変更し、現在の run は従来の設定を使います。変更できるのは `events`（`[run]`）、ALPIDE plane の `ithr` と `strobe_length`、msensor の `threshold_dac`、`readout`、`window_length_ns`、`strobe_delay_ns`、`strobe_length_ns` です。名前と値はセットアップファイルと同じで同じ規則で検査し、他の項目はセッション開始時のままです。

```sh
# 次の run の三番目の基準面の threshold を設定します。
scripts/session_control.sh public-session set alpide 2 ithr 60

# 現在の run と次の run の設定を表示します。
scripts/session_control.sh public-session settings
```

変更は現在の run が設定されたイベント数に達したときか、`stop` (`S`) または `repeat` (`R`) の後に RunControl が次の run を設定するときに適用されます。各 run は読み込んだ設定を raw ファイルの隣の `run<number>.conf` に残し、QA はセットアップファイルと異なる設定を示し、各変更はセッションディレクトリの `command-history.jsonl` に一行で記録されます。テストビームでも担当者は run の間に同じように設定ファイルを編集します。

`[trigger]` の `trg`、`veto`、`count` も次の run から変更できます:

```sh
scripts/session_control.sh public-session set trigger count "1xx1 xxx1"
```

公称ビーム rate `[beam] rate_hz` も、セットアップファイルと同じ範囲（`1`–`1000`、rate スパイクがあるときは `rate_hz` と `spike_factor` の積が `1000` 以下）で次の run から変更できます:

```sh
scripts/session_control.sh public-session set beam rate_hz 300
```

ビーム rate は RunControl の設定ではありません。セッションソースが次の run を始めるときに読み込み、セットアップの rate に加える非公開の部分（最大 20 Hz）はそのまま保ちます。`run<number>.conf` には含まれず、`settings` には `beam rate_hz` として表示されます。run が始まるとセッションソースが公称 rate とソースの run 番号を含む種類 `beam_rate` の行を `source.sock.session.log` に書き込みます。この行はセットアップと異なる rate で run が始まるときに書き込まれます。最初に変更した後は各 run の公称 rate をセッションディレクトリの `beam-runs.jsonl` にも記録するため、`settings` は現在の run と次の run の rate を比べ、QA は変更された rate を `settings_changed` に含めます。他の `[beam]` の項目はセッション開始時のままです。このコマンドは EUDAQ モード用です。

## 開始に失敗する run

RunControl は各 run の開始前にすべての producer を設定するため、configure で失敗するデバイスは、前の run が正常でも次の run の開始を妨げます。configure 中に読み出しリンクが切れた場合と同じです。練習用に、`fault` は msensor 1 台の次の configure にこの失敗を仕掛けます。現在の run は変わりません:

```sh
# MSENSOR_0 の次の configure がメッセージとともに失敗します。
scripts/session_control.sh public-session fault MSENSOR_0 error --message "USB transfer error" --id practice-fault

# MSENSOR_0 の次の configure が応答しません。
scripts/session_control.sh public-session fault MSENSOR_0 hang

# 次の configure の前に解除するか、仕掛けたものと使われたものを表示します。
scripts/session_control.sh public-session fault MSENSOR_0 cancel
scripts/session_control.sh public-session fault list
```

fault は、現在の run が設定されたイベント数に達したときか、`stop` (`S`) または `repeat` (`R`) の後に RunControl が次の run を設定するときに適用されます。`--message` がなければメッセージは `USB transfer error during configure` です。producer ごとに fault は一つだけで、もう一度仕掛けると置き換わり、次の configure で使われます。ALPIDE 平面と trigger ボードには対応しません。

`error` の後、producer の行は `ERROR` とメッセージ `Configuration Error` を示します。このメッセージは、すべての configure の失敗時に公開 producer の基盤が設定します。指定したメッセージは `log` ウィンドウと `EUDAQLog*.log` に一行で出力され、続いて RunControl の `MSENSOR_0 in ERROR state` が出力されます。RunControl は `ERROR` を示し、状態ファイルの `rc_state` は `ERROR` です。他の producer は設定されますが、run は始まらず、raw ファイルも開かれません。

`hang` の後、producer は RunControl に応答しません。その行は前の run の状態のままで、数の更新は止まります。他の producer は設定され、RunControl は時間制限なしにその producer を待ちます。`rc_state` は `STOPPED` のままです。

公開 RunControl は configure をやり直しません。`error` の後は一連の run が終わり、次の run は始まらず、`stop`、`repeat`、`terminate` は `no applicable run` で拒否されます。`hang` の後は RunControl が待ち続けます。`end-producer` は producer を終了しますが、待機状態は終わらず、最後の run が停止した状態のため `stop`、`repeat`、`terminate` は拒否されます。どちらの場合も `docker cp` で出力を保存し、新しいセッションを開始します。テストビームでデバイスを再起動する必要があるときと同じです。この動作は公開 RunControl と producer のソースコードによるものです。`error` 状態は configure で失敗する producer の試験で確認しましたが、復旧の手順は公開イメージで最初から最後まで実行していません。

コマンドは fault を仕掛けるか解除すれば `0`、できなければ（RunControl が `TERMINATED` または `ERROR`、解除するものがない）`1`、不正な引数に `2` を返します。仕掛ける操作は `command-history.jsonl` に種類 `fault`、producer、モード、`error` のメッセージ、id（`--id` がなければ `operator-fault`）とともに一行で残り、`cancel` は種類 `fault_cancel` の行を加えます。configure で fault が使われると、`/tmp/session-run/fault/PRODUCER.state.json` に `state` `consumed` と時刻が書き込まれます。状態ファイルには fault が練習用であることを示すフィールドはありません。

## producer が応答を止めたとき

producer が接続されたまま応答を止めると、RunControl 画面ではそのイベント数が止まり、他の数は増え続け、状態は `RUNNING` のままになることがあります。data collector はその producer を待ちます。

テストビームでは担当者がそのウィンドウで producer を終了します。基準面は `rp` ウィンドウ、DUT producer は `dp` にあり、各 pane に producer のタイトルとプロセス番号が表示されます。その pane で Ctrl-C を押します。Ctrl-C に反応しない producer は次のコマンドで終了します。

```sh
# 停止した producer ALPIDE_plane_2 を終了します: SIGTERM、5 s 後に SIGKILL。
scripts/session_control.sh public-session end-producer ALPIDE_plane_2
```

コマンドは RunControl 画面に表示される producer 名を受け取り、操作を `command-history.jsonl` に記録します。その後 RunControl は producer が切断されたことを示します。

ある試験では残りの producer と collector は続き、`stop` 要求は受け付けられましたが、完了しませんでした。終了した producer は pane で再起動すると再接続しましたが、`UNINIT` のままで次の run には参加しませんでした。すべてのデバイスを再び使うには、`docker cp` で出力を保存し、新しいセッションを開始します。

## 応答しなくなった RunControl

`rc-freeze` は、producer、collector、session source、ビームをそのままに、セッションの RunControl プロセスを指定した時間だけ止めます。応答しなくなった RunControl と同じ状態になります。上で説明したキー入力による停止状態に近い状態を、必要なときに作れます:

```sh
# RunControl を 600 秒間止めます。その後は自動で再開します。
scripts/session_control.sh public-session rc-freeze 600 --id practice-rc-freeze

# 早めに再開させます。
scripts/session_control.sh public-session rc-freeze cancel
```

コマンドは RunControl プロセスに `SIGSTOP` を送ります。launcher は RunControl をジョブ制御のないシェルを通して起動するので、止まっている間も RunControl は `rc` ウィンドウのフォアグラウンドジョブのままです。コンテナー内のタイマーが `SECONDS` 後に `SIGCONT` を送り、`cancel` はすぐに送ります。`SECONDS` は 0 より大きく 1800 以下なので、解除を忘れた freeze も自動で終わります。タイマーは信号より先に起動され、タイマーが途中で終わってしまった場合は、`SECONDS` を過ぎた後の最初の `session_control.sh` コマンドが RunControl を再開させます。ほかのプロセスには信号を送らず、producer にも知らせません。

freeze の間、RunControl 画面は変わらず、`status.json` も書かれなくなります。`seq` と `updated_monotonic_ns` が止まり、ファイルは最後の `rc_state`、カウント、メッセージを持つ有効な JSON のまま残ります。これらは 0 ではなく古い値です。`stop`、`repeat`、`terminate` の要求には応答がありません。コマンドは 5 秒待った後、`RunControl did not answer within 5 s` というメッセージとともに `1` で終わります。要求はすでに送られ、制御 socket で待っています。RunControl が再開すると、待っていた要求を決まった順ではなく、いま届いたかのように処理するので、そのときに適用されることも拒否されることもあります。socket に待てる要求は 9 個程度までで、それ以降の要求は送られず、`RunControl is not taking connections` というメッセージとともに `1` で終わります。`stall` のように状態ファイルを読むほかのコマンドも、古い状態を見ることになります。

producer は event を RunControl を通さず collector に直接送るので、freeze の間も collector は event を組み立て続け、run の raw ファイルは大きくなり続けます。キー入力の場合と違い、run は止まりません。RunControl は止まっている間、指定した event 数で run を終えられません。再開するとカウントが現在の値まで一気に進み、RunControl は次の確認で run を止めるので、run は指定した event 数より多くの event を含みます。session source は run の終わりにだけ collector の進行を待つので、run の途中の freeze で止まることはありません。run の終了中に freeze すると、RunControl が再開するまで run の終了が遅れます。freeze、および run の終わりをまたぐ freeze は、公開イメージで最初から最後まで実行していません。

コマンドは、RunControl を止めたか再開させたときに `0`、そうでないとき（RunControl が実行中でない、すでに freeze 中、解除するものがない）に `1`、不正な引数に `2` を返します。コマンドは信号を送る前に、`command-history.jsonl` に種類 `rc_freeze`、秒数、プロセス id `pid`、状態ファイルの `rc_state`、id（`--id` がなければ `operator-rc-freeze`）を 1 行で残します。`cancel` は freeze の id で種類 `rc_freeze_cancel` の行を残します。freeze の終了は `/tmp/session-run/rc-freeze/state.json` に記録されます（`state`: `ended`、`reason`: `elapsed` または `cancelled`、および `resumed`）。

RunControl プロセスを止める代わりに終了させる機能は設けていません。公開 EUDAQ の producer と collector は RunControl との接続が閉じると終了するので、残るデバイスがなくなります。

## run 内の時間制の停滞

session source に 10 秒応答しない producer はその run から除外され、戻れません（[session source とデバイス喪失](session-core.md)）。したがって同じ run で続く停滞は、producer が応答し続ける場合だけ可能です。一時的な停滞の練習用に、`stall` は 1 台以上の msensor や ALPIDE プレーンが、接続と `RUNNING` 状態、ビームをそのままに、指定した時間だけ event を作らないようにします。

```sh
# MSENSOR_0 は現在の run で 90 秒間 event を作らず、同じ run で続けます。
scripts/session_control.sh public-session stall MSENSOR_0 90 --id practice-stall

# ALPIDE_plane_1 と ALPIDE_plane_4 は 30 秒間 event を作りません。
scripts/session_control.sh public-session stall ALPIDE_plane_1 ALPIDE_plane_4 30

# 停滞を早く終えます。
scripts/session_control.sh public-session stall MSENSOR_0 cancel
```

`SECONDS` は 0 より大きく 120 以下の数です。指定した producer はそれぞれ、実行中の run で接続されており `RUNNING` 状態の msensor（`MSENSOR_N`）か ALPIDE プレーンでなければならず、trigger ボードは対象外です。指定した producer ごとに別々の停滞がかかり、異なる producer の停滞と throttle は互いに独立に進みます。停滞中はその producer の data event 数は増えず、各 producer の event 数の最小値である `run.events` も止まります。他の producer は普段の rate で数え続けます。停滞した producer の背後のデバイス（msensor デバイスまたは仮想 ALPIDE ボード）は session source を読み続けて event を保持するため、source と他のデバイスは待たされません。保持した event は捨てず、停滞の後に順に送るため、その後は数が急に増え、run の raw ファイルは 1 つの run として閉じます。停滞は stop 要求、run の終了、または `cancel` で終了し、次の run に持ち越されません。120 秒の制限は保持する event の量を抑えます。

collector は遅い読み出しと同様に停滞した producer を待つため、他の producer のキューが停滞中の event の分だけ伸びます。collector のキューの長さが 10 秒以上異なると、RunControl 画面の collector の行にキューの長さとともに `Warning! Out of sync!` が表示され、同じ文は `status.json` の collector の `connections[].message` にも出ます。msensor は EUDAQ 状態タグ `stalled` も `1` にしますが、このタグは `status.json` と RunControl 画面には表示されません。上限に近い停滞と ALPIDE プレーンの停滞は公開イメージで最初から最後まで実行していません。

コマンドは指定したすべての producer で停滞が始まれば `0`、一つでも始まらなければ（実行中でない、すでに停滞中、5 秒以内に応答なし）`1`、同じ producer を 2 回指定した場合を含め、不正な引数では `2` を返します。始まった停滞ごとに、`command-history.jsonl` に種類 `stall`、producer、run、秒数、id（`--id` がなければ `operator-stall`）、producer の開始時刻 `started_monotonic_ns` を含む 1 行が加わります。終了はそこではなく `/tmp/session-run/stall/PRODUCER.state.json` に記録されます（`state` は `ended`、`reason` は `elapsed`、`cancelled`、または `run_ended`）。仮想 ALPIDE ボードは EUDAQ の run 番号を知らないため、ALPIDE プレーンの状態には `run` がなく、ボードは run が始まるたびに要求と状態を消します。

## run 内で遅くなったデバイス

`throttle` は、接続と `RUNNING` 状態、ビームをそのままに、1 台以上の msensor や ALPIDE プレーンが指定した時間だけ event の一部しか送らないようにします。ある読み出しシステムのブリッジソフトウェアが rate を制限した場合と同じです。停滞と違い、デバイスは送り続け、遅くなるだけです:

```sh
# MSENSOR_0 は現在の run で 150 秒間、event の約 3 分の 1 だけを送ります。
scripts/session_control.sh public-session throttle MSENSOR_0 --factor 0.33 150 --id practice-throttle

# ALPIDE_plane_2 と MSENSOR_0 は 60 秒間、event の約半分だけを送ります。
scripts/session_control.sh public-session throttle ALPIDE_plane_2 MSENSOR_0 --factor 0.5 60

# throttle を早く終えます。
scripts/session_control.sh public-session throttle MSENSOR_0 cancel
```

`FACTOR` は 0 より大きく 1 より小さい数です。producer は run 時間を壁時計の `FACTOR` 倍の速さでしか送らないため、その data event 数は普段の約 `FACTOR` 倍の rate で増え、他の producer は普段の rate のままです。停滞と同じくデバイスは session source を読み続け、送っていない分を保持するため、指定した producer だけが遅くなります。1 つのコマンドで指定した producer は同じ `FACTOR` を使い、factor を変えるには producer ごとにコマンドを送ります。`run.events` は各 producer のイベント数の最小値なので最も遅いデバイスに従います。保持した event は捨てずに throttle の後に順に送るため、そのとき数が速く増え、run は設定したイベント数で一つの run として閉じます。event を捨てないのは、公開 collector が trigger 番号を比べずに各 producer の次の event を一つずつ集めて event を作るためです。event が一つ欠けると、そのデバイスの以後の event がすべてずれます。

throttle 中は collector の中の他の producer のキューが伸びます。collector のキューの長さが 10 秒以上異なると、RunControl 画面の collector の行にキューの長さとともに `Warning! Out of sync!` が表示されます。テストビームで一つのシステムが遅れたときと同じです。同じ文は `status.json` の collector の `connections[].message` にも出ます。msensor は EUDAQ 状態タグ `throttled` も `1` にしますが、このタグは `status.json` と RunControl 画面には表示されません。

溜まる量 `SECONDS x (1 - FACTOR)` は停滞の上限と同じ 120 秒までです。`SECONDS` は 3600 以下です。`FACTOR` が 0.33 なら 179 秒までです。指定した producer はそれぞれ、実行中の run で接続されており `RUNNING` 状態の msensor（`MSENSOR_N`）か ALPIDE プレーンでなければならず、trigger ボードには対応していません。throttle は stop 要求、run の終了、または `cancel` で終了し、次の run には持ち越されません。同じ producer では throttle 中でも停滞が優先し、throttle は停滞の後、その時点でその producer が送った位置から続きます。`cancel` を含む throttle の要求には停滞中も応答します。上限に近い throttle と ALPIDE プレーンの throttle は公開イメージで最初から最後まで実行していません。

コマンドは指定したすべての producer で throttle が始まれば `0`、一つでも始まらなければ（実行中でない、すでに throttle 中、5 秒以内に応答なし）`1`、同じ producer を 2 回指定した場合を含め、不正な引数では `2` を返します。始まった throttle ごとに、`command-history.jsonl` に種類 `throttle`、producer、run、秒数、factor、id（`--id` がなければ `operator-throttle`）、`started_monotonic_ns` を含む 1 行が加わります。終了は `/tmp/session-run/throttle/PRODUCER.state.json` に記録されます（`state` は `ended`、`reason` は `elapsed`、`cancelled`、または `run_ended`。停滞と同じく ALPIDE プレーンでは `run` がありません）。

## エラーを報告し続けるデバイス

`error_flood` は、1 台の msensor が接続と `RUNNING` 状態を保ち、event を送り続け、ビームもそのままに、指定した時間だけ同じエラー行を繰り返し報告するようにします。データは流れ続けているのに、デバイスライブラリが読み出しエラーを報告し続ける場合と同じです。文言のほかには何も現れません。数は増え続け、RunControl は `RUNNING` のままです。

```sh
# MSENSOR_0 は現在の run で 3600 秒間、約 2 秒ごとにエラー行を報告します。
scripts/session_control.sh public-session error_flood MSENSOR_0 --message "I2C read error, retrying" --rate 0.5 3600 --id practice-flood

# 既定の文言 "read error, retrying" で 600 秒間、警告だけを報告します。
scripts/session_control.sh public-session error_flood MSENSOR_0 --level warn 600

# 早めに終えます。
scripts/session_control.sh public-session error_flood MSENSOR_0 cancel
```

繰り返すたびに、producer 名で始まる `ERROR` レベル（`--level warn` なら `WARN`）の行が `log` ウィンドウと `EUDAQLog*.log` に出ます。同じ文言がその producer の状態メッセージにもなり、RunControl 画面の producer の行と `status.json` の `connections[].message` に表示されます。このとき `connected` は true、`state` は `RUNNING` です。メッセージは次の状態更新で RunControl に届くので、コマンドから数秒遅れて表示されることがあります。その producer の data event 数、`run.events`、`rc_state` は影響を受けず、ほかの producer もそのままです。公開 RunControl は `ERROR` 状態の producer にだけ反応し、メッセージやログ行には反応しません。

時間切れや `cancel` で終わった後も、実際のデバイスの最後のメッセージと同じように、状態メッセージは残ります。run の終わりに公開 producer 基盤が `Stopped` に置き換え、次の run は `Started` で始まります。ソースが終わると msensor が状態メッセージとして `source_finished` を報告する有限の例では、その run の残りの間、flood の文言がその代わりになります。`wait_session.sh ready` はそれでもソースの終わりを検知します。flood は stop 要求や run の終了でも終了し、次の run には持ち越されません。

`SECONDS` は 0 より大きく 7200 以下です。`--rate` は 1 秒あたりの行数で、0.1 から 10 までです（既定 0.5）。`--message` は 1 行で 1〜200 文字です（既定 `read error, retrying`）。`--level` は `error`（既定）または `warn` です。指定する producer は、実行中の run で接続されており `RUNNING` 状態の msensor（`MSENSOR_N`）でなければならず、1 つのコマンドに 1 台です。error flood は同じ producer の停滞や throttle とは独立に動きます。1 時間の flood は公開イメージで最初から最後まで実行していません。

コマンドは、flood が始まるか解除されたときに `0`、そうでないとき（実行中でない、すでに flood 中、解除するものがない、5 秒以内に応答がない）に `1`、不正な引数に `2` を返します。始まった flood ごとに、`command-history.jsonl` に種類 `error_flood`、producer、run、秒数、rate、level、メッセージ、id（`--id` がなければ `operator-error-flood`）、`started_monotonic_ns` が 1 行で残ります。終了は `/tmp/session-run/error_flood/PRODUCER.state.json` に記録されます（`state` は `ended`、`reason` は `elapsed`、`cancelled` または `run_ended`、行数は `lines`）。

## QA の結果ファイル

QA は実行のたびにセッションのコンテナーの `/tmp/session-run/qa/latest.json`（最後の QA）を書き、`status` が `ok` なら `/tmp/session-run/qa/history.jsonl` に一行を加えます。次の項目が保持されます:

- `format`: `1`、これらの項目の版番号です。同じ `format` の中では下の項目の名前と意味は変わりません。項目が加わることはあります。意味を変えるときは `format` を上げます。
- `status`: `ok`（解析が終わった）、`not_aligned`（セットアップに位置のずれがあり、セッションにアライメントがないため解析の前に止まった）、`failed`（解析がエラーで終わった）。
- `started_utc`、`finished_utc`: QA の開始と終了、UTC の ISO 8601 時刻。
- `id`: `qa/` の下の結果ディレクトリ（有限の例は `example-...`）。
- `run`: 解析した run の raw ファイル名。
- `data_events`: 解析した完全なデータイベントの数（有限の例は最後の解析進行行の数）。
- `tracks`: 再構成したトラックの数。解析が報告しない場合は `null`。
- `efficiency`: DUT ごとに一つ、`dut`（解析名）、`percent`（%）、`plus` と `minus`（上下の誤差、%）、`matched` と `total`（ヒットが結び付いたトラックの数と数えたトラックの数）。DUT がなければ空です。
- `tiles_off`: オフのタイルがある DUT ごとに一行のテキストで、QA が表示するとおりの `Tiles off in NAME (not counted in its efficiency): T, T` です。オフのタイルがなければ空です。
- `tiles_off_ids`: 同じタイルを、DUT の解析名（例: `MSENSOR_3`）をキー、オフのタイル番号の昇順のリストを値とするオブジェクトとして書いたものです。番号は [msensor の説明](msensor.md) に従い、オフのタイルがなければ `{}` です。これらのタイルは `analysis-geometry.conf` の DUT のセクションにも `# tiles off: T, T` の行と mask ファイル `NAME-tiles-off.txt` として現れます。
- `alignment.id`: 使ったアライメント。アライメントがなければ `alignment` は `null` です。
- `session_id`: 結果を作ったセッションの id で、`session.json` の値と同じです（[自動実行](automation.md)）。`session.json` のないセッションディレクトリでは `null` です。
- `position_warning`: アライメントの後にデバイスが動いたようだと QA が判断したときだけあります。

`not_aligned` のとき `latest.json` にはこれらの項目のうち `format`、`status`、`session_id`、`started_utc`、`finished_utc`、`alignment`（`null`）だけがあります。`ok` と `failed` のときはすべてあり、`position_warning` は該当するときだけです。`failed` のときは `tracks` が `null` で `efficiency` が空のことがあります。`history.jsonl` の各行には `format`、`session_id`、`id`、`run`、`data_events`、`tracks`、`efficiency`、`started_utc`、`finished_utc` があります。二つのファイルのほかの項目は変わることがあります。QA コマンドはこれまでと同じ行を表示し、結果ページはこれらのファイルを読みます。

## Corryvreckan を自分で実行する

QA の設定は完全なイベントからなる run のスナップショットを読み、QA は解析の後にそれを削除します。終了した run の解析（`scripts/analyze_session.sh public-session --run NUMBER`）を Corryvreckan で直接繰り返すには、スナップショットを作り直し、新しいディレクトリでその設定を使って `corry` を実行します。`NUMBER` は run 番号に、`RESULT` は QA が表示した結果ディレクトリに置き換えます。

```sh
# 設定が読むパスに、終了した run のスナップショットを作り直します。
docker exec public-session python -m session_setup.snapshot /tmp/session-run/runNUMBER.raw RESULT/snapshot.raw

# その QA の設定で、新しいディレクトリで Corryvreckan を実行します。
docker exec public-session mkdir -p /tmp/corry-again
docker exec -w /tmp/corry-again public-session corry -c RESULT/analysis/corry.conf
```

`corry` はその run の QA と同じトラックと効率の行を表示します。
