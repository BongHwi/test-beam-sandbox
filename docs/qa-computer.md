[English](qa-computer.md) | [Korean](ko/qa-computer.md) | [Japanese](ja/qa-computer.md)

# QA on another computer

At a test beam the DAQ computer writes the raw files, and a separate QA computer analyzes rsync copies of them; the DAQ computer is only read from. The sandbox can be split the same way: the session runs on one computer, and alignment and QA run on a copy of its session directory on another. Both computers need Docker; the QA computer needs the full image (`scripts/build_session.sh`, not `--acquisition-only`).

## Export the session directory

Without `--export`, the session directory `/tmp/session-run` exists only inside the session container. `--export` places it in a Docker volume or in a host directory instead:

```bash
# A named volume (recommended on macOS).
scripts/start_session.sh --setup configs/setups/default.ini --name public-session --export public-session-data
# A host directory: any value with a slash.
scripts/start_session.sh --setup configs/setups/default.ini --name public-session --export ./session-data
```

The volume or directory must be new or empty; a new session needs a new one. The session container still runs without a network, and the session behaves the same as without `--export`. On Linux the files in a host directory belong to the container's user, root. Removing the container keeps the volume; remove it with `docker volume rm public-session-data`.

The directory holds, among other files, `run<N>.raw`, `run<N>.conf`, `a.conf`, `status.json`, `setup.json`, `session.json`, `analysis-geometry.conf` with the mask files of switched-off tiles (`<NAME>-tiles-off.txt`), `beam-runs.jsonl`, `session-mode`, `command-history.jsonl`, `alignment/` and `qa/`. Sockets (`control.sock`, `source.sock` and, in the nestDAQ mode, `nestdaq/*.ctl`) are used only inside the container; leave them out of a copy (`--exclude '*.sock' --exclude '*.ctl'` below).

Another container on the DAQ computer can mount the session directory read-only, using the volume or directory (`-v public-session-data:/session:ro`) or through the session container (`--volumes-from public-session:ro`, mounted at `/tmp/session-run`).

## Read-only rsync endpoint

The endpoint is a separate container with sshd, the session directory mounted read-only, and one account, `session`, whose keys can only run `rrsync -ro`: copying from the session directory works; paths outside it, writing, a shell and forwarding are refused. `rrsync` of rsync 3.1.3 is changed for this: it accepts `--dirs` of the macOS rsync client, refuses `--files-from`, and checks every path after wildcard expansion (`docker/rsync/patch-rrsync.sh`). Build its image once and start it for a session started with `--export`:

```bash
scripts/build_session.sh --rsync
scripts/serve_session.sh public-session --key ~/.ssh/qa_computer.pub [--port 2222] [--address 0.0.0.0]
```

`--key` is a file with one or more public keys of the QA computer, one plain key per line without options. The command prints the host key fingerprint to compare on the first connection; the host key is kept in the volume `session-rsync-host-keys`, so it stays the same for later sessions. On the QA computer:

```bash
rsync -a --delete --exclude '*.sock' --exclude '*.ctl' -e 'ssh -p 2222' session@DAQ_HOST: ./session-copy/
```

Repeat the command to bring the copy up to date. A raw file that is still being written is copied as far as it has been written; QA and alignment use only its complete events. Stop the endpoint with `scripts/serve_session.sh public-session --stop`; the endpoint container publishes the port, while the session container itself stays without a network.

## Alignment and QA on the copy

```bash
scripts/align_session.sh --session-dir ./session-copy [--out ./session-copy-qa] [--run NUMBER] [--save alignment.json]
scripts/analyze_session.sh --session-dir ./session-copy [--out ./session-copy-qa] [--run NUMBER | --list] [--alignment alignment.json]
```

Each command starts a container from the full image without a network, mounts the copy read-only, and writes `alignment/` and `qa/` to the output directory, by default the copy's path with `-qa` added (`./NAME-qa` for a volume); the results belong to the user who runs the command. The copy itself is never changed, so `rsync --delete` does not remove the results. `--session-dir` also takes a volume name. QA uses an alignment in the output directory first and falls back to the one in the session directory; an alignment that does not match the devices is skipped with a message. On a copy, alignment does not wait for more events; it uses the run as copied. The result page (`--page`) needs a session container. Inside a container the modules take the same options: `python -m session_setup.analyze --session-dir DIR --out DIR` and `python -m session_setup.align --session-dir DIR --out DIR`.

QA reads `analysis-geometry.conf` and its mask files, `setup.json`, the raw file and its `run<N>.conf`, `beam-runs.jsonl` (the beam rate of each run, for the changed settings), `session-mode`, `session.json` and `alignment/alignment.json` when there is one. Alignment reads the same files and `status.json`. `a.conf` is the configuration of the next run and is not read.

## Reusing an alignment

Alignment takes about 10 ms per event. A later session using the same setup can reuse it: the hidden position offsets follow from `offset_draw` and each device's own mounting, so they are the same in every session of the setup. Save the alignment with `--save FILE` and give it to `scripts/start_session.sh --alignment FILE` or to `scripts/analyze_session.sh --session-dir DIR --alignment FILE`. It is used only when the devices are the same ([alignment](alignment.md)); keep `offset_draw` unchanged as well, because changing it moves the devices without changing the device list.

## Session id and switched-off tiles

`session.json` holds the session id, which QA results and alignments repeat as `session_id` ([automated example](automation.md)). QA results name the switched-off tiles in `tiles_off` and `tiles_off_ids` ([operator screen guide](operator-screen.md)).
