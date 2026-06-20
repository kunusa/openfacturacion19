
from odoo import models, api, _


class InheritAccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    def _post_payments(self, to_process, edit_mode=False):
        """CFDI REP: keep payments in draft until complemento de pago is stamped."""
        return

    def _reconcile_payments(self, to_process, edit_mode=False):
        """CFDI REP: defer reconciliation until after stamping."""
        return

    def _create_payment_doctos(self, payments):
        invoice_types = ('out_invoice', 'in_invoice', 'in_refund', 'out_refund')
        PaymentDocto = self.env['account.payment.docto']
        for payment in payments:
            for line in self.line_ids:
                invoice = line.move_id
                if invoice.move_type not in invoice_types:
                    continue
                if PaymentDocto.search_count([
                    ('payment_id', '=', payment.id),
                    ('move_id', '=', invoice.id),
                ]):
                    continue
                PaymentDocto.create({
                    'move_id': invoice.id,
                    'imp_saldo_ant': invoice.amount_residual,
                    'id_cliente': invoice.partner_id.id,
                    'payment_id': payment.id,
                })

    def _create_payments(self):
        payments = super()._create_payments()
        self._create_payment_doctos(payments)
        return payments
