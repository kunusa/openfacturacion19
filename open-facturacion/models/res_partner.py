# -*- coding: utf-8 -*-
from odoo.exceptions import UserError, RedirectWarning, ValidationError
from odoo import models, fields, api
import re

class cfdi_res_partner_inherit(models.Model):
    _inherit = 'res.partner'

    # ieps_breakdown = fields.Boolean(string='Desglose IEPS', default=True)
    
    def _get_default_method(self):
        return self.env['cfdi.metodo_pago'].search([('c_metodo_pago','=','PUE')]).id  if self.env['cfdi.metodo_pago'].search([('c_metodo_pago','=','PUE')]) else False
    def _get_default_uso_cfdi(self):    
        return self.env['cfdi.uso_cfdi'].search([('c_uso_cfdi','=','G01')]).id if self.env['cfdi.uso_cfdi'].search([('c_uso_cfdi','=','G01')]) else None
    def _get_default_payment_form(self):
        return self.env['cfdi.forma_pago'].search([('c_forma_pago','=','01')]).id if self.env['cfdi.forma_pago'].search([('c_forma_pago','=','01')]).id  else None

    numero_ext = fields.Char(string='Numero Exterior')
    numero_int = fields.Char(string='Numero Int')
    colonia = fields.Char(string='Colonia')
    municipio = fields.Char(string='Municipio')

    metodo_pago_id = fields.Many2one('cfdi.metodo_pago', string='Metodo de pago' ,default=_get_default_method)
    uso_cfdi_id = fields.Many2one('cfdi.uso_cfdi', string='Uso CFDI', default=_get_default_uso_cfdi)
    forma_pago_id = fields.Many2one('cfdi.forma_pago', string='Forma Pago',default=_get_default_payment_form)


    partner_notifica_ids = fields.One2many('res.partner.notifica', 'partner_id', string='Notificaciones', copy=False)

class NotificaCFDI(models.Model):
    _name = 'res.partner.notifica' 

    correo = fields.Char(string='Correo', required=True)
    partner_id = fields.Many2one('res.partner', string='Cliente Ref', ondelete='cascade')
    


