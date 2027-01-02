#!/bin/bash
# The legacy profiles remain headless observers. Only 0.5.0-alpha drives XTEST.
set -eu
echo "AEGIS-LAB START $(uname -m) $(uname -r)"
trap 'echo "AEGIS-LAB FAIL line $LINENO"' ERR
log=/run/aegis-log/AEGIS.TXT
lab="$HOME/.cache/aegis-lab"
probe=(/usr/bin/python3 -I -B -u /usr/local/lib/aegis/probe.py "$1" "$2")
mode=${3:-standard}
if [[ $mode == power && -f $lab/restart ]]; then
    "${probe[@]}" after-cut
    for i in $(seq 1 150); do
        if [[ -r $log ]] && grep -q ' RESCUE ' "$log"; then break; fi
        sleep 1
    done
    cat "$log"
    grep -q ' RESCUE ' "$log"
    echo 'AEGIS-LAB RECOVERED'
    exit
fi

# Never miss PAINT while the independent catalog test is running.
"${probe[@]}" >"$HOME/lab-probe.txt" 2>&1 &
probe_pid=$!
paint=0
exam=0
for i in $(seq 1 450); do
    if [[ $1 == 0.5.0-alpha ]]; then
        if [[ -r $lab/events ]]; then
            if [[ $paint == 0 ]] && grep -qx FRAME "$lab/events"; then
                echo 'AEGIS-LAB FRAME'
                paint=1
            fi
            if [[ $exam == 0 ]] && grep -qx EXAM "$lab/events"; then
                echo 'AEGIS-LAB EXAM'
                exam=1
            fi
            if grep -q '^KEYBOARD ' "$lab/events"; then break; fi
        fi
        if [[ -r $log ]] && grep -Eq ' (UNSEEN|FAIL|TIMEOUT|STALL|STARTERR|RESCUE|NOACK) ' "$log"; then break; fi
    else
        if [[ -r $log && $paint = 0 ]] && grep -q ' PAINT ' "$log"; then
            echo 'AEGIS-LAB FRAME'
            paint=1
        fi
        if [[ -r $log ]] && grep -Eq ' (READY|UNSEEN|FAIL|TIMEOUT|STALL|STARTERR|RESCUE|NOACK) ' "$log"; then break; fi
    fi
    sleep 1
done
if [[ -r $log ]]; then cat "$log"; fi
for dev in /dev/dri/card* /dev/fb*; do if [[ -c $dev ]]; then echo "AEGIS-LAB VIDEO $dev"; fi; done
for trace in "$HOME/.local/share/xorg/Xorg.0.log" /var/log/Xorg.0.log; do
    if [[ -r $trace ]]; then grep -F "(EE)" "$trace" | tail -12 || true; fi
done
if [[ -r $lab/events ]]; then cat "$lab/events"; fi
status=0
wait "$probe_pid" || status=$?
cat "$HOME/lab-probe.txt"
test "$status" = 0
if [[ $1 == 0.5.0-alpha ]]; then
    grep -q ' READY ' "$log"
    grep -qx 'KEYBOARD PASS' "$lab/events"
    if [[ $mode == full ]]; then
        /usr/bin/python3 -I -B -u /usr/local/lib/aegis/upgrade.py /usr/local/share/aegis-lab
    elif [[ $mode == soak ]]; then
        /usr/bin/python3 -I -B -u /usr/local/lib/aegis/soak.py
    elif [[ $mode == power ]]; then
        test -f "$HOME/.local/state/aegis/video-pending"
        touch "$lab/restart"
        sync
        echo 'AEGIS-LAB CUT'
        sleep 90
        exit 1
    fi
fi
echo 'AEGIS-LAB FINISHED'
