# -*- coding: utf-8 -*-
from odoo.exceptions import UserError, RedirectWarning, ValidationError
from odoo import models, fields, api, _

import json

class detail_taxes_rep(models.Model):
    _name = 'detail.taxes.rep'
    _description = 'Detail of taxes for rep'
    _order = 'sequence'


    #Campos creados para la seccion o nota
    name = fields.Char(string='Linea')
    sequence = fields.Integer(string='Sequence', default=10)
    display_type = fields.Selection([('line_section', "Section"), ('line_note', "Note")], help="Technical field for UX purpose.")
    #Campos del modelo
    payment_id = fields.Many2one(comodel_name='account.payment', string='Pago')
    invoice_id = fields.Many2one(comodel_name='account.move', string="Factura")
    invoice_line_id = fields.Many2one(comodel_name='account.move.line', string="Linea de factura")
    factor_type_id = fields.Many2one(comodel_name='cfdi.tipo_factor', string='Tipo Factor')
    rate_fee_id = fields.Many2one(comodel_name='cfdi.tasa_cuota', string='Tasa o Cuota')
    tipo_impuesto_id = fields.Many2one(comodel_name='cfdi.impuestos', string='Tipo de Impuesto')
    proportion = fields.Float(string='Proporción')
    tax_type = fields.Selection([("TRAS", "Trasladado"), ("RET", "Retención")], 'Tipo de Impuesto')
    base_amount = fields.Float(string='Importe base')
    tax_amount = fields.Float(string='Importe impuesto')
    account_tax_id = fields.Many2one(comodel_name='account.tax', string='Impuesto')


    #Cambios OSDC 
    def create_detail_taxes_rep(self,payment):
        """_summary_
            Genera las lineas de detalle de impuestos para rep
        Raises:
            UserError: Error que se espera que no pase 
        """
        
        # LIMPIAMOS EL LISTADO
        payment.detail_taxes_rep_ids.unlink()
        # ACUMULA EL IMPORTE PAGADO EN MONEDA
        total_amount = []
        ret = 0

        for reg in payment:
            payment_id = reg
            subtotal_rep = 0.00
            taxes_rep = 0.00

            for line in reg.documentos_relacionados:
                total_amount.append(line.importe_pagado_moneda)
                if line.move_id:
                    invoice_id = line.move_id
                    
                proportion = self.env['helper.open'].proportion_payment(line.importe_pagado, invoice_id.tax_totals['amount_total'])
                #Se crea la línea del encabezado 
                self.env['detail.taxes.rep'].create({
                    'name': f'Factura {invoice_id.name}',
                    'display_type': 'line_section',
                    'payment_id': payment_id.id,
                    'invoice_id': invoice_id.id,
                })
                
                #obtener la cantidad total de la retencion
                if len(invoice_id.tax_totals['groups_by_subtotal']) > 0:
                    for lines in invoice_id.tax_totals['groups_by_subtotal']['Subtotal']:
                        if float(lines['tax_group_amount']) < 0:
                            ret += lines['tax_group_amount']

                if len(invoice_id.tax_totals['groups_by_subtotal']) > 0:
                    for lines in invoice_id.tax_totals['groups_by_subtotal']['Subtotal']:

                        base = 0.0
                        #CALCULO DE BASE
                        base = round((float(lines['tax_group_base_amount'])* proportion),2)
                        
                        tax_id = self.env['account.tax'].search([('tax_group_id', '=', lines['tax_group_name'])], limit=1)
                        tax_amount = round((float(base)* tax_id.tasa_o_cuota_id.valor_maximo),2)		

                        if tax_id.traslado_retenido == 'RET':
                            tax_amount = -abs(tax_amount)
                            
                        self.env['detail.taxes.rep'].create({
                                'name': lines['tax_group_name'],
                                'payment_id': payment_id.id,
                                'invoice_id': invoice_id.id,
                                'proportion': proportion,
                                'factor_type_id': tax_id.tipo_factor_id.id,
                                'rate_fee_id': tax_id.tasa_o_cuota_id.id,
                                'tax_type': tax_id.traslado_retenido,
                                'base_amount': round((base),2),
                                'tax_amount': round((tax_amount),2),
                                'tipo_impuesto_id':tax_id.tipo_impuesto_id.id,
                                'account_tax_id':tax_id.id,
                            })
                    subtotal = (float(invoice_id.tax_totals['amount_untaxed']))
                    if tax_id.traslado_retenido == 'TRAS':
                        taxes_rep += tax_amount
                    if tax_id.traslado_retenido == 'RET':
                        taxes_rep -= tax_amount
                    subtotal_rep += base if  tax_id.tasa_o_cuota_id.valor_maximo == .16 else 0
            if round(sum(total_amount),2) > payment.amount:
                raise UserError('La suma de los importes asignados a cada factura no debe ser mayor a lo reportado en el pago')
                
            reg.subtotal_rep = subtotal_rep
            reg.taxes_rep = taxes_rep
            reg.amount_total_rep = subtotal_rep+taxes_rep