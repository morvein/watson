#!/bin/sh
set -eu
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
cd "$project_dir"
case "$(uname -s)" in
    Darwin|Linux) ;;
    *) printf '%s\n' 'This installer supports macOS and Linux. For Windows, see README.md.' >&2; exit 1 ;;
esac
python_command=${PYTHON:-python3}
if ! command -v "$python_command" >/dev/null 2>&1; then
    printf '%s\n' 'Install Python 3.11+ first, or set PYTHON to its executable.' >&2
    exit 1
fi
"$python_command" -c 'import sys; sys.exit("Python 3.11+ is required") if sys.version_info < (3, 11) else None'
if [ -d .venv ] && [ ! -x .venv/bin/python ]; then
    printf '%s\n' 'The existing .venv belongs to another OS or is incomplete. Rename or remove it, then rerun setup.sh.' >&2
    exit 1
fi
if [ ! -x .venv/bin/python ]; then
    "$python_command" -m venv .venv
fi
.venv/bin/python -B -c 'import sys; sys.exit("Recreate .venv with Python 3.11+") if sys.version_info < (3, 11) else None'
.venv/bin/python -B -m pip install -r requirements.txt
.venv/bin/python -B -m playwright install --with-deps --no-shell chromium
chmod +x watson setup.sh
printf '%s\n' 'Watson is ready. Run: ./watson methods' 'Look up your number: ./watson PHONE_NUMBER'
