[English](../qa-computer.md) | [Korean](../ko/qa-computer.md) | [Japanese](../ja/qa-computer.md)

# 다른 컴퓨터에서 QA

테스트 빔에서는 DAQ 컴퓨터가 raw 파일을 쓰고, 별도의 QA 컴퓨터가 그 파일을 rsync로 복사해 분석합니다. DAQ 컴퓨터에서는 데이터를 읽기만 합니다. 샌드박스도 같은 방식으로 나눌 수 있습니다. 세션은 한 컴퓨터에서 돌리고, 정렬과 QA는 다른 컴퓨터에서 세션 디렉터리의 복사본으로 합니다. 두 컴퓨터 모두 Docker가 필요하며, QA 컴퓨터에는 전체 이미지(`--acquisition-only`가 아닌 `scripts/build_session.sh`)가 필요합니다.

## 세션 디렉터리 내보내기

`--export`가 없으면 세션 디렉터리 `/tmp/session-run`은 세션 컨테이너 안에만 있습니다. `--export`를 주면 Docker 볼륨이나 호스트 디렉터리에 둡니다.

```bash
# 이름 있는 볼륨(macOS에서 권장).
scripts/start_session.sh --setup configs/setups/default.ini --name public-session --export public-session-data
# 호스트 디렉터리: 슬래시가 들어간 값.
scripts/start_session.sh --setup configs/setups/default.ini --name public-session --export ./session-data
```

볼륨이나 디렉터리는 새것이거나 비어 있어야 하며, 새 세션에는 새 볼륨이나 디렉터리가 필요합니다. 세션 컨테이너는 여전히 네트워크 없이 돌고, 세션은 `--export`가 없을 때와 똑같이 동작합니다. Linux에서 호스트 디렉터리의 파일 소유자는 컨테이너 사용자인 root입니다. 컨테이너를 지워도 볼륨은 남으니 `docker volume rm public-session-data`로 지웁니다.

디렉터리에는 여러 파일 가운데 `run<N>.raw`, `run<N>.conf`, `a.conf`, `status.json`, `setup.json`, `session.json`, `analysis-geometry.conf`와 끈 타일의 mask 파일(`<NAME>-tiles-off.txt`), `beam-runs.jsonl`, `session-mode`, `command-history.jsonl`, `alignment/`, `qa/`가 있습니다. 소켓(`control.sock`, `source.sock`, nestDAQ 모드의 `nestdaq/*.ctl`)은 컨테이너 안에서만 쓰므로 복사본에서는 뺍니다(아래 `--exclude '*.sock' --exclude '*.ctl'`).

DAQ 컴퓨터의 다른 컨테이너는 이 디렉터리를 읽기 전용으로 마운트할 수 있습니다. 볼륨이나 디렉터리로 마운트하거나(`-v public-session-data:/session:ro`), 세션 컨테이너를 통해 마운트합니다(`--volumes-from public-session:ro`, `/tmp/session-run`에 마운트됨).

## 읽기 전용 rsync 엔드포인트

엔드포인트은 sshd가 도는 별도 컨테이너입니다. 세션 디렉터리를 읽기 전용으로 마운트하고, 계정은 `session` 하나이며 등록된 키로는 `rrsync -ro`만 실행할 수 있습니다. 세션 디렉터리에서 복사하는 것은 되고, 그 밖의 경로, 쓰기, 셸, 포워딩은 거부됩니다. 이를 위해 rsync 3.1.3의 `rrsync`를 고쳤습니다. macOS rsync 클라이언트의 `--dirs`를 받고, `--files-from`을 거부하며, 와일드카드를 펼친 뒤 모든 경로를 검사합니다(`docker/rsync/patch-rrsync.sh`). 이미지를 한 번 빌드하고, `--export`로 시작한 세션에 대해 엔드포인트을 시작합니다.

```bash
scripts/build_session.sh --rsync
scripts/serve_session.sh public-session --key ~/.ssh/qa_computer.pub [--port 2222] [--address 0.0.0.0]
```

`--key`는 QA 컴퓨터의 공개 키가 한 개 이상 든 파일로, 한 줄에 옵션 없는 키 하나씩 씁니다. 명령은 처음 접속할 때 비교할 호스트 키 지문을 출력합니다. 호스트 키는 볼륨 `session-rsync-host-keys`에 남아 이후 세션에서도 같습니다. QA 컴퓨터에서는 다음과 같이 합니다.

```bash
rsync -a --delete --exclude '*.sock' --exclude '*.ctl' -e 'ssh -p 2222' session@DAQ_HOST: ./session-copy/
```

같은 명령을 다시 실행하면 복사본이 최신 상태로 갱신됩니다. 아직 기록 중인 raw 파일은 기록된 부분까지 복사되며, QA와 정렬은 그 가운데 완전한 이벤트만 씁니다. 엔드포인트은 `scripts/serve_session.sh public-session --stop`으로 멈춥니다. 포트를 여는 것은 엔드포인트 컨테이너이고, 세션 컨테이너는 계속 네트워크 없이 돕니다.

## 복사본으로 정렬과 QA

```bash
scripts/align_session.sh --session-dir ./session-copy [--out ./session-copy-qa] [--run NUMBER] [--save alignment.json]
scripts/analyze_session.sh --session-dir ./session-copy [--out ./session-copy-qa] [--run NUMBER | --list] [--alignment alignment.json]
```

각 명령은 전체 이미지로 네트워크 없는 컨테이너를 띄워 복사본을 읽기 전용으로 마운트하고, `alignment/`와 `qa/`를 출력 디렉터리에 씁니다. 출력 디렉터리의 기본값은 복사본 경로 뒤에 `-qa`를 붙인 것(볼륨이면 `./NAME-qa`)이며, 결과 파일의 소유자는 명령을 실행한 사용자입니다. 복사본은 바뀌지 않으므로 `rsync --delete`가 결과를 지우지 않습니다. `--session-dir`에는 볼륨 이름도 줄 수 있습니다. QA는 출력 디렉터리의 정렬을 먼저 쓰고, 없으면 세션 디렉터리의 정렬을 씁니다. 장치와 맞지 않는 정렬은 메시지를 내고 건너뜁니다. 복사본에서는 정렬이 이벤트가 더 쌓이기를 기다리지 않고, 복사된 그대로의 run을 씁니다. 결과 페이지(`--page`)는 세션 컨테이너가 있어야 합니다. 컨테이너 안에서는 모듈도 같은 옵션을 받습니다: `python -m session_setup.analyze --session-dir DIR --out DIR`, `python -m session_setup.align --session-dir DIR --out DIR`.

QA는 `analysis-geometry.conf`와 그 mask 파일, `setup.json`, raw 파일과 그 `run<N>.conf`, `beam-runs.jsonl`(바뀐 설정을 알리기 위한 run별 빔 rate), `session-mode`, `session.json`, 있으면 `alignment/alignment.json`을 읽습니다. 정렬은 같은 파일과 `status.json`을 읽습니다. `a.conf`는 다음 run의 설정이므로 읽지 않습니다.

## 정렬 다시 쓰기

정렬에는 이벤트당 약 10 ms가 걸립니다. 같은 셋업의 이후 세션은 정렬을 다시 쓸 수 있습니다. 숨은 위치 offset은 `offset_draw`와 각 장치의 장착 상태로 정해지므로 그 셋업의 모든 세션에서 같습니다. `--save FILE`로 정렬을 저장하고 `scripts/start_session.sh --alignment FILE`이나 `scripts/analyze_session.sh --session-dir DIR --alignment FILE`에 줍니다. 장치가 같을 때만 쓰입니다([정렬](alignment.md)). `offset_draw`도 바꾸지 않아야 합니다. 이 값을 바꾸면 장치 목록은 그대로인 채 장치가 움직입니다.

## 세션 id와 끈 타일

`session.json`에는 세션 id가 있고, QA 결과와 정렬은 이 값을 `session_id`로 적습니다([자동 실행](automation.md)). QA 결과는 끈 타일을 `tiles_off`와 `tiles_off_ids`에 적습니다([운영 화면 안내](operator-screen.md)).
