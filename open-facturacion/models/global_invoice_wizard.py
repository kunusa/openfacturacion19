# -*- coding: utf-8 -*-

from odoo import models, fields
from odoo.exceptions import ValidationError
from datetime import datetime
import json

class global_invoice_wizard(models.TransientModel):

    _name = "global.invoice.wizard"
    _description = "generate masive invoice from sale orders"

    c_meses = fields.Many2one(comodel_name='cfdi.c_meses', string='Meses', required='1')
    c_periodicidad = fields.Many2one(comodel_name='cfdi.c_periodicidad', string='Periodicidad', required='1')
    year = fields.Char(string='Año', required='1')
    metodo_pago_id = fields.Many2one(comodel_name='cfdi.metodo_pago', string='Metodo de pago', required='1')
    forma_pago_id = fields.Many2one(comodel_name='cfdi.forma_pago', string='Forma de pago', required='1')

    def generate_global_invoce(self):
        #Obtenemos las ventas a facturar
        selected_record_ids = self.env.context.get('active_ids', [])
        modelox = self.env.context.get('modelo') or False
        if not modelox:
            record_ids = self.env['sale.order'].search([('id','in',selected_record_ids)])
        else:
            record_ids = self.env['account.move'].search([('id','in',selected_record_ids)])
        #Busacmos registro mas alto dentro de los ids selecionados para obtener los valores de la factura
        record_mas, invoice_origin = self.obtener_record_mas_costoso(record_ids)
        invoice_vals = self.prepare_invoice(record_mas,modelox)
        #Valores de los parametros
        partner_id = self.env['res.partner'].search([('vat','=','XAXX010101000'),('name','=','PUBLICO EN GENERAL')])
        global_invoice_type = self.env['ir.config_parameter'].sudo().get_param('open-facturacion.global_invoice_type')
        product_global_invoice_id = self.env['ir.config_parameter'].sudo().get_param('open-facturacion.product_global_invoice_id')
        #Actualizamos los valores de la factura
        invoice_vals.update({
            'partner_id': partner_id.id,
            'rfc_cliente_factura': partner_id.vat,
            'metodo_pago_id': self.metodo_pago_id.id,
            # 'regimen_receptor': company_id,
            'forma_pago_id': self.forma_pago_id.id,
            'c_meses': self.c_meses.id,
            'c_periodicidad': self.c_periodicidad.id,
            'year': int(self.year),
            'fiscal_position_id': partner_id.property_account_position_id.id,
            'invoice_origin': invoice_origin
        })
        #Se genneran las lineas segun la configuracion
        invoice_line_ids = []
        sequence = 1
        #Global segun los impuestos
        if global_invoice_type == 'global':
            if not product_global_invoice_id:
                raise ValidationError("Se requiere configurar el producto de factura global")
            product_id = self.env['product.template'].search([('id','=',product_global_invoice_id)], limit=1)
            
            for record_id in record_ids:
                lineas = self.calcular_impuestos(record_id,modelox)
                invoice_line = {
                    'display_type': 'line_section',
                    'name': record_id.name,
                    'sequence':sequence,
                }
                sequence += 1
                invoice_line_ids.append((0,0,invoice_line))
                for line in lineas:
                    # Extraer subtotal e impuestos
                    for key, value in line.items():
                        subtotal = value['subtotal']
                        impuestos = value['impuestos']
                        
                        invoice_line = {
                            'display_type': False, 
                            'sequence': sequence, 
                            'name': "Venta",
                            'product_id': product_id.id, 
                            'product_uom_id': 1, 
                            'quantity': 1.0, 
                            'price_unit': subtotal,  # Usar el subtotal
                            'tax_ids': [(6, 0, impuestos)],  # Usar los impuestos
                            'analytic_account_id': False, 
                            'analytic_tag_ids': [(6, 0, [])]
                        }
                        invoice_line_ids.append((0,0,invoice_line))  # Agregar la línea de factura a la lista
                        sequence += 1  # Incrementar la secuencia para la próxima línea
            invoice_vals['invoice_line_ids'] = invoice_line_ids
            self.env['account.move'].create(invoice_vals)
        #Por productos 
        elif global_invoice_type == 'product':
            for record_id in record_ids:
                invoice_line = {
                    'display_type': 'line_section',
                    'name': record_id.name,
                    'sequence':sequence,
                }
                invoice_line_ids.append((0,0,invoice_line))
                sequence += 1
                if not modelox:
                    linea_record = record_id.order_line
                else:
                    linea_record = record_id.invoice_line_ids
                for line in linea_record:
                    invoice_line = self.prepare_invoice_line(line,sequence,modelox)
                    invoice_line_ids.append((0,0,invoice_line))
                    sequence += 1
            invoice_vals['invoice_line_ids'] = invoice_line_ids
            self.env['account.move'].create(invoice_vals)
        return {
            'effect':{
            'fadeout':'slow',
            'message':'Factura creada.',
            'type':'rainbow_man',
            }
        }

    def calcular_impuestos(self, record_id, modelox):
        record = record_id
        resultado = {}
        if not modelox:
            linea_record = record.order_line
        else:
            linea_record = record.invoice_line_ids

        for line in linea_record:
            # Obtener el subtotal y los impuestos de cada línea
            subtotal = line.price_subtotal
            
            # Crear la clave de resultado combinando los nombres de impuestos
            clave = f'{line.tax_id}'
            
            # Si la clave ya existe en el resultado, sumar los valores
            if clave not in resultado:
                resultado[clave] = {'subtotal': 0.0, 'impuestos': line.tax_id.ids}
            
            # Sumar el subtotal
            resultado[clave]['subtotal'] += subtotal

        # Convertir el resultado en la lista deseada
        lista_resultado = []
        for clave, valores in resultado.items():
            lista_resultado.append({clave: valores})

        return lista_resultado
    # FIXME Revisar el invoice_origin se llene de manera correta
    def obtener_record_mas_costoso(self, records):
        invoice_origin = ''
        if not records:
            return None  # Retorna None si no hay órdenes
        record_mas_costosa = records[0]  # Inicializa con la primera orden
        for record in records:
            invoice_origin += f"{record.name}, "
            if record.amount_total > record_mas_costosa.amount_total:
                record_mas_costosa = record  # Actualiza si encuentra una orden más costosa
        return record_mas_costosa, invoice_origin
    
    def prepare_invoice(self,record_id,modelox):
        if not modelox:
            order = record_id.with_company(record_id.company_id)
            invoice_vals = order._prepare_invoice()
        else:
            invoice_vals = {'ref': record_id.ref if record_id.ref else '','move_type': 'out_invoice', 'narration': record_id.narration, 
                'currency_id': record_id.currency_id.id, 'campaign_id': record_id.campaign_id.id, 
                'medium_id': record_id.medium_id.id, 'source_id': record_id.source_id.id, 
                'user_id': record_id.user_id.id, 'invoice_user_id': record_id.invoice_user_id.id, 
                'team_id': record_id.team_id.id, 'partner_id': record_id.partner_id.id, 
                'partner_shipping_id': record_id.partner_shipping_id.id, 'fiscal_position_id': record_id.fiscal_position_id.id, 
                'partner_bank_id': record_id.partner_bank_id.id, 'journal_id': record_id.journal_id.id, 
                'invoice_origin': record_id.invoice_origin, 'invoice_payment_term_id': record_id.invoice_payment_term_id.id, 
                'payment_reference': record_id.payment_reference, 'transaction_ids': [(6, 0, [])], 
                'invoice_line_ids': [], 'company_id': record_id.company_id.id, 'invoice_incoterm_id': record_id.invoice_incoterm_id
            }
        return invoice_vals
    
    def prepare_invoice_line(self,line,sequence,modelox):
        if not modelox:
            invoice_line = line._prepare_invoice_line(sequence=sequence,)
        else:
            invoice_line =  {
                'display_type': False, 'sequence': sequence, 'name': line.name, 'product_id': line.product_id.id, 
                'product_uom_id': line.product_uom_id.id, 'quantity': line.quantity, 'discount': line.discount, 
                'price_unit': line.price_unit, 'tax_ids': [(6, 0, line.tax_ids.ids)]
            }
        return invoice_line

