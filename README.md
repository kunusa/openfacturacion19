# openfacturacion19

Stack de facturación electrónica **CFDI 4.0** (Open Solution) migrado de Odoo 17 a **Odoo 19**.

## Origen

Copia del repositorio [facturacion40v17](https://github.com/kunusa/facturacion40v17) (rama de referencia: `17.0-baseline`).

## Módulos

| Módulo técnico | Descripción |
|----------------|-------------|
| `token` | Conector PAC / gestión de tokens |
| `open-facturacion` | CFDI 4.0 (timbrado, cancelación, REP, factura global) |
| `currency_rate_update` | OCA 19.0 — actualización de tipos de cambio |
| `dof_rate` | Proveedor DOF para USD/MXN |
| `advance_payment` | Anticipos CFDI |
| `update_client` | Carga de constancia fiscal (PDF) en contactos |

## Orden de instalación

1. `token`
2. `open-facturacion`
3. `currency_rate_update` → `dof_rate`
4. `advance_payment` / `update_client` (opcionales)

## Requisitos

- Odoo **19.0**
- Python **3.12+**
- PostgreSQL **15+**
- Dependencias Python: ver [`requirements.txt`](requirements.txt)
- Credenciales de PAC configuradas en `token`

## Ramas

| Rama | Propósito |
|------|-----------|
| `17.0-baseline` | Copia fiel Odoo 17 (referencia de diff) |
| `19.0` | Migración activa hacia Odoo 19 |

## Configuración Odoo

Añadir este directorio al `addons_path` de Odoo 19:

```ini
addons_path = /ruta/a/odoo/addons,/Users/saidkuri/Documents/codigo_odoo/openfacturacion19
```

## Entorno de desarrollo

Ver [`docs/odoo19-dev.md`](docs/odoo19-dev.md) para clonar el core Odoo 19 y ejecutar pruebas.

## Licencia

OPL-1 (módulos Open Solution) / AGPL-3 (`currency_rate_update` OCA).
