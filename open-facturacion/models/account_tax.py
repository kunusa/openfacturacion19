# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging
import requests
import json


class AccountTax(models.Model):
    _name = 'account.tax'
    _inherit = 'account.tax'

    tipo_impuesto_id = fields.Many2one('cfdi.impuestos',string='Tipo de Impuesto')
    tipo_factor_id = fields.Many2one('cfdi.tipo_factor', string='Tipo Factor')
    tasa_o_cuota_id = fields.Many2one('cfdi.tasa_cuota',string='Tasa o cuota')
    traslado_retenido = fields.Selection([("TRAS", "Trasladado"), ("RET", "Retención")], 'Tipo de impuesto')