
from odoo.exceptions import UserError, ValidationError
from odoo import models,fields,api, _
from decimal import Decimal
from collections import defaultdict
import json

class inherit_account_payment_register(models.TransientModel):
	_inherit = 'account.payment.register'
	
	def _create_payments(self):
		self.ensure_one()
		batches = self._get_batches()
		first_batch_result = batches[0]
		edit_mode = self.can_edit_wizard and (len(first_batch_result['lines']) == 1 or self.group_payment)
		to_process = []

		if edit_mode:
			payment_vals = self._create_payment_vals_from_wizard(first_batch_result)
			to_process.append({
				'create_vals': payment_vals,
				'to_reconcile': first_batch_result['lines'],
				'batch': first_batch_result,
			})
		else:
			# Don't group payments: Create one batch per move.
			if not self.group_payment:
				new_batches = []
				for batch_result in batches:
					for line in batch_result['lines']:
						new_batches.append({
							**batch_result,
							'payment_values': {
								**batch_result['payment_values'],
								'payment_type': 'inbound' if line.balance > 0 else 'outbound'
							},
							'lines': line,
						})
				batches = new_batches

			for batch_result in batches:
				to_process.append({
					'create_vals': self._create_payment_vals_from_batch(batch_result),
					'to_reconcile': batch_result['lines'],
					'batch': batch_result,
				})
    
  		# SE  COMENTAN PARA QUE NO SE  PUBLIQUE EL PAGO  NI SE RECONCILIE
		payments = self._init_payments(to_process, edit_mode=edit_mode)
		# self._post_payments(to_process, edit_mode=edit_mode)
		# self._reconcile_payments(to_process, edit_mode=edit_mode)
		return payments

	def action_create_payments(self):
		
		payments = self._create_payments()

		if payments:
			for payment in payments:
				batches = self._get_batches()
				inoice_ids = set(line.move_id.id for line in batches[0]['lines'])
				for line in inoice_ids:
					invoice = self.env['account.move'].search([('id', '=', line)])
					if invoice.move_type in ('out_invoice','in_invoice','in_refund','out_refund'):
						self.env['account.payment.docto'].create({
						'move_id': invoice.id,
						'imp_saldo_ant':invoice.amount_residual,
						'id_cliente': invoice.partner_id.id,
						"payment_id":payment.id
						})



		action = {
			'name': _('Payments'),
			'type': 'ir.actions.act_window',
			'res_model': 'account.payment',
			'context': {'create': False},
		}
		if len(payments) == 1:
			action.update({
				'view_mode': 'form',
				'res_id': payments.id,
			})
		else:
			action.update({
				'view_mode': 'tree,form',
				'domain': [('id', 'in', payments.ids)],
			})
		
		return action