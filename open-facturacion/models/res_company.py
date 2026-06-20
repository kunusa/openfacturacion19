# -*- coding: utf-8 -*-

from odoo import models, fields

class cdfi_res_company_inherit(models.Model):
    _inherit = 'res.company'

    clave_prod_catalogo_sat_id = fields.Many2one('account.fiscal.position',string='Regimen Fiscal')
    color_cfdi = fields.Char(string='Color CFDI',default='#000000')