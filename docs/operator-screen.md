[English](operator-screen.md) | [Korean](ko/operator-screen.md) | [Japanese](ja/operator-screen.md)

# Operator screen

The session starts with the beam off. Start with `scripts/start_session.sh`, or use `--no-attach` and later take over with `scripts/attach_session.sh`. The session keeps running after detaching.

![The RunControl window of the operator screen during a run.](images/runcontrol-screen.png)

## Windows and controls

The public launcher creates `rc` (RunControl), `rp` (reference-plane producers), `dp` (DUT producer), `sp` (support processes), `dc` (collector), `log` (log output) and `perf` (performance output). The `log` window runs the public EUDAQ log collector and shows the log lines of RunControl, the producers and the collector, including `RUN #NUMBER is started` at each run start; the same messages are written to `EUDAQLog*.log` in `/tmp/session-run`. The `perf` window runs `htop`. Use `Ctrl-b n` and `Ctrl-b p` to move between windows, `Ctrl-b 0` for RunControl, and `Ctrl-b d` to detach. The RunControl screen shows the connection and state of each process, the current configuration and event progress. The event count on a producer or collector line changes with each status reply, about once per second. Public EUDAQ sometimes answered a status request only when the next request arrived, so a count stayed unchanged for a few seconds and then jumped; `docker/base/eudaq-queue-wakeup.patch` fixes this ([public stack](public-stack.md)). To confirm that data is arriving, run the analysis described below again and compare the number of complete events.

`S` stops only this run and the next starts immediately; to finish, send `T` and then `Q`.

In RunControl, `S` stops the current run and proceeds to the next configuration, `R` repeats the current configuration, `T` terminates the sequence, and `Q` exits after termination. These are the public RunControl keys.

A key pressed at the moment the screen redraws a status line can freeze the public RunControl for good: the screen stops changing, the status file and the raw file are no longer written, `updated_monotonic_ns` in the status file stops increasing and requests to the control socket get no answer. Remove the session with `docker rm -f public-session` and start it again. The commands `scripts/session_control.sh public-session stop`, `repeat` and `terminate` do not go through the screen and are not affected. For practice, `rc-freeze` makes RunControl stop answering on demand; see [A RunControl that stops answering](#a-runcontrol-that-stops-answering).


For a nestDAQ session, attach to `NESTDAQ:runners`; its seven windows are `redis`, `webctl`, `slowdash`, `runners`, `sources`, `sink` and `dqm`. See [nestDAQ mode](nestdaq.md).

## Beam and analysis

In another terminal use `scripts/session_control.sh public-session on`, `off`, or `beam-status`. Each command shows the five latest changes with UTC timestamps and the path to the complete history inside the container. After an accepted `on` or `off` that changes the beam, the last line is that change. Add `--json` for the machine-readable response. The beam remains independent of run changes.

`scripts/session_control.sh public-session stop`, `repeat` and `terminate` send the RunControl requests `stop_next`, `repeat` and `terminate`, the same as `S`, `R` and `T` on the screen. Each prints the JSON response of RunControl and exits with 0 when the request was accepted and 1 otherwise, including when RunControl does not answer within 5 s. `--id ID` sets the id of the request, which the response and the status file `/tmp/session-run/status.json` repeat in `last_intent`; without it the id is `operator-stop`, `operator-repeat` or `operator-terminate`. An id has 1 to 64 letters, digits, `.`, `-` or `_`; any other id is not sent, and the command exits with 2. The same `--id ID` is also accepted for `on` and `off`.

Use `scripts/analyze_session.sh public-session` to analyze a snapshot of the current run. Repeat it to obtain a later snapshot, or add `--run NUMBER` for a closed run. Results are written to distinct directories inside the container. The command ends with the values the public analysis wrote to its log: the number of complete events in the snapshot, the last event progress line, the track line and the `Total efficiency of detector ...` line of each DUT. The temporary raw copy is removed after the analysis; `snapshot.json` and the results remain. `scripts/analyze_session.sh public-session --list` lists the run numbers of the raw files, oldest first; the `log` window also shows each run number when the run starts. Acquisition continues during analysis. See [session source and device loss](session-core.md) for source limits and recovery.

QA and alignment each print a line `Corryvreckan configuration: PATH (in the container)`. The first line of QA names its result directory in the container; `analysis/output/histograms.root` there holds the histograms. Copy it with `docker cp` and open it with ROOT, as after an analysis at a test beam. The alignment configuration files stay in `/tmp/session-run/alignment/corryvreckan/` and show the steps alignment ran; the snapshot they read is removed when alignment finishes. The build uses the [official Corryvreckan repository](https://gitlab.cern.ch/corryvreckan/corryvreckan) at master commit `22fca3e43ceec7ba6263a5cf179cd57d5fff42fe`.

## Settings for the next run

The public RunControl reads its configuration file again before every run. For a session started with `--setup`, `scripts/session_control.sh public-session set` changes one setting in that file for the next run; the current run keeps its settings. These items can be changed: `events` of `[run]`, `ithr` and `strobe_length` of an ALPIDE plane, and `threshold_dac`, `readout`, `window_length_ns`, `strobe_delay_ns` and `strobe_length_ns` of an msensor. Names and values are those of the setup file and are checked by the same rules; the other items stay as the session started.

```sh
# Set the threshold of the third reference plane for the next run.
scripts/session_control.sh public-session set alpide 2 ithr 60

# Show the settings of the current run and of the next run.
scripts/session_control.sh public-session settings
```

The change applies when RunControl configures the next run: when the current run reaches its events, or after `stop` (`S`) or `repeat` (`R`). Each run keeps the configuration it read as `run<number>.conf` beside its raw file, QA names the settings of the run that differ from the setup file, and each change is a line of `command-history.jsonl` in the session directory. At a test beam the operator edits the configuration file between runs in the same way.

The `[trigger]` items `trg`, `veto` and `count` can also be changed for the next run:

```sh
scripts/session_control.sh public-session set trigger count "1xx1 xxx1"
```

The nominal beam rate `[beam] rate_hz` can also be changed for the next run, with the same range as the setup file (`1` to `1000`; with rate spikes, `rate_hz` times `spike_factor` at most `1000`):

```sh
scripts/session_control.sh public-session set beam rate_hz 300
```

The beam rate is not a RunControl setting. The session source reads it when the next run starts and keeps the hidden part it adds to the setup rate (up to 20 Hz). It is not in `run<number>.conf`; `settings` shows it as `beam rate_hz`, and the session source writes a line of kind `beam_rate` with the nominal rate and the run of the source to `source.sock.session.log` when a run starts with a rate that differs from the setup rate. After the first change it also records the nominal rate of each run in `beam-runs.jsonl` in the session directory, so `settings` compares the rate of the current run with that of the next run and QA lists a changed rate in `settings_changed`. The other `[beam]` items stay as the session started. This command is for the EUDAQ mode.

## A start that fails

RunControl configures every producer before every run, so a device that fails during configure stops the next run from starting even when the previous run was fine, as when a readout link drops during configure. For practice, `fault` arms such a failure for the next configure of one msensor; the current run is not changed:

```sh
# The next configure of MSENSOR_0 fails with a message.
scripts/session_control.sh public-session fault MSENSOR_0 error --message "USB transfer error" --id practice-fault

# The next configure of MSENSOR_0 never answers.
scripts/session_control.sh public-session fault MSENSOR_0 hang

# Disarm before the next configure, or show what is armed and what was used.
scripts/session_control.sh public-session fault MSENSOR_0 cancel
scripts/session_control.sh public-session fault list
```

The fault applies when RunControl configures the next run: when the current run reaches its event count, or after `stop` (`S`) or `repeat` (`R`). Without `--message` the default message is `USB transfer error during configure`. Only one fault can be armed per producer; arming again replaces the existing one, and the next configure consumes it. ALPIDE planes and the trigger board are not supported.

After an `error`, the producer line shows `ERROR` with the message `Configuration Error`, which the public producer base sets for every configure failure; the given message appears as a line in the `log` window and in `EUDAQLog*.log`, followed by `MSENSOR_0 in ERROR state` from RunControl. RunControl shows `ERROR`, and `rc_state` in the status file is `ERROR`. The other producers are configured, but no run starts and no raw file is opened.

After a `hang`, the producer stops answering RunControl: its line keeps the state of the previous run and its counts stop. The other producers are configured, and RunControl waits for the producer without a time limit; `rc_state` stays `STOPPED`.

The public RunControl does not retry configure. After an `error` its run sequence has ended: no further run starts, and `stop`, `repeat` and `terminate` are rejected with `no applicable run`. After a `hang` RunControl keeps waiting: `end-producer` ends the producer but not the wait, and `stop`, `repeat` and `terminate` are rejected because the last run has stopped. In both cases save the output with `docker cp` and start a new session, as at a test beam when a device must be restarted. This behaviour follows from the public RunControl and producer source code; the `error` state was observed in a test of a producer that fails during configure, and the recovery steps have not been run end to end in the public images.

The command exits with 0 when the fault was armed or cancelled, 1 when it was not (RunControl `TERMINATED` or `ERROR`, nothing to cancel) and 2 for invalid arguments. Arming adds a line to `command-history.jsonl` with kind `fault`, the producer, the mode, the message of an `error` and the id (`operator-fault` without `--id`); `cancel` adds a line of kind `fault_cancel`. The configure that consumes a fault writes `/tmp/session-run/fault/PRODUCER.state.json` with `state` set to `consumed` and the time. The status file has no field that marks a fault as practice.

## A producer stops responding

When a producer stops responding while it stays connected, its event count on the RunControl screen stops while the other counts continue, and its state can stay `RUNNING`. The data collector waits for it.

At a test beam the operator ends such a producer in its window: the reference planes are in the `rp` window and the DUT producers in `dp`, and each pane is titled with its producer and shows its process number. Press Ctrl-C in that pane. A producer that does not react to Ctrl-C is ended with the command:

```sh
# End the stalled producer ALPIDE_plane_2: SIGTERM, then SIGKILL after 5 s.
scripts/session_control.sh public-session end-producer ALPIDE_plane_2
```

The command takes the producer names shown on the RunControl screen and records the operation in `command-history.jsonl`. RunControl then shows the producer as disconnected.

In one test, the remaining producers and collector continued; a `stop` request was accepted but did not finish. Restarting the ended producer in its pane reconnected it, but it stayed `UNINIT` and did not join another run. To use every device again, keep the output with `docker cp` and start a new session.

## A RunControl that stops answering

`rc-freeze` stops the RunControl process of the session for a given time, simulating a RunControl that no longer answers, while the producers, the collector, the session source and the beam are left unchanged. It gives, on demand, a state like the frozen state caused by the key press above:

```sh
# Freeze RunControl for 600 s; it continues by itself afterwards.
scripts/session_control.sh public-session rc-freeze 600 --id practice-rc-freeze

# Continue it early.
scripts/session_control.sh public-session rc-freeze cancel
```

The command sends `SIGSTOP` to the RunControl process, which the launcher starts through a shell without job control so that it stays the foreground job of the `rc` window while it is stopped; a timer in the container sends `SIGCONT` after `SECONDS`, and `cancel` sends it at once. `SECONDS` is above 0 and at most 1800, so a forgotten freeze ends by itself. The timer is started before the signal; if it ends early, the next `session_control.sh` command after `SECONDS` continues RunControl. Nothing else is signalled, and the producers are not told.

During the freeze the RunControl screen does not change, and `status.json` is no longer written: `seq` and `updated_monotonic_ns` stop, and the file stays valid JSON with the last `rc_state`, counts and messages, which are now old, not zero. A request to `stop`, `repeat` or `terminate` gets no answer; the command waits 5 s and then exits with 1 and the message `RunControl did not answer within 5 s`. The request has been sent and waits on the control socket; when RunControl continues it handles the waiting requests, in no fixed order, as if they had just arrived, so each of them may still take effect or be rejected then. The socket holds about 9 waiting requests; a further request is not sent, and the command exits with 1 and the message `RunControl is not taking connections`. The other commands that read the status file, such as `stall`, also see the old status.

The producers send their events directly to the collector, not through RunControl, so the collector keeps building events and the raw file of the run keeps growing during the freeze; unlike the key-press case, the run is not held. RunControl cannot end the run at its configured event count while it is frozen: after it continues, the counts jump to the current values, and RunControl stops the run at the next check, with more events than the configured event count. The session source waits for the collector progress only at the end of a run, so a freeze within a run does not hold it; a freeze while a run is ending holds the end of the run until RunControl continues. A freeze within a run, and a freeze across the end of a run, have not been run end to end in the public images.

The command exits with 0 when RunControl was frozen or continued, 1 when it was not (RunControl not running, already frozen, nothing to cancel) and 2 for invalid arguments. Before the signal, the command adds a line to `command-history.jsonl` with kind `rc_freeze`, the seconds, the process id `pid`, the `rc_state` of the status file and the id (`operator-rc-freeze` without `--id`); `cancel` adds a line of kind `rc_freeze_cancel` with the id of the freeze. The end of the freeze is recorded in `/tmp/session-run/rc-freeze/state.json` (`state`: `ended`, `reason`: `elapsed` or `cancelled`, and `resumed`).

Ending the RunControl process instead of freezing it is not offered: the producers and the collector of the public EUDAQ end when their connection to RunControl closes, so no device would remain.

## A timed stall within the run

A producer that does not answer the session source for 10 seconds is excluded from the run and cannot return to it ([session source and device loss](session-core.md)), so a stall that ends in the same run is only possible if the producer keeps answering. For practice with a temporary stall, `stall` makes one or more msensors or ALPIDE planes stop producing events for a given time while they stay connected and `RUNNING`, with the beam unchanged:

```sh
# MSENSOR_0 produces no events for 90 s of the current run, then continues in the same run.
scripts/session_control.sh public-session stall MSENSOR_0 90 --id practice-stall

# ALPIDE_plane_1 and ALPIDE_plane_4 produce no events for 30 s.
scripts/session_control.sh public-session stall ALPIDE_plane_1 ALPIDE_plane_4 30

# End the stall early.
scripts/session_control.sh public-session stall MSENSOR_0 cancel
```

`SECONDS` is a number above 0 and at most 120. Each named producer must be an msensor (`MSENSOR_N`) or an ALPIDE plane that is connected and `RUNNING` in an active run; the trigger board is not supported. Each named producer gets its own stall, and stalls and throttles of different producers run independently of each other. During the stall the data event count of that producer does not increase, and `run.events`, the smallest producer count, stops with it; the other producers keep counting at their usual rate. The device behind the stalled producer (the msensor device or the virtual ALPIDE board) keeps reading the session source and holds its events, so the source and the other devices are not held back. The held events are not discarded: they are sent in order after the stall, so the count then rises quickly, and the raw file of the run is closed as one run. A stop request, the end of the run or `cancel` ends the stall; a stall never carries over to the next run. The 120 s limit bounds the number of held events.

The collector waits for the stalled producer, as in any slow readout, so the queues of the other producers grow by the events produced during the stall. When the collector queues differ for 10 s or more, the collector line on the RunControl screen shows `Warning! Out of sync!` with the queue lengths, and the same text is the collector's `connections[].message` in `status.json`. An msensor also sets its EUDAQ status tag `stalled` to `1`, which neither `status.json` nor the RunControl screen shows. A stall near the limit, and a stall of an ALPIDE plane, have not been run end to end in the public images.

The command exits with 0 when every named producer started the stall, 1 when any of them did not (not running, already stalled, no answer within 5 s) and 2 for invalid arguments, including a producer named twice. Each started stall adds a line to `command-history.jsonl` with kind `stall`, the producer, the run, the seconds, the id (`operator-stall` without `--id`) and the producer's start time `started_monotonic_ns`; the end is not recorded there but in `/tmp/session-run/stall/PRODUCER.state.json` (`state` `ended` with `reason` `elapsed`, `cancelled` or `run_ended`). The virtual ALPIDE board does not know the EUDAQ run number, so the state of an ALPIDE plane has no `run`; the board clears its requests and state at the start of every run.

## A slow device during a run

`throttle` makes one or more msensors or ALPIDE planes deliver only a fraction of their events for a given time while they stay connected and `RUNNING`, with the beam unchanged, as when the bridge software of one readout system limits its rate. Unlike during a stall, the device keeps sending, only more slowly:

```sh
# MSENSOR_0 delivers about a third of its events for 150 s of the current run.
scripts/session_control.sh public-session throttle MSENSOR_0 --factor 0.33 150 --id practice-throttle

# ALPIDE_plane_2 and MSENSOR_0 deliver about half of their events for 60 s.
scripts/session_control.sh public-session throttle ALPIDE_plane_2 MSENSOR_0 --factor 0.5 60

# End the throttle early.
scripts/session_control.sh public-session throttle MSENSOR_0 cancel
```

`FACTOR` is above 0 and below 1. The producer sends the run time only `FACTOR` times as fast as the wall clock, so its data event count grows at about `FACTOR` times its usual rate while the other producers keep their rate. As during a stall, the device keeps reading the session source and holds what it has not sent, so only the named producers slow down. Producers named in one command share `FACTOR`; for different factors, send one command per producer. `run.events` is the smallest producer count and follows the slowest device. The held events are not discarded: they are sent in order after the throttle, so the count then rises quickly, and the run closes as one run at its event count. Events are not dropped, because the public collector builds each event from the next event of every producer without comparing trigger numbers; a missing event would shift every later event of that device.

The queues of the other producers in the collector grow during the throttle. When the collector queues differ for 10 s or more, the collector line on the RunControl screen shows `Warning! Out of sync!` with the queue lengths, as at a test beam when one system falls behind; the same text is the collector's `connections[].message` in `status.json`. An msensor also sets its EUDAQ status tag `throttled` to `1`, which neither `status.json` nor the RunControl screen shows.

The backlog, `SECONDS x (1 - FACTOR)`, is at most 120 s, the limit for a stall; `SECONDS` is at most 3600. With `FACTOR` set to 0.33 this allows up to 179 s. Each named producer must be an msensor (`MSENSOR_N`) or an ALPIDE plane that is connected and `RUNNING` in an active run; the trigger board is not supported. A stop request, the end of the run or `cancel` ends the throttle; a throttle never carries over to the next run. A stall during a throttle of the same producer takes precedence, and the throttle resumes afterwards from the point that producer's sending has reached; throttle requests, including `cancel`, are answered during a stall. A throttle near the limit, and a throttle of an ALPIDE plane, have not been run end to end in the public images.

The command exits with 0 when every named producer started the throttle, 1 when any of them did not (not running, already throttled, no answer within 5 s) and 2 for invalid arguments, including a producer named twice. Each started throttle adds a line to `command-history.jsonl` with kind `throttle`, the producer, the run, the seconds, the factor, the id (`operator-throttle` without `--id`) and `started_monotonic_ns`; the end is recorded in `/tmp/session-run/throttle/PRODUCER.state.json` (`state` `ended` with `reason` `elapsed`, `cancelled` or `run_ended`; without `run` for an ALPIDE plane, as for a stall).

## A device that keeps reporting errors

`error_flood` makes one msensor report the same error line again and again for a given time while it stays connected and `RUNNING` and keeps sending its events, with the beam unchanged. This mirrors a device library that keeps reporting read errors while its data still flows. Nothing but the text shows it: the counts keep rising and RunControl stays `RUNNING`.

```sh
# MSENSOR_0 reports an error line about every 2 s for 3600 s of the current run.
scripts/session_control.sh public-session error_flood MSENSOR_0 --message "I2C read error, retrying" --rate 0.5 3600 --id practice-flood

# Only warnings, for 600 s, with the default text "read error, retrying".
scripts/session_control.sh public-session error_flood MSENSOR_0 --level warn 600

# End it early.
scripts/session_control.sh public-session error_flood MSENSOR_0 cancel
```

Each repetition is a line of level `ERROR` (or `WARN` with `--level warn`) that begins with the producer name, in the `log` window and in `EUDAQLog*.log`. The text is also the status message of that producer: the RunControl screen shows it on the producer line, and `status.json` shows it in `connections[].message`, with `connected` true and `state` `RUNNING`. The message reaches RunControl with the next status update, so it can appear a few seconds after the command. The data event count of the producer, `run.events` and `rc_state` are not affected, and neither are the other producers. The public RunControl reacts only to a producer in the `ERROR` state, not to messages or log lines.

The status message stays after the flood ends by time or by `cancel`, as the last message of a real device does, until the public producer base replaces it at the end of the run with `Stopped`; the next run starts with `Started`. In a finite example, where the msensor reports `source_finished` as its status message when the source ends, the flood text takes its place for the rest of that run; `wait_session.sh ready` still sees the end of the source. A stop request or the end of the run ends the flood; it never carries over to the next run.

`SECONDS` is above 0 and at most 7200. `--rate` is the number of lines per second, from 0.1 to 10 (default 0.5). `--message` is 1 to 200 characters on one line (default `read error, retrying`). `--level` is `error` (default) or `warn`. The named producer must be an msensor (`MSENSOR_N`) that is connected and `RUNNING` in an active run; one producer per command. An error flood runs independently of a stall or throttle of the same producer. An hour-long flood has not been run end to end in the public images.

The command exits with 0 when the flood was started or cancelled, 1 when it was not (not running, already flooding, nothing to cancel, no answer within 5 s) and 2 for invalid arguments. Each started flood adds a line to `command-history.jsonl` with kind `error_flood`, the producer, the run, the seconds, the rate, the level, the message, the id (`operator-error-flood` without `--id`) and `started_monotonic_ns`; the end is recorded in `/tmp/session-run/error_flood/PRODUCER.state.json` (`state` `ended` with `reason` `elapsed`, `cancelled` or `run_ended`, and the number of `lines`).

## QA result files

Each QA writes `/tmp/session-run/qa/latest.json` (the last QA) in the session container and, when its `status` is `ok`, adds one line to `/tmp/session-run/qa/history.jsonl`. These items are kept:

- `format`: `1`, the version of these items. Within the same `format` the items below keep their names and meaning; items may be added. A change of meaning raises `format`.
- `status`: `ok` (the analysis finished), `not_aligned` (the setup has position offsets and the session has no alignment; QA stopped before the analysis) or `failed` (the analysis ended with an error).
- `started_utc`, `finished_utc`: start and end of the QA, ISO 8601 time in UTC.
- `id`: the result directory under `qa/` (`example-...` for the finite example).
- `run`: the raw file name of the analyzed run.
- `data_events`: the complete data events analyzed (for the finite example, the count of the last analysis progress line).
- `tracks`: the tracks reconstructed, or `null` when the analysis reported none.
- `efficiency`: one entry per DUT with `dut` (analysis name), `percent` (%), `plus` and `minus` (upper and lower error, %), `matched` and `total` (tracks with an associated hit and all tracks counted). Empty without a DUT.
- `tiles_off`: one text line per DUT with switched-off tiles, `Tiles off in NAME (not counted in its efficiency): T, T`, as QA prints it; empty when no tile is off.
- `tiles_off_ids`: the same tiles as an object mapping each DUT's analysis name (for example `MSENSOR_3`) to its switched-off tile numbers in ascending order, numbered as in the [msensor guide](msensor.md); `{}` when no tile is off. The tiles also appear in `analysis-geometry.conf` as a line `# tiles off: T, T` in the DUT's section, with the mask file `NAME-tiles-off.txt`.
- `alignment.id`: the alignment used; `alignment` is `null` without one.
- `session_id`: the id of the session that made the result, as in `session.json` ([automation](automation.md)); `null` in a session directory without `session.json`.
- `position_warning`: present only when QA finds that the devices seem to have moved since the alignment.

With `not_aligned`, `latest.json` has only `format`, `status`, `session_id`, `started_utc`, `finished_utc` and `alignment` (`null`) of these items. With `ok` and `failed` it has all of them, `position_warning` only when it applies; with `failed`, `tracks` can be `null` and `efficiency` empty. Each line of `history.jsonl` has `format`, `session_id`, `id`, `run`, `data_events`, `tracks`, `efficiency`, `started_utc` and `finished_utc`. Other items of the two files may change. The QA command prints the same lines as before, and the result page reads these files.

## Running Corryvreckan yourself

The QA configuration reads a snapshot of the run with complete events, which QA removes after the analysis. To repeat the analysis of a closed run (`scripts/analyze_session.sh public-session --run NUMBER`) with Corryvreckan directly, make the snapshot again and run `corry` with that configuration in a new directory. Replace `NUMBER` with the run number and `RESULT` with the result directory that QA printed:

```sh
# Make the snapshot of the closed run again at the path the configuration reads.
docker exec public-session python -m session_setup.snapshot /tmp/session-run/runNUMBER.raw RESULT/snapshot.raw

# Run Corryvreckan with the configuration of that QA in a new directory.
docker exec public-session mkdir -p /tmp/corry-again
docker exec -w /tmp/corry-again public-session corry -c RESULT/analysis/corry.conf
```

`corry` prints the same track and efficiency lines as the QA of that run.
