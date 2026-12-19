#!/usr/bin/env bash
# Reuse the previous localhost tunnel without touching the SSH process.
set -euo pipefail
cd "$(dirname "$0")/.."
pidfile="$HOME/eidos_http.pid"
log="$HOME/eidos_http.log"
python="$PWD/.venv/bin/python"
"$python" -c 'import sys; sys.path.insert(0,"runtime"); import panel'
if [[ -s "$pidfile" ]]; then
    pid=$(cat "$pidfile")
    if [[ $pid =~ ^[1-9][0-9]*$ && -r /proc/$pid/cmdline ]]; then
        mapfile -d '' -t cmd < "/proc/$pid/cmdline"
        if [[ "${cmd[*]:1}" == "-m http.server 8080 --bind 127.0.0.1 --directory $PWD/output" ||
              "${cmd[*]}" == "$python $PWD/runtime/panel.py" ]]; then
            kill -TERM "$pid"
            for _ in {1..30}; do
                kill -0 "$pid" 2>/dev/null || break
                sleep .1
            done
        fi
    fi
fi
nohup "$python" "$PWD/runtime/panel.py" </dev/null >"$log" 2>&1 &
child=$!
for _ in {1..50}; do
    if ! kill -0 "$child" 2>/dev/null; then break; fi
    if grep -q 'Eidos panel ready' "$log"; then
        echo "$child" > "$pidfile"
        echo 'Eidos ready: http://localhost:8080/'
        exit 0
    fi
    sleep .1
done
cat "$log" >&2
exit 1
