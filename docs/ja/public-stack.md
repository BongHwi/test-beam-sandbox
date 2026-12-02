[English](../public-stack.md) | [Korean](../ko/public-stack.md) | [Japanese](../ja/public-stack.md)

# 公開スタックとソースのバージョン

このシステムの応答は合成値であり、実機の測定値ではありません。[公式 Corryvreckan リポジトリ](https://gitlab.cern.ch/corryvreckan/corryvreckan)の master commit `22fca3e43ceec7ba6263a5cf179cd57d5fff42fe` からビルドします。

## ビルド

`scripts/build_session.sh` でビルドします。EUDAQ のインストール先は `/opt/eudaq`、ソースは `/opt/eudaq-src`、ビルド先は `/opt/eudaq-build`、Corryvreckan は `/opt/corry` です。固定依存関係は `docker/versions.lock` に記載しています。`tests/scripts/smoke_public_stack.sh` で公開スタックを確認します。

## 公開ソースと変更

EUDAQ は https://github.com/eudaq/eudaq の master commit `81fb3959badd4152d88528d3adee2113d01cd668` から取得します (LGPL-3.0)。これは v2.9.0 から 3 commit 後です。ITS3 producer と変換器を直接使います。Corryvreckan は上記の公式 master commit を使用します (MIT)。

`docker/base/corry-root-eigen.patch` は Eigen トラック不確かさベクトルの ROOT dictionary を追加します。11 行追加、0 行削除です。固定した EUDAQ commit には [eudaq#828](https://github.com/eudaq/eudaq/pull/828) が含まれます。この変更により、コマンドとイベントを受け渡すスレッドが起床するたびにキューを確認し直します。以前のバージョンでは、待機が終わる直前に届いたコマンドやイベントが次のものが届くまでキューに残っていました。そのため、STATUS 要求に 1 秒後の次の要求が来るまで応答しないことがありました。[eudaq#827](https://github.com/eudaq/eudaq/pull/827) も含まれ、ITS3 RunControl の画面を状態ロックの外で更新し、`--single_run` を追加します。`runcontrol/ITS3RunControl.patch` は観測と制御のフックを追加します。14 行追加、3 行削除です。`runcontrol/ITS3start.patch` はランチャーのオプション、統合、リスナー準備確認を追加します。126 行追加、10 行削除です。独立したフックの実装は `runcontrol/` にあります。ROOT、Ubuntu、conda、Python、jsoncons、tmux のソースバージョンと digest は `docker/versions.lock`、`docker/architectures.lock`、`docker/base/` のロックファイルと `docker/tmux/apt-build.lock` に記載しています。

## 固定依存関係

ビルドで固定する公開ソースとバージョンです。パッケージごとの固定値とチェックサムは表のロックファイルにあります。

| ソース | バージョンとロック |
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

Ubuntu 20.04 の tmux は 3.0a です。しかし ITS3 ランチャーが使う libtmux `0.62.0` は tmux 3.2a 以降にのみ対応しており、`display-popup` も 3.2 以降が必要です。tmux のクライアントは同じバージョンのサーバーとしか動作しないため、外からセッションを読むコンテナーにもイメージと同じバージョンの tmux が必要です。そのため RunControl イメージと setup イメージは、別のビルドステージで `docker/tmux/build.sh` により リリース tarball から tmux `3.4` をビルドします。このスクリプトは上記の sha256 を確認し、Ubuntu のコンパイラーと `docker/tmux/apt-build.lock` のパッケージでビルドして `/usr/local` にインストールします。イメージにはプログラム、マニュアルページ、ライセンスファイルだけがコピーされ、ビルド用のパッケージは入りません。tmux は ISC ライセンスで、ビルドしたプログラムには BSD-3-Clause のファイル（`compat/getopt.c`、`vis.c`、`unvis.c`）も含まれます。`/usr/local/share/doc/tmux/` に `COPYING` と、これらのファイルのライセンス表示を収めた `LICENSE.compat` があります。tmux は実行時に、Dockerfile で固定した Ubuntu の `libevent-core-2.1-7` `2.1.11-stable-1` を使います。以前の apt tmux と同じく、`libtinfo` は conda が先に来るイメージのライブラリパスから読み込みます。

## rsync エンドポイントのイメージ

`scripts/build_session.sh --rsync` はベースイメージの上に読み取り専用 rsync エンドポイントのイメージもビルドします（[別のコンピューターでの QA](qa-computer.md)）。`docker/rsync/apt-packages.lock` の Ubuntu 20.04 パッケージをインストールします: OpenSSH `1:8.2p1-4ubuntu0.13`（BSD ライセンス）とそのライブラリ、`rrsync` を含む rsync `3.1.3-8ubuntu0.9`（GPL-3.0-or-later）です。著作権ファイルはイメージの `/usr/share/doc/<package>/copyright` にあります。`docker/rsync/patch-rrsync.sh` がエンドポイント用に `rrsync` を変更します。

## nestDAQ イメージ

nestDAQ イメージはビルド時にダウンロードする公開ソースから作られ、このリポジトリにはそのコピーはありません。Redis `8.6.2` と RedisTimeSeries `v8.6.0` は作者によって RSALv2、SSPLv1、AGPLv3 からの選択で提供されています。`docker/nestdaq/versions.lock` には各ソース、バージョン、ライセンス、イメージ内のライセンス本文の場所が記載されています。ビルドしたイメージを渡す前にこれらのライセンスを読んでください。

| ソース | バージョン | ライセンス |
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
