# Entorno de desarrollo Odoo 19

## Core Odoo

```bash
mkdir -p ~/Odoo_venvs/odoo19
cd ~/Odoo_venvs/odoo19
git clone --depth 1 --branch 19.0 https://github.com/odoo/odoo.git
python3 -m venv venv
source venv/bin/activate
pip install -r odoo/requirements.txt
pip install -r ~/Documents/codigo_odoo/openfacturacion19/requirements.txt
```

## Base de datos de prueba

```bash
createdb openfacturacion19_test
./odoo/odoo-bin -d openfacturacion19_test \
  --addons-path=./odoo/addons,~/Documents/codigo_odoo/openfacturacion19 \
  -i base,account,sale,product,payment \
  --without-demo=all
```

Instalar módulos Open Solution en orden (Apps → actualizar lista):

1. token
2. open-facturacion
3. currency_rate_update, dof_rate
4. advance_payment, update_client

## Tests unitarios

```bash
./odoo/odoo-bin -d openfacturacion19_test \
  --addons-path=./odoo/addons,~/Documents/codigo_odoo/openfacturacion19 \
  --test-enable --stop-after-init -i open-facturacion
```
