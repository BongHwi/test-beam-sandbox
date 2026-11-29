# SPDX-License-Identifier: LGPL-3.0-or-later
"""Operate beam or RunControl through the existing public sockets."""
import argparse
import configparser
import os
import signal
import time
from collections import deque
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import socket
import sys

root=Path('/tmp/session-run')
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('action',choices=('status','on','off','beam-status','stop','repeat','terminate','set','settings','end-producer','stall','throttle','error_flood','fault','rc-freeze'))
parser.add_argument('rest',nargs='*')
parser.add_argument('--json',action='store_true',help='emit the existing machine-readable beam response')
parser.add_argument('--message',help='message of an error fault or an error flood (at most 200 characters)')
parser.add_argument('--rate',type=float,help='lines per second of an error flood')
parser.add_argument('--level',choices=('error','warn'),help='log level of an error flood (default error)')
parser.add_argument('--factor',type=float,help='rate factor of a throttle, above 0 and below 1')
parser.add_argument('--id',help='id of an on, off, stop, repeat or terminate request (letters, digits, ., -, _; at most 64)')
args=parser.parse_intermixed_args();action=args.action
if (root/'daq-mode').is_file() and (root/'daq-mode').read_text().strip() == 'nestdaq' and action not in ('on','off','beam-status'):
    print('error: this command is for the EUDAQ mode; in the nestDAQ mode use: scripts/session_control.sh NAME nestdaq start|stop|status [--json]',file=sys.stderr);raise SystemExit(2)
# A freeze whose timer died ends at the next command once its time is over.
if (root/'rc-freeze'/'state.json').is_file():
    from session_setup import rc_freeze as _rc_freeze
    try:_rc_freeze.expire(root)
    except OSError:pass
# Run requests of the RunControl control socket, with the id each one carries by default.
RUN_INTENTS={'stop':('stop_next','operator-stop'),'repeat':('repeat','operator-repeat'),'terminate':('terminate','operator-terminate')}
if args.id is not None and action not in (*RUN_INTENTS, 'on', 'off', 'set', 'end-producer', 'stall', 'throttle', 'error_flood', 'fault', 'rc-freeze'):
    print('--id applies only to on, off, stop, repeat, terminate, set, end-producer, stall, throttle, error_flood, fault and rc-freeze',file=sys.stderr);raise SystemExit(2)
if args.message is not None and action not in ('fault','error_flood'):
    print('--message applies only to fault and error_flood',file=sys.stderr);raise SystemExit(2)
if (args.rate is not None or args.level is not None) and action != 'error_flood':
    print('--rate and --level apply only to error_flood',file=sys.stderr);raise SystemExit(2)
if args.factor is not None and action != 'throttle':
    print('--factor applies only to throttle',file=sys.stderr);raise SystemExit(2)
if args.id is not None and not re.fullmatch(r'[A-Za-z0-9._-]{1,64}',args.id):
    print('request not sent: --id must be 1 to 64 letters, digits, ., - or _',file=sys.stderr);raise SystemExit(2)
if action in ('set','settings'):
    from session_setup import run_settings
    try:
        if action == 'settings':
            if args.rest or args.id is not None: parser.error('invalid settings arguments')
            data=run_settings.settings(root)
            print(json.dumps(data,separators=(',',':')) if args.json else run_settings.render_settings(data))
        else:
            if args.json: parser.error('--json does not apply to set')
            parts=args.rest
            if len(parts)==3 and parts[0] in ('run','trigger','beam'): section,item,value=parts
            elif len(parts)==4 and parts[0] in ('alpide','msensor'):
                section=' '.join(parts[:2]);item,value=parts[2:]
            else: parser.error('invalid set arguments')
            print(run_settings.set_value(root,section,item,value,args.id or 'operator-set'))
    except ValueError as exc:
        print(str(exc),file=sys.stderr);raise SystemExit(2)
    except RuntimeError as exc:
        print(str(exc),file=sys.stderr);raise SystemExit(1)
    raise SystemExit(0)
if action=='end-producer':
    if args.json or len(args.rest)!=1: parser.error('invalid end-producer arguments')
    from session_setup.command_history import append
    producer=args.rest[0]
    cfg=configparser.ConfigParser(interpolation=None);cfg.read(root/'init.ini')
    names=[x.strip() for key in ('dataproducers','moreproducers') for x in cfg.get('RunControl',key,fallback='').split(',') if x.strip()]
    if producer not in names:
        print(f"unknown producer: {producer}; producers of this session: "+', '.join(names),file=sys.stderr);raise SystemExit(2)
    targets=[]
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit() or int(proc.name) in (os.getpid(), os.getppid()):continue
        try:
            cmd=(proc/'cmdline').read_bytes().decode(errors='replace').split('\0')
            if any(cmd[i]=='--name' and cmd[i+1]==producer for i in range(len(cmd)-1)):
                targets.append(int(proc.name))
        except (OSError,ProcessLookupError):pass
    if not targets:
        print(producer+' is not running');raise SystemExit(1)
    def alive(pid):
        try:
            stat=Path(f'/proc/{pid}/stat').read_text();return stat.rsplit(')',1)[1].strip().split()[0]!='Z'
        except (OSError,IndexError):return False
    result=0
    for pid in sorted(targets):
        try:os.kill(pid,signal.SIGTERM)
        except ProcessLookupError:continue
        deadline=time.monotonic()+5
        while alive(pid) and time.monotonic()<deadline:time.sleep(.1)
        used='SIGTERM'
        if alive(pid):
            used='SIGKILL'
            try:os.kill(pid,signal.SIGKILL)
            except ProcessLookupError:pass
            deadline=time.monotonic()+2
            while alive(pid) and time.monotonic()<deadline:time.sleep(.1)
        ended=not alive(pid)
        if not ended:
            print(f'{producer} (process {pid}) is still running after SIGKILL.');result=1
        elif used=='SIGKILL':print(f'{producer} (process {pid}) did not end within 5 s after SIGTERM; ended it with SIGKILL.')
        else:print(f'Ended {producer} (process {pid}) with SIGTERM.')
        append(root,'end_producer',args.id or 'operator-end-producer',producer=producer,pid=pid,signal=used,ended=ended)
    print('RunControl shows it as disconnected. Next steps: "A producer stops responding" in docs/operator-screen.md.')
    raise SystemExit(result)
def running_paced(producers):
    """The run number when every producer is an msensor or ALPIDE plane connected and RUNNING in a running run; exits otherwise."""
    cfg=configparser.ConfigParser(interpolation=None);cfg.read(root/'init.ini')
    names=[x.strip() for key in ('dataproducers','moreproducers') for x in cfg.get('RunControl',key,fallback='').split(',') if x.strip()]
    # msensors and ALPIDE planes (a producer reading a board by serial); not the trigger board.
    paced=[n for n in names if n.startswith('MSENSOR_') or cfg.has_option('Producer.'+n,'serial')]
    if len(set(producers))!=len(producers):
        print('request not sent: a producer is named twice',file=sys.stderr);raise SystemExit(2)
    for producer in producers:
        if producer not in paced:
            print(f"unknown or unsupported producer: {producer}; msensor and ALPIDE producers of this session: "+(', '.join(paced) or 'none'),file=sys.stderr);raise SystemExit(2)
    try:status=json.loads((root/'status.json').read_text())
    except (OSError,ValueError):print('RunControl status is not available',file=sys.stderr);raise SystemExit(1)
    for producer in producers:
        entry=next((c for c in status.get('connections',[]) if c['name']==producer),None)
        if status.get('rc_state')!='RUNNING' or entry is None or not entry['connected'] or entry['state']!='RUNNING':
            print(f'request not sent: {producer} must be connected and RUNNING in a running run',file=sys.stderr);raise SystemExit(1)
    return status['run']['number']
def previous_state(folder,producer,run):
    try:previous=json.loads((folder/(producer+'.state.json')).read_text())
    except (OSError,ValueError):return {}
    # A board does not know the run number and records none; it clears its state at each run.
    return previous if previous.get('run') in (run,None) else {}
def pace_request(kind,folder,submit,producers,seconds,run,extra,started_text):
    """Send one stall or throttle request to each producer; exit 0 only if all of them took it."""
    from session_setup.command_history import append
    done={'stall':'stalled','throttle':'throttled'}[kind]
    for producer in producers:
        previous=previous_state(folder,producer,run)
        if seconds>0 and previous.get('state')=='active':
            print(f'request not sent: {producer} is already {done} (id {previous.get("id")}); cancel it first',file=sys.stderr);raise SystemExit(1)
    ident=args.id or (f'operator-{kind}' if seconds>0 else f'operator-{kind}-cancel')
    result=0
    for producer in producers:
        answer=submit(producer,ident)
        label=kind.capitalize()
        if answer is None:
            print(f'{producer} did not answer within 5 s; no {kind} started. The producer may be an older build or not running.',file=sys.stderr);result=1;continue
        if seconds==0:
            if answer.get('state')=='ended':print(f'{label} of {producer} cancelled')
            else:print(f'Nothing to cancel for {producer}: {answer.get("reason","no "+kind+" in progress")}');result=1
            continue
        if answer.get('state')!='active':
            print(f'{label} of {producer} not started: {answer.get("reason","rejected")}',file=sys.stderr);result=1;continue
        append(root,kind,ident,producer=producer,run=run,seconds=seconds,**extra,started_monotonic_ns=answer.get('started_monotonic_ns'))
        print(started_text(producer))
    raise SystemExit(result)
if action=='stall':
    from msensor import stall as stall_mod
    if args.json or len(args.rest)<2: parser.error('usage: stall PRODUCER [PRODUCER ...] SECONDS|cancel')
    *producers,length=args.rest
    try:seconds=0.0 if length=='cancel' else float(length)
    except ValueError:seconds=-1.0
    if not 0<=seconds<=stall_mod.MAX_SECONDS or (seconds==0 and length!='cancel'):
        print(f'request not sent: SECONDS must be above 0 and at most {stall_mod.MAX_SECONDS}, or "cancel"',file=sys.stderr);raise SystemExit(2)
    run=running_paced(producers)
    pace_request('stall',stall_mod.directory(root),lambda producer,ident:stall_mod.submit(root,producer,seconds,run,ident),
                 producers,seconds,run,{},
                 lambda producer:f'{producer} stalled for {length} s in run {run}; it keeps answering and continues in the same run.')
if action=='throttle':
    from msensor import throttle as throttle_mod
    usage='usage: throttle PRODUCER [PRODUCER ...] --factor FACTOR SECONDS | throttle PRODUCER [PRODUCER ...] cancel'
    if args.json or len(args.rest)<2: parser.error(usage)
    *producers,length=args.rest
    if length=='cancel':
        if args.factor is not None: parser.error(usage)
        seconds=0.0;factor=None
    else:
        try:seconds=float(length)
        except ValueError:parser.error(usage)
        if args.factor is None: parser.error(usage)
        factor=args.factor
        reason=throttle_mod.check(seconds,factor)
        if reason: print('request not sent: '+reason,file=sys.stderr);raise SystemExit(2)
    run=running_paced(producers)
    pace_request('throttle',throttle_mod.directory(root),lambda producer,ident:throttle_mod.submit(root,producer,seconds,factor,run,ident),
                 producers,seconds,run,{'factor':factor},
                 lambda producer:f'{producer} throttled to {factor:g} of its rate for {length} s in run {run}; it stays RUNNING and sends the rest after the throttle.')
if action=='rc-freeze':
    from session_setup import rc_freeze
    from session_setup.command_history import append
    usage='usage: rc-freeze SECONDS | rc-freeze cancel'
    if args.json or len(args.rest)!=1: parser.error(usage)
    length=args.rest[0]
    if length=='cancel':
        if args.id is not None: parser.error(usage)
        record=rc_freeze.end(root,'cancelled')
        if record is None:print('Nothing to cancel: RunControl is not frozen by rc-freeze');raise SystemExit(1)
        append(root,'rc_freeze_cancel',record['id'],pid=record['pid'],resumed=record['resumed'])
        if record['resumed']:print(f"RunControl (process {record['pid']}) continued (freeze id {record['id']}). Its status file is updated again with the next status change.")
        else:print(f"Freeze {record['id']} cleared; RunControl (process {record['pid']}) no longer exists, so nothing was continued.")
        raise SystemExit(0)
    try:seconds=float(length)
    except ValueError:parser.error(usage)
    if not 0<seconds<=rc_freeze.MAX_SECONDS:
        print(f'request not sent: SECONDS must be above 0 and at most {rc_freeze.MAX_SECONDS}, or "cancel"',file=sys.stderr);raise SystemExit(2)
    ident=args.id or 'operator-rc-freeze'
    try:state=json.loads((root/'status.json').read_text()).get('rc_state')
    except (OSError,ValueError):state=None
    record,reason=rc_freeze.freeze(root,seconds,ident,lambda r:append(root,'rc_freeze',ident,seconds=seconds,pid=r['pid'],rc_state=state))
    if record is None:print('request not sent: '+reason,file=sys.stderr);raise SystemExit(1)
    print(f'RunControl (process {record["pid"]}) frozen for {length} s; it continues by itself afterwards, or with: rc-freeze cancel.')
    print('Nothing else is signalled: producers, collector, session source and beam keep running. See "A RunControl that stops answering" in docs/operator-screen.md.')
if action=='error_flood':
    from msensor import flood as flood_mod
    from session_setup.command_history import append
    usage='usage: error_flood PRODUCER [--message TEXT] [--rate N] [--level error|warn] SECONDS | error_flood PRODUCER cancel'
    if args.json or len(args.rest)!=2: parser.error(usage)
    producer,length=args.rest
    if length=='cancel':
        if args.message is not None or args.rate is not None or args.level is not None: parser.error(usage)
        seconds=0.0;rate=level=message=None
    else:
        try:seconds=float(length)
        except ValueError:parser.error(usage)
        rate=flood_mod.DEFAULT_RATE if args.rate is None else args.rate
        level=args.level or 'error'
        message=flood_mod.DEFAULT_MESSAGE if args.message is None else args.message
        reason=flood_mod.check(seconds,rate,level,message)
        if reason: print('request not sent: '+reason,file=sys.stderr);raise SystemExit(2)
    cfg=configparser.ConfigParser(interpolation=None);cfg.read(root/'init.ini')
    msensors=[x.strip() for key in ('dataproducers','moreproducers') for x in cfg.get('RunControl',key,fallback='').split(',') if x.strip().startswith('MSENSOR_')]
    if producer not in msensors:
        print(f"unknown or unsupported producer: {producer}; msensor producers of this session: "+(', '.join(msensors) or 'none'),file=sys.stderr);raise SystemExit(2)
    run=running_paced([producer])
    folder=flood_mod.directory(root)
    previous=previous_state(folder,producer,run)
    if seconds>0 and previous.get('state')=='active':
        print(f'request not sent: {producer} is already reporting errors (id {previous.get("id")}); cancel it first',file=sys.stderr);raise SystemExit(1)
    ident=args.id or ('operator-error-flood' if seconds>0 else 'operator-error-flood-cancel')
    answer=flood_mod.submit(root,producer,seconds,rate,level,message,run,ident)
    if answer is None:
        print(f'{producer} did not answer within 5 s; no error flood started. The producer may be an older build or not running.',file=sys.stderr);raise SystemExit(1)
    if seconds==0:
        if answer.get('state')=='ended':
            print(f'Error flood of {producer} cancelled after {answer.get("lines",0)} lines; its status message stays until the end of the run.');raise SystemExit(0)
        print(f'Nothing to cancel for {producer}: {answer.get("reason","no error flood in progress")}');raise SystemExit(1)
    if answer.get('state')!='active':
        print(f'Error flood of {producer} not started: {answer.get("reason","rejected")}',file=sys.stderr);raise SystemExit(1)
    append(root,'error_flood',ident,producer=producer,run=run,seconds=seconds,rate=rate,level=level,message=message,started_monotonic_ns=answer.get('started_monotonic_ns'))
    kind='an error' if level=='error' else 'a warning'
    print(f'{producer} reports "{message}" as {kind} line {rate:g} times per second for {length} s in run {run}; it stays RUNNING and keeps sending its events.')
    raise SystemExit(0)
if action=='fault':
    from msensor import fault as fault_mod
    from session_setup.command_history import append
    usage='usage: fault PRODUCER error [--message TEXT] | fault PRODUCER hang | fault PRODUCER cancel | fault list'
    if args.json: parser.error(usage)
    if args.rest==['list']:
        if args.id is not None or args.message is not None: parser.error(usage)
        rows=fault_mod.listing(root)
        armed=[r for r in rows if 'state' not in r];used=[r for r in rows if r.get('state')=='consumed']
        print('Armed for the next configure:'+('' if armed else ' none'))
        for r in armed:print(f"  {r['producer']} {r['mode']}"+(f" \"{r['message']}\"" if r.get('message') else '')+f" (id {r['id']}, armed {r['armed_utc']})")
        print('Last consumed:'+('' if used else ' none'))
        for r in used:print(f"  {r['producer']} {r['mode']} (id {r['id']}, at configure {r['consumed_utc']})")
        raise SystemExit(0)
    if len(args.rest)!=2 or args.rest[1] not in ('error','hang','cancel'): parser.error(usage)
    producer,mode=args.rest
    if args.message is not None and (mode!='error' or not args.message.strip() or len(args.message)>200 or re.search(r'[\r\n]',args.message)):
        print('request not sent: --message applies to error and is 1 to 200 characters on one line',file=sys.stderr);raise SystemExit(2)
    cfg=configparser.ConfigParser(interpolation=None);cfg.read(root/'init.ini')
    names=[x.strip() for key in ('dataproducers','moreproducers') for x in cfg.get('RunControl',key,fallback='').split(',') if x.strip()]
    msensors=[n for n in names if n.startswith('MSENSOR_')]
    if producer not in msensors:
        print(f"unknown or unsupported producer: {producer}; msensor producers of this session: "+(', '.join(msensors) or 'none'),file=sys.stderr);raise SystemExit(2)
    if mode=='cancel':
        if args.id is not None: parser.error(usage)
        record=fault_mod.cancel(root,producer)
        if record is None:print(f'Nothing to cancel: no fault is armed for {producer}');raise SystemExit(1)
        append(root,'fault_cancel',record['id'],producer=producer,mode=record['mode'])
        print(f"Fault {record['mode']} of {producer} cancelled (id {record['id']})");raise SystemExit(0)
    try:state=json.loads((root/'status.json').read_text()).get('rc_state')
    except (OSError,ValueError):state=None
    if state in ('TERMINATED','ERROR'):
        print(f'request not sent: RunControl is {state}; no further configure will happen',file=sys.stderr);raise SystemExit(1)
    ident=args.id or 'operator-fault'
    record=fault_mod.arm(root,producer,mode,ident,args.message)
    append(root,'fault',ident,producer=producer,mode=mode,**({'message':record['message']} if mode=='error' else {}))
    effect=('fails with the message: '+record['message']) if mode=='error' else 'does not answer'
    print(f'Armed: the next configure of {producer} {effect}. The current run is not changed; the fault applies when RunControl configures the next run.')
    print('With the public RunControl a failed or unanswered configure ends the run sequence of the session; see "A start that fails" in docs/operator-screen.md.')
    raise SystemExit(0)
if action=='status':
    print((root/'status.json').read_text());raise SystemExit(0)
if action in ('on','off','beam-status'):
    from session_core.beamctl import main
    sys.argv=['beamctl','--socket',str(root/'source.sock'),'status' if action=='beam-status' else action]
    if action in ('on','off'):sys.argv.extend(['--id',args.id if args.id is not None else 'operator-'+action])
    if args.json:raise SystemExit(main())
    captured=io.StringIO()
    with redirect_stdout(captured):code=main()
    response=json.loads(captured.getvalue())
    if not response.get('accepted'):
        print('Beam request rejected: '+str(response.get('reason','unknown reason')))
        raise SystemExit(code)
    status=response['status'];print('Beam: '+('on' if status['beam_on'] else 'off'))
    log=root/'source.sock.beam.log';recent=deque(maxlen=5);previous=0
    # A change made by this command is reported from its own accepted reply,
    # so it is always the last line even if the history read misses it.
    changed=action in ('on','off') and status.get('origin')=='command' and status.get('last_changed_utc')==status.get('actual_utc')
    if log.exists():
        with log.open(encoding='utf-8') as stream:
            for line in stream:
                try:record=json.loads(line)
                except ValueError:continue
                seq=record.get('seq',0)
                if seq>previous and (not changed or seq<status['seq']):
                    recent.append(record)
                previous=max(previous,seq)
    if changed:recent.append(status)
    print('Recent beam changes (UTC):')
    if not recent:print('  none')
    for row in recent:print('  '+row['actual_utc']+'  '+('on' if row['beam_on'] else 'off'))
    print('Full beam history: '+str(log)+' (inside the session container)')
    raise SystemExit(code)
if action in RUN_INTENTS:
    intent,ident=RUN_INTENTS[action]
    request={'id':args.id if args.id is not None else ident,'intent':intent}
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(5)
        try:s.connect(str(root/'control.sock'))
        except (socket.timeout,BlockingIOError):
            # The queue of the socket (8 connections) is full: RunControl has not taken the earlier requests.
            print('request not sent: RunControl is not taking connections; earlier requests are still waiting for it',file=sys.stderr);raise SystemExit(1)
        except OSError:
            print(f'request not sent: RunControl does not accept requests ({root/"control.sock"} is missing or refuses the connection)',file=sys.stderr);raise SystemExit(1)
        try:
            s.sendall((json.dumps(request,separators=(',',':'))+'\n').encode())
            response=json.loads(s.recv(4096))
        except (OSError,ValueError):
            # A RunControl that does not run still has the request queued on its socket.
            print(f'RunControl did not answer within 5 s. The {action} request (id {request["id"]}) was sent and may still be applied if RunControl continues; check the status file.',file=sys.stderr);raise SystemExit(1)
    print(json.dumps(response))
    raise SystemExit(0 if response.get('accepted') else 1)
