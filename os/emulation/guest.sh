#!/bin/bash
set -eu
echo "AEGIS-LAB START $(uname -m) $(uname -r)"
/usr/bin/python3 -I -B -u /usr/local/lib/aegis/probe.py "$1" "$2"
log=/run/aegis-log/AEGIS.TXT
for i in $(seq 1 125); do
    if [[ -f $log ]] && grep -Eq ' (READY|UNSEEN|FAIL|TIMEOUT|STALL|STARTERR|RESCUE|NOACK) ' "$log"; then break; fi
    sleep 1
done
if [[ -r $log ]]; then cat "$log"; fi
echo 'AEGIS-LAB FINISHED'
