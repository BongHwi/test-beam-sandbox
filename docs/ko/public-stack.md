[English](../public-stack.md) | [Korean](../ko/public-stack.md) | [Japanese](../ja/public-stack.md)

# 공개 스택과 소스 버전

이 시스템의 응답은 합성값이며 실제 장비의 측정값이 아닙니다. [공식 Corryvreckan 저장소](https://gitlab.cern.ch/corryvreckan/corryvreckan)의 master commit `22fca3e43ceec7ba6263a5cf179cd57d5fff42fe`로 빌드합니다.

## 빌드

`scripts/build_session.sh`로 빌드합니다. EUDAQ 설치 경로는 `/opt/eudaq`, 소스는 `/opt/eudaq-src`, 빌드는 `/opt/eudaq-build`이며 Corryvreckan은 `/opt/corry`에 있습니다. 고정 의존성은 `docker/versions.lock`에 있습니다. `tests/scripts/smoke_public_stack.sh`로 공개 스택을 검사합니다.

## 공개 출처와 변경

EUDAQ는 https://github.com/eudaq/eudaq 의 master commit `81fb3959badd4152d88528d3adee2113d01cd668`에서 가져옵니다(LGPL-3.0). 이는 v2.9.0 이후 세 번째 commit입니다. ITS3 producer와 변환기를 직접 사용합니다. Corryvreckan은 위의 공식 master commit을 사용합니다(MIT).

`docker/base/corry-root-eigen.patch`는 Eigen track 불확도 벡터의 ROOT dictionary를 추가합니다. 11줄을 추가하고 0줄을 삭제합니다. 고정한 EUDAQ commit에는 [eudaq#828](https://github.com/eudaq/eudaq/pull/828)이 들어 있습니다. 이 변경은 명령과 event를 전달하는 스레드가 깨어날 때마다 큐를 다시 확인하게 합니다. 이전 버전에서는 대기가 끝날 무렵 도착한 명령이나 event가 다음 것이 올 때까지 큐에 남았습니다. 그래서 STATUS 요청에 1초 뒤 다음 요청이 올 때에야 답하는 경우가 있었습니다. [eudaq#827](https://github.com/eudaq/eudaq/pull/827)도 들어 있으며, ITS3 RunControl 화면을 상태 lock 밖에서 갱신하고 `--single_run`을 추가합니다. `runcontrol/ITS3RunControl.patch`는 관측과 제어 hook을 추가합니다. 14줄을 추가하고 3줄을 삭제합니다. `runcontrol/ITS3start.patch`는 launcher 옵션, 통합과 listener 준비 확인을 추가합니다. 126줄을 추가하고 10줄을 삭제합니다. 별도의 hook 구현은 `runcontrol/`에 있습니다. ROOT, Ubuntu, conda, Python, jsoncons와 tmux의 소스 버전과 digest는 `docker/versions.lock`, `docker/architectures.lock`, `docker/base/` 잠금 파일과 `docker/tmux/apt-build.lock`에 있습니다.

## 고정 의존성

빌드에 고정된 공개 출처와 버전입니다. 패키지별 고정값과 checksum은 표의 잠금 파일에 있습니다.

| 출처 | 버전과 잠금 |
|---|---|
| ROOT ARM64 | https://hub.docker.com/r/rootproject/root, `6.30.02-conda`, `sha256:200ae4092d3dd079dc9dc131e743634f01eeb4a88fc4b50f149a0154bfdabb54` |
| ROOT amd64 base | https://hub.docker.com/r/rootproject/root, `6.26.10-conda`, `sha256:b07bf891c90a3f3a0be8dc0e36689815192aa03cfdefb74014a309305498a105` |
| ROOT amd64 conda | https://conda.anaconda.org/conda-forge/, `root=6.30.2=py311h320fe9a_1`, `sha256:3b0d3649a5099c9fb8d65c2f3bed49f32265c85790074e97643c115677f11962` |
| Python amd64 conda | https://www.python.org/, `python=3.11.6=hab00c5b_0_cpython`, `sha256:84f13bd70cff5dcdaee19263b2d4291d5793856a718efc1b63a9cfa9eb6e2ca1` |
| ROOT base amd64 conda | https://conda.anaconda.org/conda-forge/, `root_base=6.30.2=py311he0b698f_1`, `sha256:949f1ba92f64f91fc2524cf2474c8f68a87d97862f0a8cf53122d7945af2d6a4` |
| Ubuntu | http://ports.ubuntu.com/ubuntu-ports/, `20.04`, `docker/base/apt-packages.lock` |
| Python, GCC, CMake, Eigen | https://www.python.org/, https://gcc.gnu.org/, https://cmake.org/, https://eigen.tuxfamily.org/, `3.11.6`, `12.3.0`, `3.16.3-1ubuntu1.20.04.1`, `3.3.7-2` |
| jsoncons | https://github.com/danielaparker/jsoncons, `v1.5.0`, `95a220dff2d927f15e1fe0c7dac2821b7134e4c9` |
| tmux | https://github.com/tmux/tmux, `3.4`, `sha256:551ab8dea0bf505c0ad6b7bb35ef567cdde0ccb84357df142c254f35a23e19aa`, `docker/tmux/apt-build.lock` |
| Python packages | https://pypi.org/, `docker/base/pip-constraints.lock` |
| conda packages | https://conda.anaconda.org/conda-forge/, `docker/base/conda-amd64.explicit`, `docker/base/conda-amd64.sha256`, `279` |

## tmux

Ubuntu 20.04의 tmux는 3.0a입니다. 그러나 ITS3 launcher가 쓰는 libtmux `0.62.0`은 tmux 3.2a 이상만 지원하고, `display-popup`도 3.2 이상이 필요합니다. tmux 클라이언트는 버전이 같은 서버와만 작동하므로, 밖에서 세션을 읽는 컨테이너에도 이미지와 같은 버전의 tmux가 필요합니다. 그래서 RunControl 이미지와 setup 이미지는 별도의 빌드 단계에서 `docker/tmux/build.sh`로 릴리스 tarball에서 tmux `3.4`를 빌드합니다. 이 스크립트는 위의 sha256을 확인하고, Ubuntu의 컴파일러와 `docker/tmux/apt-build.lock`의 패키지로 빌드해 `/usr/local`에 설치합니다. 이미지에는 프로그램, 매뉴얼 페이지와 라이선스 파일만 복사되고 빌드용 패키지는 들어가지 않습니다. tmux는 ISC 라이선스이며, 빌드된 프로그램에는 BSD-3-Clause 파일(`compat/getopt.c`, `vis.c`, `unvis.c`)도 들어 있습니다. `/usr/local/share/doc/tmux/`에 `COPYING`과 이 파일들의 라이선스 고지를 담은 `LICENSE.compat`이 있습니다. 실행할 때 tmux는 Dockerfile에 고정된 Ubuntu의 `libevent-core-2.1-7` `2.1.11-stable-1`을 씁니다. 이전의 apt tmux처럼 `libtinfo`는 이미지의 라이브러리 경로에서 가져오며, 이 경로에서는 conda가 먼저 옵니다.

## rsync 엔드포인트 이미지

`scripts/build_session.sh --rsync`는 기본 이미지 위에 읽기 전용 rsync 엔드포인트 이미지를 추가로 빌드합니다([다른 컴퓨터에서 QA](qa-computer.md)). `docker/rsync/apt-packages.lock`의 Ubuntu 20.04 패키지를 설치합니다: OpenSSH `1:8.2p1-4ubuntu0.13`(BSD 라이선스)과 그 라이브러리, `rrsync`가 들어 있는 rsync `3.1.3-8ubuntu0.9`(GPL-3.0-or-later)입니다. 저작권 파일은 이미지의 `/usr/share/doc/<package>/copyright`에 있습니다. `docker/rsync/patch-rrsync.sh`가 엔드포인트용으로 `rrsync`를 고칩니다.

## nestDAQ 이미지

nestDAQ 이미지는 빌드할 때 내려받는 공개 소스로 만들며 이 저장소에는 그 사본이 없습니다. Redis `8.6.2`와 RedisTimeSeries `v8.6.0`은 작성자가 RSALv2, SSPLv1 또는 AGPLv3 중 선택할 수 있도록 제공합니다. `docker/nestdaq/versions.lock`에는 각 출처, 버전, 라이선스와 이미지 안의 라이선스 본문 위치가 있습니다. 빌드한 이미지를 전달하기 전에 이 라이선스를 읽어야 합니다.

| 출처 | 버전 | 라이선스 |
|---|---|---|
| nestDAQ | `eda728718362cc0ee169bea9b111ffc3fda7ca6b` | MIT |
| nestdaq-user-impl | `3dd6b69f9b3c37eaa6b97f11c11d0b659c5ab064` | MIT |
| SlowDash | `dd1138e91857d0065aba05b79d6510d6d6e9fa65` | MIT |
| hiredis | `1.3.0 ccad7ebaf99310957004661d1c5f82d2a33ebd10` | BSD-3-Clause |
| Redis | `8.6.2 a176d1225ef66b6bd963231d77d5819909782329` | RSALv2 or SSPLv1 or AGPLv3 |
| RedisTimeSeries | `v8.6.0 05fd355db748676861dc4c17d19c8c1ca74c0154` | RSALv2 or SSPLv1 or AGPLv3 |
| ZeroMQ | `4.3.5 622fc6dde99ee172ebaa9c8628d85a7a1995a21d` | MPL-2.0 |
| Boost | `1.85.0 ab7968a0bbcf574a7859240d1d8443f58ed6f6cf` | BSL-1.0 |
| FairLogger | `2.3.0 71aac1199aa884da9430cd25c57353405249f0ae` | LGPL-3.0 |
| FairMQ | `1.10.0 dcea48fcee9217992b0f304ab1691f9996ce60e3` | LGPL-3.0 |
| redis++ | `1.3.15 a63ac43bf192772910b52e27cd2b42a6098a0071` | Apache-2.0 |
