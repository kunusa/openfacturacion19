#!/usr/bin/env python3
"""Static validation for openfacturacion19 addons (no Odoo runtime required)."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = [
    'token',
    'open-facturacion',
    'currency_rate_update',
    'dof_rate',
    'advance_payment',
    'update_client',
]

errors = []
for module in MODULES:
    module_path = ROOT / module
    if not module_path.is_dir():
        errors.append(f'Missing module directory: {module}')
        continue
    manifest = module_path / '__manifest__.py'
    if not manifest.exists():
        errors.append(f'Missing manifest: {module}/__manifest__.py')
    for py_file in module_path.rglob('*.py'):
        if '__pycache__' in py_file.parts:
            continue
        try:
            ast.parse(py_file.read_text(encoding='utf-8'), filename=str(py_file))
        except SyntaxError as exc:
            errors.append(f'{py_file}: {exc}')

if errors:
    print('Validation FAILED:')
    for err in errors:
        print(f'  - {err}')
    sys.exit(1)

print(f'Validation OK: {len(MODULES)} modules, syntax clean.')
