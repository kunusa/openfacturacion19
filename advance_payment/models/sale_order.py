from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    advance_invoice_ids = fields.One2many(comodel_name = 'account.move', compute='_compute_advance_invoices', string='Facturas de Anticipo')
    advance_payments_count = fields.Integer(string='Anticipos', compute='_compute_advance_invoices', store=False)
    advance_payments_total = fields.Monetary(string='Total Anticipos', currency_field='currency_id', compute='_compute_advance_invoices')

    def _compute_advance_invoices(self):
        for order in self:
            invoices = self.env['account.move'].search([
                ('partner_id', '=', order.partner_id.id),
                ('is_advance_payment', '=', True),
                ('sale_id', '=', order.id),
                ('state', '=', 'posted'),
            ])
            order.advance_invoice_ids = invoices
            order.advance_payments_count = len(invoices)
            order.advance_payments_total = sum(invoices.mapped('amount_total'))

    def action_view_advance_payments(self):
        self.ensure_one()
        return {
            'name': 'Anticipos de la Orden',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [
                ('partner_id', '=', self.partner_id.id),
                ('is_advance_payment', '=', True),
                ('sale_id', '=', self.id),
                ('state', '=', 'posted'),
            ],
            'context': {
                'create': False,
                'default_sale_id': self.id,
                'default_partner_id': self.partner_id.id,
                'default_is_advance_payment': True,
            },
            'target': 'current',
        }

    def action_create_advance_payment(self):
        self.ensure_one()
        journal_id = self.env['account.journal'].search([('name', '=', 'Anticipos')], limit=1).id
        return {
            'name': 'Generar CFDI Anticipo',
            'type': 'ir.actions.act_window',
            'res_model': 'create.advance.payment',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_sale_order_id': self.id,
                'default_journal_id': journal_id,
            }
        }