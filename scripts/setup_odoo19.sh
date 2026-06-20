#!/usr/bin/env bash
set -euo pipefail

ODOO19_ROOT="${ODOO19_ROOT:-$HOME/Odoo_venvs/odoo19}"
ADDONS_ROOT="${ADDONS_ROOT:-$HOME/Documents/codigo_odoo/openfacturacion19}"
PYTHON="${PYTHON:-python3.12}"

if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "Python 3.12+ required (set PYTHON=...). Odoo 19 needs Python >= 3.12."
  exit 1
fi

mkdir -p "$ODOO19_ROOT"
if [[ ! -d "$ODOO19_ROOT/odoo/.git" ]]; then
  git clone --depth 1 --branch 19.0 https://github.com/odoo/odoo.git "$ODOO19_ROOT/odoo"
fi

if [[ ! -d "$ODOO19_ROOT/venv" ]]; then
  "$PYTHON" -m venv "$ODOO19_ROOT/venv"
fi

# shellcheck disable=SC1091
source "$ODOO19_ROOT/venv/bin/activate"
pip install -U pip wheel
pip install -r "$ODOO19_ROOT/odoo/requirements.txt"
pip install -r "$ADDONS_ROOT/requirements.txt"

cat <<EOF

Odoo 19 dev environment ready.

Run server:
  source $ODOO19_ROOT/venv/bin/activate
  $ODOO19_ROOT/odoo/odoo-bin \\
    --addons-path=$ODOO19_ROOT/odoo/addons,$ADDONS_ROOT \\
    -d openfacturacion19_test

Install order: token → open-facturacion → currency_rate_update → dof_rate
EOF
