from odoo import models, fields, api
from odoo.exceptions import UserError

class CreateAdvancePayment(models.TransientModel):
    _name = 'create.advance.payment'
    _description = 'Wizard para crear anticipos'
    
    forma_pago_id = fields.Many2one(comodel_name = 'cfdi.forma_pago', string='Forma Pago')
    metodo_pago_id = fields.Many2one(comodel_name = 'cfdi.metodo_pago', string='Metodo de pago')
    journal_id = fields.Many2one(comodel_name = 'account.journal', string='Diario', required=True,
        default=lambda self: self.env.ref('advance_journal', raise_if_not_found=False)
    )
    amount = fields.Float(string='Total', required=True)
    sale_order_id = fields.Many2one(comodel_name = 'sale.order', string='Orden de Venta')

    def create_advance_invoice(self):
        self.ensure_one()
        # Configuración de valores fijos
        advance_product = self.env['product.product'].search([('name', '=', 'Anticipo del bien o servicio')])
        if not advance_product:
            raise UserError('No se encontró el producto "Anticipo del bien o servicio"')
        for anticipo in advance_product:
            product_advance = anticipo
        uso_cfdi_id = self.env['cfdi.uso_cfdi'].search([('c_uso_cfdi', '=', 'G01')],limit=1)
        
        # Crear factura
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.sale_order_id.partner_id.id,
            'invoice_origin': self.sale_order_id.name,
            'journal_id': self.journal_id.id,
            'sale_id': self.sale_order_id.id,
            'forma_pago_id': self.forma_pago_id.id,
            'metodo_pago_id': self.metodo_pago_id.id,
            'invoice_line_ids': [(0, 0, {
                'product_id': product_advance.id,
                'name': product_advance.name,
                'quantity': 1,
                'price_unit': self.amount,
                'tax_ids': [(6, 0, [])],
            })],
            'uso_cfdi_id': uso_cfdi_id.id if uso_cfdi_id else 1,  # Gastos en general 'G01'
        })
        # Marcar como factura de anticipo
        invoice.is_advance_payment = True
        # Marcar como factura como echo
        invoice.action_post()
        # Vincular con la orden de venta
        self.sale_order_id.write({
            'advance_invoice_ids': [(4, invoice.id)]
        })
        print('*************************************************************************')
        print(invoice)
        print(self.sale_order_id)
        print('*************************************************************************')
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': invoice.id,
            'view_mode': 'form',
            'target': 'current',
        }