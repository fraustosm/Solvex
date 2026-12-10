#!/usr/bin/env bash
# Genera dist/Solvex.dmg. Ejecutar en macOS desde la raíz del proyecto.
set -euo pipefail
python -m pip install -e ".[empaque]"
python packaging/construir.py
rm -rf build/dmg
mkdir -p build/dmg
cp -R dist/Solvex.app build/dmg/
ln -s /Applications build/dmg/Applications
hdiutil create -volname Solvex -srcfolder build/dmg -ov -format UDZO dist/Solvex.dmg
