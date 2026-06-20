# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

from datetime import  datetime
import logging

from decimal import Decimal

_logger = logging.getLogger(__name__)

class AccountPaymentDocto(models.Model):
    _name = 'account.payment.docto'
 
    @api.onchange('id_cliente', 'domain_facturas')
    def domain_invoice(self):

        if self:
            # if self.payment_id and self.payment_id != False and self.payment_id.partner_id and self.payment_id.partner_id != None:
            vat = self.payment_id.partner_id.vat
        
            facturas = self.env['account.move'] \
                .search([
                        ('rfc_cliente_factura', '=', vat),
                        ('amount_residual', '>', 0.0),
                        ('state', 'in', ['posted']),
                        ('fac_timbrada', '=', 'Timbrada')
                        ])
            # return facturas;
            if facturas:
                return {'domain' : {'move_id' : [('id', 'in',facturas.mapped("id"))]}}
            # return [('id', 'in', facturas.mapped("id"))]

                # return facturas.mapped("id");
        return {'domain' : {'move_id' :[] } }

    @api.model
    def getDomain(self):
        for rec  in self:
            print("AQUIIIIII ESTOU EN EL getDomain",self)
            vat = False
            # if self.payment_id and self.payment_id != False and self.payment_id.partner_id and self.payment_id.partner_id != None:
            rec.id_cliente = rec.payment_id.partner_id.id
            vat = rec.payment_id.partner_id.vat
            if rec.move_id.move_type in ('in_invoice','in_refund'):
                facturas = self.env['account.move'].search(
                                [
                                    ('rfc_cliente_factura', '=', vat),
                                    ('amount_residual', '>', 0.0),
                                    ('state', 'in', ['posted']),
                                    ])
            else:
                facturas = self.env['account.move'].search(
                                    [
                                        ('rfc_cliente_factura', '=', vat),
                                        ('amount_residual', '>', 0.0),
                                        ('state', 'in', ['posted']),
                                        ('fac_timbrada', '=', 'Timbrada')
                                        ])
            print(facturas,"estas son las facturas",facturas.mapped("id"))
            if facturas != []:
                rec.domain_facturas = facturas.mapped("id") if facturas else False
                return [('id', 'in', facturas.mapped("id"))]
            return []

    domain_facturas = fields.One2many(comodel_name = 'account.move',inverse_name ='id',string='filtro', default=getDomain,
                                        compute=getDomain)
    move_id = fields.Many2one('account.move', string="Factura")
    payment_id = fields.Many2one('account.payment', string="Pago")
    importe_pagado = fields.Float("Importe pagado", store=True, compute="_computeDocumento", help="Importe pagado a la facutura, se calcula en base al tipo de cambio y el Importe pagado pago")
    importe_pagado_moneda = fields.Float("Importe moneda pago", store=True, help="Importe a capturar conforme a la moneda del pago")  
    tipocambio_dr = fields.Float('TC Factura', store=True, compute="_computeDocumento")  
    moneda_dr = fields.Char("Moneda", compute="_computeDocumento", store=True)
    uuid_documento = fields.Char("UUID", compute="_computeDocumento", store=True)
    serie = fields.Char("Serie", compute="_computeDocumento")
    folio = fields.Char("Folio", compute="_computeDocumento")
    imp_saldo_ant = fields.Float('Saldo Anterior', compute="_computeDocumento", store=True)
    num_parcialidad = fields.Integer("Num. Parcialidad", default=1)
    imp_saldo_insoluto = fields.Float('Importe Saldo Insoluto', compute="_computeDocumento", store=True)
    clientex = fields.Many2one('res.partner', string='Cliente', related='move_id.partner_id')
    factor_comision = fields.Float('Comision Factor')
    expense_id = fields.Many2one('hr.expense.sheet', string='Gasto')
    tc_payment = fields.Float('TC Pago', compute="_computeDocumento", store=True)
    id_cliente = fields.Integer()
    payment_type = fields.Selection([ ('outbound', 'Send'), ('inbound', 'Receive'), ], string='Payment Type', default='inbound', required=True, tracking=True)

    partner_type = fields.Selection([ ('customer', 'Customer'), ('supplier', 'Vendor'), ], default='customer', tracking=True, required=True)

    reconciled_invoices_type = fields.Selection( [('credit_note', 'Credit Note'), ('invoice', 'Invoice')], compute='_compute_stat_buttons_from_reconciliation', help="Technical field used to determine label 'invoice' or 'credit note' in view")
	
    @api.model
    def create(self, vals):
        print(vals)
        print("ESTOY EN EL CREATE")
        # vals" = vals[0]
        # TODO vals viene como arreglo
        invoice = self.env['account.move'].browse(vals["move_id"])  # omar: add
        vals["uuid_documento"] = invoice.uuid
        vals["moneda_dr"] = invoice.currency_id.name
        # vals["imp_saldo_ant"] = invoice.amount_residual
        return super(AccountPaymentDocto, self).create(vals)
        


    def get_parcialidad(self,invoice):

        if invoice.invoice_payments_widget:
            return len(invoice.invoice_payments_widget.get('content')) + 1
        else:                
            return 1

    """Esta funcion es el onchange , para garantizar usar los complementos de pagos manualmente,
            agregando cada factura
    """	
    @api.model
    @api.depends('move_id', 'importe_pagado_moneda')
    def _computeDocumento(self):

        for linea in self:
            for factura in linea.move_id:
                linea.uuid_documento = factura.uuid
                linea.num_parcialidad =  self.get_parcialidad(factura)
                linea.moneda_dr = factura.currency_id.name
                linea.serie = factura.fac_serie
                linea.folio = factura.fac_folio                
                linea.imp_saldo_ant = factura.amount_residual or 0 #if factura.amount_residual > 0 else tax_totals_json['amount_total']

                tc_invoice = factura.custom_rate  if factura.use_custom_rate else factura.currency_rate
                linea.tipocambio_dr = factura.currency_rate or tc_invoice
                #Caso cuando la moneda de la factura es diferente a la del pago
                if factura.currency_id.name != linea.payment_id.currency_id.name:
                    tc = self.get_type_tc(factura.currency_id.id,linea._origin.payment_id.date)
                    linea.tc_payment = tc
                    linea.importe_pagado = linea.importe_pagado_moneda / float(tc)

                else:
                    #Caso cuando la moneda de la factura es igual a la del pago
                    linea.tc_payment = 1
                    linea.importe_pagado = linea.importe_pagado_moneda

                linea.imp_saldo_insoluto = abs((Decimal(linea.imp_saldo_ant)) - (Decimal(linea.importe_pagado)))
		
    
    @api.model
    @api.onchange("move_id")
    def _get_change_documento(self):
        self._computeDocumento()

    # Esta parte es para gastos
    # @api.model
    # @api.onchange("expense_id")
    # def _get_expense_dr(self):
    #     for linea in self:
    #         for expense  in linea.expense_id:
    #             # linea.num_parcialidad =  self.get_parcialidad(expense)
    #             linea.moneda_dr = expense.currency_id.name
    #             linea.imp_saldo_ant = expense.amount_residual
    #             linea.move_id = expense.account_move_id.id
    #             linea.importe_pagado = linea.importe_pagado_moneda
    #             linea.imp_saldo_insoluto = (Decimal(linea.imp_saldo_ant)) - (Decimal(linea.importe_pagado))
