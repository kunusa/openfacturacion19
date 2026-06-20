# -*- coding: utf-8 -*-

from odoo import models, fields, api

class account_move_line(models.Model):
    _inherit = "account.move.line"

    use_custom_rate = fields.Boolean(related="move_id.use_custom_rate", string='Use Custom Rate')
    custom_rate = fields.Float(related="move_id.custom_rate", string='Custom Rate')

    @api.depends('debit', 'credit', 'account_id', 'amount_currency', 'currency_id', 'matched_debit_ids', 'matched_credit_ids', 'matched_debit_ids.amount', 'matched_credit_ids.amount', 'move_id.state', 'company_id','move_id.custom_rate','move_id.use_custom_rate')
    def _amount_residual(self):
        for line in self:
            super(account_move_line, line.with_context(
                use_custom_rate=line.move_id.use_custom_rate,
                custom_rate=line.move_id.custom_rate))._amount_residual()

    # No existe en odoo17
    # @api.onchange('quantity', 'discount', 'price_unit', 'tax_ids', 'custom_rate', 'use_custom_rate')
    # def _onchange_price_subtotal(self):
    #     super(account_move_line, self.with_context(
    #             use_custom_rate=self.move_id.use_custom_rate,
    #             custom_rate=self.move_id.custom_rate))._onchange_price_subtotal()
    
    # No existe en odoo17
    # @api.onchange('currency_id', 'custom_rate', 'use_custom_rate')
    # def _onchange_currency(self):
    #     super(account_move_line, self.with_context(
    #         use_custom_rate=self.move_id.use_custom_rate,
    #         custom_rate=self.move_id.custom_rate))._onchange_currency()

    def _get_computed_price_unit(self):
        return super(account_move_line, self.with_context(
            use_custom_rate=self.use_custom_rate,
            custom_rate=self.custom_rate))._get_computed_price_unit()
