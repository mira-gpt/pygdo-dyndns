#!/usr/bin/python3
"""Root cron worker for the Chico client's configured DNS records."""

import argparse
import fcntl
import ipaddress
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

STATE = Path('/var/lib/mira-dyndns')
UPDATER = '/usr/local/sbin/mira-dyndns-update'
QUERY = (
    "SELECT ddc_subdomain, ddc_last_ip FROM gdo_dyndnsclient WHERE ddc_key = 'chico' "
    "AND ddc_report_user = ddc_user AND ddc_last_ip IS NOT NULL AND ddc_subdomain <> ''"
)


def latest_target(database):
    result = subprocess.run(
        ['/usr/bin/mariadb', '--no-defaults', '--protocol=socket', '--user=root',
         '--batch', '--skip-column-names', '--database', database, '--execute', QUERY],
        capture_output=True, encoding='ascii', check=True, timeout=10,
    )
    row = result.stdout.removesuffix('\n')
    if not row:
        return None
    label, raw = row.split('\t')
    if label == 'mogwai' or not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label):
        raise ValueError('The Chico DNS target must be an unreserved, single DNS label')
    address = ipaddress.IPv4Address(raw)
    if not address.is_global or address.is_multicast:
        raise ValueError('The Chico report is not a public unicast IPv4 address')
    return label, str(address)


def converge(database, state):
    # The state directory and updater must never be writable by the web worker.
    state.mkdir(mode=0o700, exist_ok=True)
    info = state.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError('The Chico state directory must be private and owned by the cron user')
    with (state / 'chico.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        target = latest_target(database)
        if target is None:
            return
        label, ip = target
        snapshot = f'{label}\t{ip}\n'
        applied = state / 'chico.applied'
        if applied.is_file() and applied.read_text(encoding='ascii') == snapshot:
            return
        subprocess.run([UPDATER, '--subdomain', label, ip], env={'PATH': '/usr/bin:/bin'}, check=True, timeout=45)
        # Record success only after the updater confirms both existing records.
        pending = state / 'chico.applied.tmp'
        pending.write_text(snapshot, encoding='ascii')
        pending.replace(applied)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', help='Local PyGDO MariaDB database')
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.exit(1, 'Chico DNS cron must run as root.\n')
    os.umask(0o077)
    try:
        converge(args.database, STATE)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f'Chico DNS cron failed ({type(error).__name__}); will retry next run.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
