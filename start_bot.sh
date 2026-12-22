#!/bin/sh
set -eu

bot_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
bot_python="$bot_dir/.venv/bin/python"
if [ -x "$bot_python" ] && "$bot_python" -c 'import sys; sys.exit(sys.version_info < (3, 12))'; then
    "$bot_python" "$bot_dir/scripts/sync_requirements.py"
else
    python_cmd=$(command -v python3.12 || command -v python3)
    "$python_cmd" "$bot_dir/scripts/sync_requirements.py" --prepare
fi
exec "$bot_python" "$bot_dir/run_bot.py" --data-dir "$bot_dir" "$@"
