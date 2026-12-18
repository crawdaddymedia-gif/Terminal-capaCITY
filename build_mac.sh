#!/bin/bash
# Build the Mac binary. On my M1 this makes an arm64 binary.
set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
    echo "Making .venv first..."
    python3 -m venv .venv
fi

source .venv/bin/activate

echo "Installing what the build needs..."
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller

echo "Building dist/terminal-capacity..."
pyinstaller --clean --onefile --console \
    --name terminal-capacity \
    --specpath build \
    main.py

echo "Smoke test:"
./dist/terminal-capacity --version
file dist/terminal-capacity

echo ""
echo "Done. Run it with:"
echo "  ./dist/terminal-capacity"
echo "  ./dist/terminal-capacity --demo"
