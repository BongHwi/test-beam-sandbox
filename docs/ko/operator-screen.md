[English](../operator-screen.md) | [Korean](operator-screen.md) | [Japanese](../ja/operator-screen.md)

# 운영자 화면

세션은 빔이 꺼진 상태로 시작합니다. `scripts/start_session.sh`로 시작하거나 `--no-attach`로 시작한 뒤 `scripts/attach_session.sh`로 넘겨받습니다. 화면에서 떨어져도 세션은 계속됩니다.

![run 중 운영 화면의 RunControl 창입니다.](../images/runcontrol-screen.png)

## 창과 조작

공개 launcher는 `rc`(RunControl), `rp`(기준면 producer), `dp`(DUT producer), `sp`(지원 프로세스), `dc`(collector), `log`(로그 출력), `perf`(성능 출력) 창을 만듭니다. `log` 창에서는 공개 EUDAQ log collector가 돌며 RunControl, producer와 collector의 log 줄이 보입니다. run이 시작될 때마다 `RUN #NUMBER is started` 줄이 나오며, 같은 내용은 `EUDAQLog*.log` 파일에 저장되며 이 파일은 `/tmp/session-run`에 있습니다. `perf` 창에서는 `htop`이 돕니다. `Ctrl-b n`과 `Ctrl-b p`로 창을 옮기고 `Ctrl-b 0`으로 RunControl로 돌아가며 `Ctrl-b d`로 화면에서 떨어집니다. RunControl 화면에는 각 프로세스의 연결과 상태, 현재 설정, event 진행 상황이 표시됩니다. producer 줄이나 collector 줄의 event 수는 상태 응답마다, 약 1초에 한 번 바뀝니다. 공개 EUDAQ는 상태 요청에 다음 요청이 올 때에야 답하는 경우가 있어, event 수가 몇 초 동안 그대로였다가 한꺼번에 올랐습니다. `docker/base/eudaq-command-wakeup.patch`가 이를 고칩니다([공개 스택](public-stack.md)). 데이터가 들어오는지 확인하려면 아래의 분석을 다시 실행해 완전한 event 수를 비교합니다.

`S`는 이 run만 멈추고 다음 run이 곧바로 시작하며, 끝내려면 `T` 다음에 `Q`를 보냅니다.

RunControl에서 `S`는 현재 run을 멈추고 다음 설정으로 넘어가며, `R`은 현재 설정을 반복하고, `T`는 시퀀스를 종료하며, `Q`는 종료 후 화면을 닫습니다. 공개 RunControl의 키를 그대로 사용합니다.

화면이 상태 줄을 다시 그리는 순간에 키를 누르면 공개 RunControl이 완전히 멈출 수 있습니다. 화면이 더 바뀌지 않고 상태 파일과 raw 파일도 더 쓰이지 않으며, 상태 파일의 `updated_monotonic_ns`가 늘지 않고 제어 socket 요청에 답이 오지 않습니다. 이때는 `docker rm -f public-session`으로 세션을 지우고 다시 시작합니다. `scripts/session_control.sh public-session stop`, `repeat`, `terminate` 명령은 화면을 거치지 않으므로 이 영향을 받지 않습니다. 연습용으로는 `rc-freeze`로 RunControl이 응답하지 않는 상태를 원할 때 만들 수 있습니다. [응답을 멈춘 RunControl](#응답을-멈춘-runcontrol)을 보세요.


nestDAQ 세션에서는 `NESTDAQ:runners`에 붙습니다. 일곱 창은 `redis`, `webctl`, `slowdash`, `runners`, `sources`, `sink`, `dqm`입니다. [nestDAQ 모드](nestdaq.md)를 참조합니다.

## 빔과 분석

다른 터미널에서 `scripts/session_control.sh public-session on`, `off`, `beam-status`를 사용합니다. 각 명령은 최근 다섯 번의 변경을 UTC 시각과 함께 표시하고 컨테이너 안의 전체 기록 경로를 알려줍니다. `on`이나 `off`가 수락되어 빔 상태가 바뀌면 목록의 마지막 줄이 방금 한 변경입니다. 프로그램이 읽는 응답에는 `--json`을 붙입니다. 빔은 run 변경과 무관하게 유지됩니다.

`scripts/session_control.sh public-session stop`, `repeat`, `terminate`는 RunControl 요청 `stop_next`, `repeat`, `terminate`를 보냅니다. 화면에서 `S`, `R`, `T`를 누르는 것과 같습니다. 명령마다 RunControl의 JSON 응답을 출력하며, 요청이 받아들여지면 종료 코드 0, 아니면 1입니다. RunControl이 5초 안에 답하지 않을 때도 1입니다. `--id ID`는 요청의 id를 정하며, 응답과 `/tmp/session-run/status.json`의 `last_intent`에 그 id가 그대로 나옵니다. 주지 않으면 id는 `operator-stop`, `operator-repeat`, `operator-terminate`입니다. id는 영문자, 숫자, `.`, `-`, `_`로 된 1–64자입니다. 다른 id는 보내지 않고 종료 코드 2로 끝납니다. 같은 `--id ID`를 `on`과 `off`에도 사용할 수 있습니다.

`scripts/analyze_session.sh public-session`으로 현재 run의 한 시점까지 분석합니다. 반복 실행하면 더 나중의 데이터를 분석하며, `--run NUMBER`를 붙이면 닫힌 run을 선택합니다. 결과는 컨테이너 안의 서로 다른 디렉터리에 저장됩니다. 명령 출력 끝에는 공개 분석이 log에 적은 값이 그대로 나옵니다: snapshot의 완전한 event 수, 마지막 event 진행 줄, track 줄과 DUT마다의 `Total efficiency of detector ...` 줄입니다. 분석이 끝나면 임시 raw 데이터 사본은 지우고 `snapshot.json`과 결과는 남깁니다. `scripts/analyze_session.sh public-session --list`는 raw 파일의 run 번호를 오래된 순서로 보여 줍니다. run이 시작될 때 `log` 창에도 run 번호가 나옵니다. 분석 중에도 취득은 계속됩니다. 한도와 복구 방법은 [세션 소스와 장치 상실](session-core.md)을 참고합니다.

QA와 정렬은 각각 `Corryvreckan configuration: PATH (in the container)` 한 줄을 출력합니다. QA의 첫 줄은 컨테이너 안의 결과 디렉터리를 알려 주며, 그곳의 `analysis/output/histograms.root`에 histogram이 있습니다. `docker cp`로 복사해 ROOT로 엽니다. 실제 빔 테스트에서 분석한 뒤와 같습니다. 정렬의 설정 파일은 `/tmp/session-run/alignment/corryvreckan/`에 남아 정렬이 실행한 단계를 보여 줍니다. 그 파일들이 읽는 snapshot은 정렬이 끝날 때 지워집니다. [공식 Corryvreckan 저장소](https://gitlab.cern.ch/corryvreckan/corryvreckan)의 master commit `22fca3e43ceec7ba6263a5cf179cd57d5fff42fe`로 빌드합니다.

## 다음 run의 설정

공개 RunControl은 run마다 시작하기 전에 설정 파일을 다시 읽습니다. `--setup`으로 시작한 세션에서는 `scripts/session_control.sh public-session set`이 다음 run의 설정 하나를 바꾸며 현재 run은 기존 설정을 유지합니다. 바꿀 수 있는 항목은 `events`(`[run]`), ALPIDE plane의 `ithr`와 `strobe_length`, msensor의 `threshold_dac`, `readout`, `window_length_ns`, `strobe_delay_ns`, `strobe_length_ns`입니다. 이름과 값은 셋업 파일과 같고 같은 규칙으로 검사하며 다른 항목은 세션 시작 때의 값을 유지합니다.

```sh
# 다음 run의 세 번째 기준면 threshold를 설정합니다.
scripts/session_control.sh public-session set alpide 2 ithr 60

# 현재 run과 다음 run의 설정을 보여 줍니다.
scripts/session_control.sh public-session settings
```

변경은 현재 run이 정해진 event에 이르렀을 때나 `stop` (`S`) 또는 `repeat` (`R`) 뒤 RunControl이 다음 run을 설정할 때 적용됩니다. 각 run은 읽은 설정을 raw 파일 옆 `run<number>.conf`로 남기고 QA는 셋업 파일과 다른 설정을 알리며 각 변경은 세션 디렉터리의 `command-history.jsonl`에 한 줄로 남습니다. 실제 빔 테스트에서도 운영자는 run 사이에 같은 방법으로 설정 파일을 편집합니다.

`[trigger]`의 `trg`, `veto`, `count`도 다음 run부터 바꿀 수 있습니다:

```sh
scripts/session_control.sh public-session set trigger count "1xx1 xxx1"
```

명목 빔 rate `[beam] rate_hz`도 셋업 파일과 같은 범위(`1`–`1000`, rate spike가 있으면 `rate_hz`와 `spike_factor`의 곱이 `1000` 이하)에서 다음 run부터 바꿀 수 있습니다:

```sh
scripts/session_control.sh public-session set beam rate_hz 300
```

빔 rate는 RunControl 설정이 아닙니다. 세션 source가 다음 run을 시작할 때 읽고, 셋업의 rate에 더하는 숨은 부분(최대 20 Hz)은 그대로 둡니다. `run<number>.conf`에는 들어가지 않으며, `settings`는 `beam rate_hz`로 보여 주고, run이 시작되면 세션 source가 명목 rate와 source의 run 번호를 담은 종류가 `beam_rate`인 줄을 `source.sock.session.log`에 씁니다. 이 줄은 셋업과 다른 rate로 run이 시작될 때 씁니다. 처음 바꾼 뒤로는 각 run의 명목 rate를 세션 디렉터리의 `beam-runs.jsonl`에도 남기므로, `settings`는 현재 run과 다음 run의 rate를 비교하고 QA는 바뀐 rate를 `settings_changed`에 넣습니다. 다른 `[beam]` 항목은 세션을 시작한 그대로입니다. 이 명령은 EUDAQ 모드용입니다.

## 시작에 실패하는 run

RunControl은 run마다 시작하기 전에 모든 producer를 설정하므로, configure에서 실패하는 장치는 이전 run이 정상이었어도 다음 run의 시작을 막습니다. configure 중 readout 링크가 끊기는 경우와 같습니다. 연습용으로 `fault`는 msensor 하나의 다음 configure에 이런 실패를 걸어 둡니다. 현재 run은 바뀌지 않습니다:

```sh
# MSENSOR_0의 다음 configure가 메시지와 함께 실패합니다.
scripts/session_control.sh public-session fault MSENSOR_0 error --message "USB transfer error" --id practice-fault

# MSENSOR_0의 다음 configure가 응답하지 않습니다.
scripts/session_control.sh public-session fault MSENSOR_0 hang

# 다음 configure 전에 해제하거나, 걸어 둔 것과 쓰인 것을 봅니다.
scripts/session_control.sh public-session fault MSENSOR_0 cancel
scripts/session_control.sh public-session fault list
```

fault는 현재 run이 정해진 event 수에 이르렀을 때나 `stop` (`S`) 또는 `repeat` (`R`) 뒤 RunControl이 다음 run을 설정할 때 적용됩니다. `--message`가 없으면 메시지는 `USB transfer error during configure`입니다. producer마다 fault는 하나만 걸리며, 다시 걸면 바뀌고, 다음 configure에서 소비됩니다. ALPIDE 평면과 trigger 보드는 지원하지 않습니다.

`error` 뒤에는 producer 줄에 `ERROR`와 메시지 `Configuration Error`가 표시됩니다. 이 메시지는 공개 producer 기반에서 모든 configure 실패에 넣습니다. 지정한 메시지는 `log` 창과 `EUDAQLog*.log`에 한 줄로 나오고, 이어서 RunControl의 `MSENSOR_0 in ERROR state`가 나옵니다. RunControl은 `ERROR`를 표시하며 상태 파일의 `rc_state`는 `ERROR`입니다. 다른 producer는 설정되지만 run은 시작되지 않고 raw 파일도 열리지 않습니다.

`hang` 뒤에는 producer가 RunControl에 응답하지 않습니다. 그 줄은 이전 run의 상태를 유지하고 숫자는 멈춥니다. 다른 producer는 설정되며 RunControl은 시간 제한 없이 그 producer를 기다립니다. `rc_state`는 `STOPPED`로 남습니다.

공개 RunControl은 configure를 다시 시도하지 않습니다. `error` 뒤에는 run 순서가 끝나 다음 run이 시작되지 않고 `stop`, `repeat`, `terminate`는 `no applicable run`으로 거절됩니다. `hang` 뒤에는 RunControl이 계속 기다립니다. `end-producer`는 producer를 끝내지만 대기 상태는 끝내지 못하며, 마지막 run이 멈춘 상태라 `stop`, `repeat`, `terminate`는 거절됩니다. 두 경우 모두 `docker cp`로 출력을 보존하고 새 세션을 시작합니다. 빔 테스트에서 장치를 다시 시작해야 할 때와 같습니다. 이 동작은 공개 RunControl과 producer 소스에서 비롯된 것입니다. `error` 상태는 configure에서 실패하는 producer의 테스트에서 확인했고, 복구 절차는 공개 이미지에서 처음부터 끝까지 실행해 보지 않았습니다.

명령은 fault를 걸거나 해제하면 `0`, 그러지 못하면(RunControl이 `TERMINATED` 또는 `ERROR` 상태이거나 해제할 것이 없음) `1`, 잘못된 인수에 `2`를 반환합니다. fault를 거는 조작은 `command-history.jsonl`에 종류 `fault`, producer, 모드, `error`의 메시지, id(`--id`가 없으면 `operator-fault`)와 함께 한 줄로 남고, `cancel`은 종류가 `fault_cancel`인 줄을 더합니다. fault를 소비한 configure는 `/tmp/session-run/fault/PRODUCER.state.json`에 `state` `consumed`와 시각을 씁니다. 상태 파일에는 fault가 연습용임을 표시하는 필드가 없습니다.

## producer가 응답을 멈춤

producer가 연결된 채 응답을 멈추면 RunControl 화면에서 그 event 수는 멈추고 다른 수는 계속 늘어나며 상태는 `RUNNING`으로 남을 수 있습니다. data collector는 그 producer를 기다립니다.

실제 빔 테스트에서 운영자는 해당 창에서 producer를 끝냅니다. 기준면은 `rp` 창, DUT producer는 `dp` 창에 있으며 pane마다 producer 제목과 프로세스 번호가 보입니다. 해당 pane에서 Ctrl-C를 누릅니다. Ctrl-C에 반응하지 않는 producer는 다음 명령으로 끝냅니다.

```sh
# 멈춘 producer ALPIDE_plane_2를 끝냅니다: SIGTERM, 5 s 뒤 SIGKILL.
scripts/session_control.sh public-session end-producer ALPIDE_plane_2
```

명령은 RunControl 화면에 보이는 producer 이름을 받고 작업을 `command-history.jsonl`에 기록합니다. 그 뒤 RunControl은 producer의 연결이 끊긴 것으로 표시합니다.

한 테스트에서 남은 producer와 collector는 계속되었고 `stop` 요청은 받아들여졌지만 끝나지 않았습니다. 종료한 producer를 pane에서 다시 띄우자 연결됐으나 `UNINIT`로 남아 다음 run에 참여하지 못했습니다. 모든 장치를 다시 쓰려면 `docker cp`로 출력을 보존하고 새 세션을 시작합니다.

## 응답을 멈춘 RunControl

`rc-freeze`는 producer, collector, session source, 빔을 그대로 둔 채 세션의 RunControl 프로세스를 정해진 시간 동안 멈춥니다. 더는 응답하지 않는 RunControl과 같은 상태가 됩니다. 위에서 설명한 키 입력 때의 멈춘 상태와 비슷한 상태를 원할 때 만들 수 있습니다:

```sh
# RunControl을 600초 동안 멈춥니다. 그 뒤에는 저절로 다시 움직입니다.
scripts/session_control.sh public-session rc-freeze 600 --id practice-rc-freeze

# 예정보다 빨리 다시 움직이게 합니다.
scripts/session_control.sh public-session rc-freeze cancel
```

명령은 RunControl 프로세스에 `SIGSTOP`을 보냅니다. launcher는 RunControl을 job control이 없는 셸을 통해 시작하므로, 멈춘 동안에도 RunControl은 `rc` 창의 foreground job으로 남습니다. 컨테이너 안의 타이머가 `SECONDS` 뒤에 `SIGCONT`를 보내며, `cancel`은 바로 보냅니다. `SECONDS`는 0보다 크고 1800 이하라서, 해제를 잊은 freeze도 저절로 끝납니다. 타이머는 신호보다 먼저 시작되며, 타이머가 일찍 끝나 버리면 `SECONDS`가 지난 뒤의 첫 `session_control.sh` 명령이 RunControl을 다시 움직이게 합니다. 다른 프로세스에는 신호를 보내지 않으며, producer에게도 알리지 않습니다.

freeze 동안 RunControl 화면은 바뀌지 않고 `status.json`도 더 이상 쓰이지 않습니다. `seq`와 `updated_monotonic_ns`가 멈추며, 파일은 마지막 `rc_state`, 카운트, 메시지를 담은 유효한 JSON으로 남습니다. 이 값들은 0이 아니라 오래된 값입니다. `stop`, `repeat`, `terminate` 요청에는 응답이 없습니다. 명령은 5초를 기다린 뒤 `RunControl did not answer within 5 s` 메시지와 함께 `1`로 끝납니다. 요청은 이미 보내져 제어 socket에서 기다립니다. RunControl이 다시 움직이면 기다리던 요청을 정해지지 않은 순서로, 방금 도착한 것처럼 처리하므로, 그때 적용되거나 거절될 수 있습니다. socket에는 기다리는 요청이 9개쯤까지 쌓이며, 그 뒤의 요청은 보내지 않고 `RunControl is not taking connections` 메시지와 함께 `1`로 끝납니다. `stall`처럼 상태 파일을 읽는 다른 명령도 오래된 상태를 보게 됩니다.

producer는 event를 RunControl을 거치지 않고 collector에 바로 보내므로, freeze 동안에도 collector는 event를 계속 만들고 run의 raw 파일은 계속 커집니다. 키 입력 때와 달리 run이 멈추지는 않습니다. RunControl은 멈춘 동안 정해진 event 수에서 run을 끝낼 수 없습니다. 다시 움직이면 카운트가 현재 값으로 한 번에 올라가고, RunControl은 다음 확인 때 run을 멈추므로 run은 정해진 event 수보다 많은 event를 담습니다. session source는 run이 끝날 때만 collector 진행을 기다리므로 run 도중의 freeze로는 막히지 않습니다. run이 끝나는 중에 freeze하면 RunControl이 다시 움직일 때까지 run의 끝이 늦어집니다. freeze, 그리고 run의 끝에 걸친 freeze는 공개 이미지에서 처음부터 끝까지 실행해 보지 않았습니다.

명령은 RunControl을 멈추거나 다시 움직이게 하면 `0`, 그렇지 않으면(RunControl이 실행 중이 아님, 이미 freeze 중, 해제할 것이 없음) `1`, 잘못된 인수에 `2`를 반환합니다. 명령은 신호를 보내기 전에 `command-history.jsonl`에 종류 `rc_freeze`, 초, 프로세스 id `pid`, 상태 파일의 `rc_state`, id(`--id`가 없으면 `operator-rc-freeze`)를 한 줄로 남깁니다. `cancel`은 해당 freeze의 id와 종류 `rc_freeze_cancel`을 담은 줄을 남깁니다. freeze의 종료는 `/tmp/session-run/rc-freeze/state.json`에 기록됩니다(`state`: `ended`, `reason`: `elapsed` 또는 `cancelled`, 그리고 `resumed`).

RunControl 프로세스를 멈추는 대신 끝내는 기능은 두지 않았습니다. 공개 EUDAQ의 producer와 collector는 RunControl과의 연결이 닫히면 끝나므로, 남는 장치가 없게 됩니다.

## run 안의 시간제 정체

session source에 10초 동안 응답하지 않은 producer는 그 run에서 제외되며 다시 들어올 수 없으므로([session source와 장치 손실](session-core.md)), 같은 run에서 이어지는 정체는 producer가 계속 응답할 때만 가능합니다. 일시적 정체를 연습하도록 `stall`은 하나 이상의 msensor나 ALPIDE 평면이 연결과 `RUNNING` 상태, 빔을 그대로 둔 채 정해진 시간 동안 event를 만들지 않게 합니다.

```sh
# MSENSOR_0이 현재 run에서 90초 동안 event를 만들지 않다가 같은 run에서 이어 갑니다.
scripts/session_control.sh public-session stall MSENSOR_0 90 --id practice-stall

# ALPIDE_plane_1과 ALPIDE_plane_4가 30초 동안 event를 만들지 않습니다.
scripts/session_control.sh public-session stall ALPIDE_plane_1 ALPIDE_plane_4 30

# 정체를 일찍 끝냅니다.
scripts/session_control.sh public-session stall MSENSOR_0 cancel
```

`SECONDS`는 0보다 크고 120 이하인 수입니다. 지정한 producer는 각각 실행 중인 run에서 연결되어 있고 `RUNNING` 상태인 msensor(`MSENSOR_N`)나 ALPIDE 평면이어야 하며 trigger 보드는 지원하지 않습니다. 지정한 producer마다 따로 정체가 걸리고, 서로 다른 producer의 정체와 throttle은 서로 독립적으로 진행됩니다. 정체 동안 그 producer의 data event 수는 늘지 않고, 각 producer의 event 수 가운데 가장 작은 값인 `run.events`도 함께 멈춥니다. 다른 producer는 평소 rate로 계속 셉니다. 정체한 producer 뒤의 장치(msensor 장치나 가상 ALPIDE 보드)는 session source를 계속 읽으며 event를 보관하므로 source와 다른 장치는 막히지 않습니다. 보관한 event는 버리지 않고 정체가 끝난 뒤에 순서대로 보내므로 그때 수가 빠르게 늘고, run의 raw 파일은 하나의 run으로 닫힙니다. stop 요청, run 종료 또는 `cancel`로 정체가 끝나며, 정체는 다음 run으로 넘어가지 않습니다. 120초 한도는 보관하는 event의 양을 제한합니다.

collector는 느린 읽기와 같이 정체한 producer를 기다리므로 다른 producer의 큐가 정체 동안의 event만큼 늘어납니다. collector의 큐 길이가 10초 이상 다르면 RunControl 화면의 collector 줄에 큐 길이와 함께 `Warning! Out of sync!`가 보이며, 같은 문구가 `status.json`의 collector `connections[].message`에도 나옵니다. msensor는 EUDAQ 상태 태그 `stalled`도 `1`로 설정하지만, 이 태그는 `status.json`과 RunControl 화면에 나오지 않습니다. 한도에 가까운 정체와 ALPIDE 평면의 정체는 공개 이미지에서 처음부터 끝까지 실행해 보지 않았습니다.

명령은 지정한 모든 producer에서 정체가 시작되면 `0`, 하나라도 시작되지 않으면(실행 중 아님, 이미 정체 중, 5초 안에 응답 없음) `1`, 같은 producer를 두 번 쓴 경우를 포함한 잘못된 인수에 `2`를 반환합니다. 시작된 정체마다 `command-history.jsonl`에 종류 `stall`, producer, run, 초, id(`--id`가 없으면 `operator-stall`), producer의 시작 시각 `started_monotonic_ns`가 한 줄로 남습니다. 끝은 그 파일에 기록되지 않고 `/tmp/session-run/stall/PRODUCER.state.json`에 기록됩니다(`state` `ended`, `reason` `elapsed`, `cancelled` 또는 `run_ended`). 가상 ALPIDE 보드는 EUDAQ run 번호를 모르므로 ALPIDE 평면의 상태에는 `run`이 없으며, 보드는 run이 시작될 때마다 요청과 상태를 지웁니다.

## run 안에서 느려진 장치

`throttle`은 연결과 `RUNNING` 상태, 빔을 그대로 둔 채 하나 이상의 msensor나 ALPIDE 평면이 정해진 시간 동안 event의 일부만 내보내게 합니다. 한 readout 시스템의 bridge 소프트웨어가 rate를 제한하는 경우와 같습니다. 정체와 달리 장치는 계속 보내지만 느려질 뿐입니다:

```sh
# MSENSOR_0은 현재 run에서 150초 동안 event의 약 3분의 1만 내보냅니다.
scripts/session_control.sh public-session throttle MSENSOR_0 --factor 0.33 150 --id practice-throttle

# ALPIDE_plane_2와 MSENSOR_0이 60초 동안 event의 약 절반만 내보냅니다.
scripts/session_control.sh public-session throttle ALPIDE_plane_2 MSENSOR_0 --factor 0.5 60

# throttle을 일찍 끝냅니다.
scripts/session_control.sh public-session throttle MSENSOR_0 cancel
```

`FACTOR`는 0보다 크고 1보다 작습니다. producer는 run 시간을 벽시계의 `FACTOR`배 속도로만 보내므로 그 producer의 data event 수는 평소의 약 `FACTOR`배 속도로 늘고, 다른 producer는 평소 rate를 유지합니다. 정체와 마찬가지로 장치는 session source를 계속 읽으며 보내지 않은 것을 보관하므로, 지정한 producer만 느려집니다. 한 명령에서 지정한 producer는 같은 `FACTOR`를 쓰며, factor를 다르게 하려면 producer마다 명령을 따로 보냅니다. `run.events`는 각 producer의 event 수 가운데 가장 작은 값이라 가장 느린 장치를 따릅니다. 보관한 event는 버리지 않고 throttle이 끝난 뒤에 순서대로 보내므로 그때 수가 빠르게 늘고, run은 정해진 event 수에서 하나의 run으로 닫힙니다. event를 버리지 않는 이유는 공개 collector가 trigger 번호를 비교하지 않고 각 producer의 다음 event를 하나씩 모아 event를 만들기 때문입니다. event가 하나 빠지면 그 장치의 이후 event가 모두 어긋납니다.

throttle 동안 collector 안의 다른 producer 큐가 늘어납니다. collector의 큐 길이가 10초 이상 다르면 RunControl 화면의 collector 줄에 큐 길이와 함께 `Warning! Out of sync!`가 보이며, 빔 테스트에서 한 시스템이 뒤처질 때와 같습니다. 같은 문구가 `status.json`의 collector `connections[].message`에도 나옵니다. msensor는 EUDAQ 상태 태그 `throttled`도 `1`로 설정하지만, 이 태그는 `status.json`과 RunControl 화면에 나오지 않습니다.

밀린 양 `SECONDS x (1 - FACTOR)`는 정체의 한도인 120초까지입니다. `SECONDS`는 3600 이하입니다. `FACTOR`가 0.33이면 179초까지 가능합니다. 지정한 producer는 각각 실행 중인 run에서 연결되어 있고 `RUNNING` 상태인 msensor(`MSENSOR_N`)나 ALPIDE 평면이어야 하며 trigger 보드는 지원하지 않습니다. stop 요청, run 종료 또는 `cancel`로 throttle이 끝나며, throttle은 다음 run으로 넘어가지 않습니다. 같은 producer의 throttle 중에는 정체가 우선하며, throttle은 정체가 끝난 뒤 그 시점에 그 producer가 보낸 위치에서 이어집니다. 정체 중에도 `cancel`을 포함한 throttle 요청에 응답합니다. 한도에 가까운 throttle과 ALPIDE 평면의 throttle은 공개 이미지에서 처음부터 끝까지 실행해 보지 않았습니다.

명령은 지정한 모든 producer에서 throttle이 시작되면 `0`, 하나라도 시작되지 않으면(실행 중 아님, 이미 throttle 중, 5초 안에 응답 없음) `1`, 같은 producer를 두 번 쓴 경우를 포함한 잘못된 인수에 `2`를 반환합니다. 시작된 throttle마다 `command-history.jsonl`에 종류 `throttle`, producer, run, 초, factor, id(`--id`가 없으면 `operator-throttle`), `started_monotonic_ns`가 한 줄로 남습니다. 끝은 `/tmp/session-run/throttle/PRODUCER.state.json`에 기록됩니다(`state` `ended`, `reason` `elapsed`, `cancelled` 또는 `run_ended`. 정체와 같이 ALPIDE 평면에는 `run`이 없습니다).

## 오류를 계속 보고하는 장치

`error_flood`는 msensor 하나가 연결과 `RUNNING` 상태를 유지하고 event를 계속 보내며 빔도 그대로인 채, 정해진 시간 동안 같은 오류 줄을 되풀이해 보고하게 합니다. 데이터는 계속 흐르는데 장치 라이브러리가 읽기 오류를 계속 보고하는 경우와 같습니다. 문구 말고는 드러나는 것이 없습니다. 수는 계속 늘고 RunControl은 `RUNNING`에 머뭅니다.

```sh
# MSENSOR_0이 현재 run에서 3600초 동안 약 2초마다 오류 줄을 보고합니다.
scripts/session_control.sh public-session error_flood MSENSOR_0 --message "I2C read error, retrying" --rate 0.5 3600 --id practice-flood

# 기본 문구 "read error, retrying"으로 600초 동안 경고만 보고합니다.
scripts/session_control.sh public-session error_flood MSENSOR_0 --level warn 600

# 일찍 끝냅니다.
scripts/session_control.sh public-session error_flood MSENSOR_0 cancel
```

되풀이할 때마다 producer 이름으로 시작하는 `ERROR` 수준(`--level warn`이면 `WARN`)의 줄이 `log` 창과 `EUDAQLog*.log`에 남습니다. 같은 문구가 그 producer의 상태 메시지로도 쓰여, RunControl 화면의 producer 줄과 `status.json`의 `connections[].message`에 나옵니다. 이때 `connected`는 true, `state`는 `RUNNING`입니다. 메시지는 다음 상태 갱신 때 RunControl에 전해지므로 명령 뒤 몇 초 늦게 보일 수 있습니다. 그 producer의 data event 수, `run.events`, `rc_state`는 영향을 받지 않으며, 다른 producer도 그대로입니다. 공개 RunControl은 `ERROR` 상태인 producer에만 반응하고, 메시지나 로그 줄에는 반응하지 않습니다.

시간이 다 되거나 `cancel`로 끝난 뒤에도, 실제 장치의 마지막 메시지처럼 상태 메시지는 남아 있습니다. run이 끝날 때 공개 producer 기반이 `Stopped`로 바꾸며, 다음 run은 `Started`로 시작합니다. 소스가 끝나면 msensor가 상태 메시지로 `source_finished`를 보고하는 유한 예제에서는, 그 run의 나머지 동안 flood 문구가 그 자리를 대신합니다. `wait_session.sh ready`는 그래도 소스의 끝을 알아챕니다. flood는 stop 요청이나 run 종료로도 끝나며, 다음 run으로 넘어가지 않습니다.

`SECONDS`는 0보다 크고 7200 이하입니다. `--rate`는 초당 줄 수로 0.1부터 10까지입니다(기본 0.5). `--message`는 한 줄로 1~200자입니다(기본 `read error, retrying`). `--level`은 `error`(기본) 또는 `warn`입니다. 지정한 producer는 실행 중인 run에서 연결되어 있고 `RUNNING` 상태인 msensor(`MSENSOR_N`)여야 하며, 명령 하나에 producer 하나입니다. error flood는 같은 producer의 정체나 throttle과는 따로 움직입니다. 한 시간짜리 flood는 공개 이미지에서 처음부터 끝까지 실행해 보지 않았습니다.

명령은 flood가 시작되거나 해제되면 `0`, 그렇지 않으면(실행 중 아님, 이미 flood 중, 해제할 것이 없음, 5초 안에 응답 없음) `1`, 잘못된 인수에 `2`를 반환합니다. 시작된 flood마다 `command-history.jsonl`에 종류 `error_flood`, producer, run, 초, rate, level, 메시지, id(`--id`가 없으면 `operator-error-flood`), `started_monotonic_ns`가 한 줄로 남습니다. 끝은 `/tmp/session-run/error_flood/PRODUCER.state.json`에 기록됩니다(`state`는 `ended`, `reason`은 `elapsed`·`cancelled`·`run_ended` 가운데 하나, 줄 수는 `lines`).

## QA 결과 파일

QA는 실행할 때마다 세션 컨테이너의 `/tmp/session-run/qa/latest.json`(마지막 QA)을 쓰고, `status`가 `ok`이면 `/tmp/session-run/qa/history.jsonl`에 한 줄을 더합니다. 다음 항목이 유지됩니다:

- `format`: `1`, 이 항목들의 판 번호입니다. 같은 `format` 안에서 아래 항목의 이름과 뜻은 바뀌지 않습니다. 항목이 더해질 수는 있습니다. 뜻이 바뀌면 `format`을 올립니다.
- `status`: `ok`(분석이 끝남), `not_aligned`(셋업에 위치 어긋남이 있고 세션에 정렬이 없어 분석 전에 멈춤), `failed`(분석이 오류로 끝남).
- `started_utc`, `finished_utc`: QA의 시작과 끝, UTC의 ISO 8601 시각.
- `id`: `qa/` 아래의 결과 디렉터리(유한 예제는 `example-...`).
- `run`: 분석한 run의 raw 파일 이름.
- `data_events`: 분석한 완료된 data event 수(유한 예제는 마지막 분석 진행 줄의 수).
- `tracks`: 재구성한 track 수. 분석이 알리지 않으면 `null`.
- `efficiency`: DUT마다 하나씩, `dut`(분석 이름), `percent`(%), `plus`와 `minus`(위아래 오차, %), `matched`와 `total`(hit가 연결된 track 수와 센 track 수). DUT가 없으면 비어 있습니다.
- `tiles_off`: 끈 타일이 있는 DUT마다 텍스트 한 줄씩이며, QA가 출력하는 그대로 `Tiles off in NAME (not counted in its efficiency): T, T`입니다. 끈 타일이 없으면 비어 있습니다.
- `tiles_off_ids`: 같은 타일을 DUT의 분석 이름(예: `MSENSOR_3`)을 키로, 끈 타일 번호의 오름차순 목록을 값으로 하는 객체로 적은 것입니다. 번호는 [msensor 안내](msensor.md)를 따르며, 끈 타일이 없으면 `{}`입니다. 이 타일은 `analysis-geometry.conf`의 DUT 섹션에도 `# tiles off: T, T` 줄과 mask 파일 `NAME-tiles-off.txt`로 나옵니다.
- `alignment.id`: 쓴 정렬. 정렬이 없으면 `alignment`는 `null`입니다.
- `session_id`: 결과를 만든 세션의 id로, `session.json`의 값과 같습니다([자동 실행](automation.md)). `session.json`이 없는 세션 디렉터리에서는 `null`입니다.
- `position_warning`: 정렬 뒤 장치가 움직인 것 같다고 QA가 볼 때만 있습니다.

`not_aligned`이면 `latest.json`에는 이 항목 가운데 `format`, `status`, `session_id`, `started_utc`, `finished_utc`, `alignment`(`null`)만 있습니다. `ok`와 `failed`이면 모두 있고, `position_warning`은 해당할 때만 있습니다. `failed`이면 `tracks`가 `null`이고 `efficiency`가 비어 있을 수 있습니다. `history.jsonl`의 줄마다 `format`, `session_id`, `id`, `run`, `data_events`, `tracks`, `efficiency`, `started_utc`, `finished_utc`가 있습니다. 두 파일의 다른 항목은 바뀔 수 있습니다. QA 명령은 전과 같은 줄을 출력하고, 결과 페이지는 이 파일들을 읽습니다.

## Corryvreckan을 직접 실행하기

QA 설정은 완전한 event로 된 run의 snapshot을 읽으며, QA는 분석 뒤 그것을 지웁니다. 닫힌 run의 분석(`scripts/analyze_session.sh public-session --run NUMBER`)을 Corryvreckan으로 직접 되풀이하려면 snapshot을 다시 만들고, 새 디렉터리에서 그 설정으로 `corry`를 실행합니다. `NUMBER`는 run 번호로, `RESULT`는 QA가 출력한 결과 디렉터리로 바꿉니다.

```sh
# 설정이 읽는 경로에 닫힌 run의 snapshot을 다시 만듭니다.
docker exec public-session python -m session_setup.snapshot /tmp/session-run/runNUMBER.raw RESULT/snapshot.raw

# 그 QA의 설정으로 새 디렉터리에서 Corryvreckan을 실행합니다.
docker exec public-session mkdir -p /tmp/corry-again
docker exec -w /tmp/corry-again public-session corry -c RESULT/analysis/corry.conf
```

`corry`는 그 run의 QA와 같은 track과 효율 줄을 출력합니다.
