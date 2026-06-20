# -*- coding: utf-8 -*-

from odoo import api, fields, models, _

class bank_account(models.Model):
	_name = 'bank.account.open'

	name = fields.Char(string='Numero de cuenta')
	banco = fields.Many2one(comodel_name ='cfdi.bancos', string='Banco')
	partner_id = fields.Many2one(comodel_name ='res.partner', string='Nombre del Titular de la cuenta')


