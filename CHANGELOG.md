# Changelog

## [19.0.1.0.0] - 2026-06-20

### Added

- Repositorio `openfacturacion19` con baseline Odoo 17 (`17.0-baseline`).
- Rama `19.0` con migración inicial del stack CFDI 4.0.
- `README.md`, `requirements.txt` y guía de entorno `docs/odoo19-dev.md`.

### Changed

- Manifests actualizados a versión `19.0.1.0.0`.
- `open-facturacion`: `self.env.user.company_id` → `self.env.company` / `company_id`.
- `open-facturacion`: eliminado `states=` en campos (API Odoo 19).
- Vistas XML: `<tree>` → `<list>`, `view_mode` `tree,form` → `list,form`.
- `account.payment.register`: hereda flujo estándar Odoo 19; post/reconciliación desactivados para CFDI REP.
- `currency_rate_update`: reemplazado por módulo OCA 19.0.
- `open-facturacion`: dependencia `website_payment` removida (no usada en código).
