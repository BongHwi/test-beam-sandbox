[English](public-stack.md) | [Korean](ko/public-stack.md) | [Japanese](ja/public-stack.md)

# Public stack and source versions

This system produces synthetic responses, not measurements from real equipment. The build uses the [official Corryvreckan repository](https://gitlab.cern.ch/corryvreckan/corryvreckan) at master commit `22fca3e43ceec7ba6263a5cf179cd57d5fff42fe`.

## Build

Build using `scripts/build_session.sh`. EUDAQ is installed in `/opt/eudaq`, with source in `/opt/eudaq-src` and build files in `/opt/eudaq-build`; Corryvreckan is in `/opt/corry`. `docker/versions.lock` records the pinned dependencies. `tests/scripts/smoke_public_stack.sh` exercises the public stack.

## Public sources and changes

EUDAQ is obtained from https://github.com/eudaq/eudaq at master commit `81fb3959badd4152d88528d3adee2113d01cd668` (LGPL-3.0), three commits after v2.9.0. Its ITS3 producer and converters are used directly. Corryvreckan uses the official master commit stated above (MIT).

`docker/base/corry-root-eigen.patch` adds ROOT dictionaries for the Eigen track uncertainty vector: 11 lines added, 0 deleted. The pinned EUDAQ commit includes [eudaq#828](https://github.com/eudaq/eudaq/pull/828), which makes the threads that pass on commands and events check their queue after every wake-up. In earlier versions, a command or event that arrived close to the end of a wait stayed in the queue until the next one arrived, so a STATUS request could be answered only at the next request, one second later. It also includes [eudaq#827](https://github.com/eudaq/eudaq/pull/827), which updates the ITS3 RunControl screen outside the status lock and adds `--single_run`. `runcontrol/ITS3RunControl.patch` adds observation and control hooks: 14 added, 3 deleted. `runcontrol/ITS3start.patch` adds launcher options, integration and listener readiness checks: 126 added, 10 deleted. The separately maintained hook implementation is in `runcontrol/`. ROOT, Ubuntu, conda, Python, jsoncons and tmux source versions and digests are listed in `docker/versions.lock`, `docker/architectures.lock`, `docker/base/` lock files and `docker/tmux/apt-build.lock`.

## Dependency pins

The following public sources and versions are fixed by the build. Package-level pins and checksums are in the linked lock files.

| Source | Version and lock |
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

Ubuntu 20.04 ships tmux 3.0a, but libtmux `0.62.0`, which the ITS3 launcher uses, supports only tmux 3.2a or later, and `display-popup` also needs 3.2 or later. A tmux client works only with a server of the same version, so a container that reads the session from outside needs the same tmux version as the image. The RunControl and setup images therefore build tmux `3.4` from the release tarball in a separate build stage with `docker/tmux/build.sh`: the script checks the sha256 above, builds with Ubuntu's compiler and the packages in `docker/tmux/apt-build.lock`, and installs into `/usr/local`. Only the program, its manual page and its license files are copied into the image; the build packages are not. tmux is under the ISC license, and the built program also contains BSD-3-Clause files (`compat/getopt.c`, `vis.c`, `unvis.c`); `/usr/local/share/doc/tmux/` holds `COPYING` and `LICENSE.compat`, which contains the license notices of these files. At run time tmux uses Ubuntu's `libevent-core-2.1-7` `2.1.11-stable-1`, pinned in the Dockerfiles; like the previous apt tmux, it takes `libtinfo` from the image's library path, where conda comes first.

## rsync endpoint image

`scripts/build_session.sh --rsync` builds the read-only rsync endpoint image ([QA on another computer](qa-computer.md)) on top of the base image. It installs the Ubuntu 20.04 packages listed in `docker/rsync/apt-packages.lock`: OpenSSH `1:8.2p1-4ubuntu0.13` (BSD licenses) with its libraries, and rsync `3.1.3-8ubuntu0.9` (GPL-3.0-or-later), which includes `rrsync`. Their copyright files are at `/usr/share/doc/<package>/copyright` in the image. `docker/rsync/patch-rrsync.sh` changes `rrsync` for the endpoint.

## nestDAQ image

The nestDAQ image is built from public sources that the build downloads; this repository contains no copy of them. Redis `8.6.2` and RedisTimeSeries `v8.6.0` are offered by their authors under a choice of RSALv2, SSPLv1 or AGPLv3. `docker/nestdaq/versions.lock` lists every source, its version, its license and where the license text is in the image. Read these licenses before you pass a built image on.

| Source | Version | License |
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
