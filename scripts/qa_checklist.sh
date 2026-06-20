#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
echo "=== openfacturacion19 QA checklist ==="
echo

echo "[1/3] Static syntax validation..."
python3 "$ROOT/scripts/validate_modules.py"
echo

echo "[2/3] Manifest version check (expect 19.0.x)..."
for manifest in "$ROOT"/*/__manifest__.py; do
  module=$(basename "$(dirname "$manifest")")
  version=$(grep -E "version" "$manifest" | head -1)
  echo "  - $module: $version"
done
echo

echo "[3/3] Manual CFDI tests (require Odoo 19 + PAC sandbox):"
cat <<'EOF'
  [ ] Install all 6 modules without traceback
  [ ] Timbrado factura I (IVA + descuento)
  [ ] Nota de crédito E con CFDI relacionado
  [ ] Complemento de pago P (REP)
  [ ] Cancelación CFDI + status_folio
  [ ] Factura global XAXX010101000
  [ ] PDF/XML adjuntos y reenvío email
  [ ] Unit tests: test_cfdi, test_iva, test_discount
EOF

echo
echo "Run unit tests when DB is available:"
echo "  odoo-bin -d DB --addons-path=... --test-enable --stop-after-init -i open-facturacion"
