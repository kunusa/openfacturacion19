# -*- coding: utf-8 -*-

from odoo import fields, models
from datetime import datetime

class sale_order_inherit(models.Model):
    _inherit = 'sale.order'
    
    def action_open_wizard(self):
        selected_orders = self.filtered(lambda order: order.id in self.env.context.get('active_ids'))
        current_date = datetime.now()
        current_year = current_date.year
        current_month = f"{current_date.month:02d}"
        month_id = self.env['cfdi.c_meses'].search([('clave','=',current_month)],limit=1).id
        if month_id:
            return {
                'name': 'global_invoice_wizard_form',
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'global.invoice.wizard',
                'target': 'new',
                'context': {'active_ids': selected_orders.ids,
                            'default_year': current_year,
                            'default_c_meses': month_id }
        }

        # valor_minimo = 0.00
        # for line in selected_orders:
        #     if valor_minimo < line.amount_total:
        #         valor_minimo = line.amount_total
        # ordenes_mayores = selected_orders.filtered(lambda order: order.amount_total >= valor_minimo)
    
    def get_order_amount_unpaid(self):
        order_amount_unpaid = {}
        for sale_order in self:
            total_invoice_paid = sum(sale_order.order_line.filtered(lambda l: not l.display_type).mapped('invoice_lines').filtered(lambda l: l.parent_state != 'cancel').mapped('price_total'))
            total_pos_paid = sum(sale_order.order_line.filtered(lambda l: not l.display_type).mapped('pos_order_line_ids.price_subtotal_incl'))
            order_amount_unpaid[sale_order.id] = sale_order.amount_total - (total_invoice_paid + total_pos_paid)
        return order_amount_unpaid