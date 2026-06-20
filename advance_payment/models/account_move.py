from odoo import models, fields, api

class AccountMove(models.Model):
    _inherit = 'account.move'

    is_advance_payment = fields.Boolean(string='Es Anticipo', default=False)
    count_advance_payments = fields.Integer(string='Anticipos', compute='_compute_advance_payments')
    amount_advance_payment = fields.Monetary(string='Total Anticipo', currency_field='currency_id', compute='_compute_advance_payments')
    sale_id = fields.Many2one(comodel_name = 'sale.order', string = 'Venta')
    
    def _compute_advance_payments(self):
        for invoice in self:
            if not invoice.partner_id:
                invoice.count_advance_payments = 0
                invoice.amount_advance_payment = 0.0
                continue
                
            advances = self.env['account.move'].search([
                ('partner_id', '=', invoice.partner_id.id),
                ('is_advance_payment', '=', True),
                ('state', '=', 'posted'),
                ('payment_state', 'not in', ('paid','reversed')),
            ])
            
            invoice.count_advance_payments = len(advances)
            invoice.amount_advance_payment = sum(advances.mapped('amount_total'))
    
    def action_view_advance_payments(self):
        self.ensure_one()
        return {
            'name': 'Anticipos del Cliente',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [
                ('partner_id', '=', self.partner_id.id),
                ('is_advance_payment', '=', True),
                ('state', '=', 'posted'),
                ('payment_state', 'not in', ('paid','reversed')),
            ],
            'context': {
                'create': False,
                'search_default_group_by_invoice': 1,
            },
            'target': 'current',
        }