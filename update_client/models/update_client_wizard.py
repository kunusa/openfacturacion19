# -*- coding: utf-8 -*-

from odoo import fields, models
from odoo.exceptions import UserError


class UpdateClientWizard(models.TransientModel):
    _name = "update.client.wizard"
    _description = "Actualizar cliente desde constancia fiscal (PDF)"

    partner_id = fields.Many2one(
        "res.partner",
        string="Cliente",
        required=True,
        ondelete="cascade",
    )
    archivo_constancia = fields.Binary(
        string="Constancia fiscal (PDF)",
        required=True,
        attachment=False,
    )
    archivo_constancia_filename = fields.Char(string="Nombre del archivo")

    def action_procesar_constancia(self):
        """Copia el PDF al partner y ejecuta el flujo existente."""
        self.ensure_one()
        if not self.archivo_constancia:
            raise UserError("Debe cargar un archivo PDF.")
        self.partner_id.write(
            {
                "archivo_pdf_cliente": self.archivo_constancia,
                "archivo_pdf_cliente_filename": self.archivo_constancia_filename,
            }
        )
        self.partner_id.action_actualizar_cliente()
        return {"type": "ir.actions.act_window_close"}
