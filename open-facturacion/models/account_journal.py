from odoo import models, fields

class cfdi_account_journal_inherit(models.Model):
    _inherit = 'account.journal'

    serie = fields.Char(string='Serie')
    serie_nc = fields.Char(string='Serie NC')