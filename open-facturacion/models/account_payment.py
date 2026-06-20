# -*- coding: utf-8 -*-

from odoo import api, fields, models,Command, _
from odoo.exceptions import UserError, ValidationError
from contextlib import contextmanager
from datetime import date, timedelta
from functools import lru_cache

from odoo.tools import frozendict, formatLang, format_date, float_compare, Query
from odoo.tools.sql import create_index
from odoo.addons.web.controllers.utils import clean_action
from odoo.addons.account.models.account_move import MAX_HASH_VERSION

import io
import html
import json
import base64
import logging
import xmltodict
import xml.etree.ElementTree as ET
from datetime import date, timedelta

_logger = logging.getLogger(__name__)

class cfdi_reconcile_inherit(models.Model):
	_inherit = "account.move.line"

	def prueba(self):
		print(self)

class cfdi_account_payment_inherit(models.Model):
	_inherit = 'account.payment'

	#*****Tipocambiop*****
	tipocambiop = fields.Float('Tipo de cambio', readonly=True, compute='_compute_tipocambiop', digits=(12,4))
	ref = fields.Char(string='Referencia Factura')

	sustituye_pago = fields.Boolean(string='¿Este pago sustituye otro?', default=False,
									help='Se utiliza para cuando el pago en cuestión, va a sustituir algún pago que ya fué cancelado')
	pago_sustituye = fields.Many2one('account.payment', string='Pago a sustituir',
										help='Referencia con el pago que se va a sustituir')

	motive_cancelation = fields.Many2one(comodel_name='cfdi.motivos_cancelacion', string='Motivo de cancelación')
	motive_flag = fields.Boolean(string='')
	no_operacion = fields.Char('No. de operacion',
								help='Se puede registrar el número de cheque, número de autorización, '
									+ 'número de referencia,\n clave de rastreo en caso de ser SPEI, línea de captura o algún número de referencia \n o '
									+ 'identificaciín análogo que permita identificar la operación correspondiente al pago efectuado.',
								required=False)
	account_payment_id = fields.Many2one(comodel_name='account.payment', string='Pago nuevo',index=True)
	formadepagop_id = fields.Many2one('cfdi.forma_pago',string='Forma de pago')
	es_factoraje = fields.Boolean('Factoraje Financiero',default=False)
	#*****CFDI*****
	documentos_relacionados = fields.One2many('account.payment.docto', 'payment_id', string="Factura")
	fecha_timbrado = fields.Char(string="Fecha de Timbrado",copy=False, tracking=True)
	uuid = fields.Char(string="UUID")
	uuid_manual = fields.Char(string="UUID")
	timbrada = fields.Char('CFDI', default="Sin Timbrar", readonly=True)
	# ******BANCO********
	rfc_emisor_cta_ben = fields.Char(string='RFC Emisor Cuenta Beneficiario', store=True, readonly=True)
	bank_account_ordenante = fields.Many2one('bank.account.open', string='Cuenta Ordenante')
	rfc_emisor_cta_ord = fields.Char('RFC Emisor Institucion Bancaria')
	nom_banco_ord_ext_id = fields.Many2one('cfdi.bancos', string='Banco emisor')
	bank_account_beneficiario = fields.Many2one('bank.account.open', string='Cuenta Beneficiario', store=True, readonly=True)
	# ********DEBUG**********
	debug_payment = fields.Boolean(string='Generar Json',default=False)
	# ****IMPUESTOS**********
	detail_taxes_rep_ids = fields.One2many(comodel_name='detail.taxes.rep', inverse_name='payment_id', string="Rep")
	amount_total_rep = fields.Float(string='Total')
	subtotal_rep = fields.Float(string='SubTotal')
	taxes_rep = fields.Float(string='Impuesto')

	# Cancelacion ************************************************************
	def cancelar_pago_timbrado(self):
		if self.timbrada == 'Timbrada':
			if not self.motive_cancelation:
				raise UserError("Establece un motivo de cancelación si es el 01 recuerdad relacionar con la nueva factura esta")
			rfc_cliente_factura = self.partner_id.vat
			rfc_emisor = self.company_id.company_registry
			cfdi_relacionado=""
			if self.account_payment_id:
				cfdi_relacionado = self.account_payment_id.uuid
			else:
				cfdi_relacionado = ""
			conf = self.env['api.configuration'].sudo().search([('id', '!=', 0)],limit=1)
			helper = self.env['helper.open']
			response = helper.cancel_cfdi(
				self.uuid,
				rfc_emisor,
				rfc_cliente_factura,
				self.amount,
				conf,
				self.motive_cancelation.c_motivo,
				cfdi_relacionado,
			)
			_logger.warning('response**********************************************************')
			_logger.warning(response)
			_logger.warning('response**********************************************************')
			parsed = helper.ensure_cancel_accepted_or_raise(response)
			self.timbrada = 'Pago Cancelado'
			if parsed.get('is_already_cancelled'):
				self.message_post(
					body=parsed.get('message') or _(
						'El REP ya estaba cancelado en el SAT; se actualizó el registro en Odoo.'
					)
				)
			self.action_draft()
			self.action_cancel()
		else:
			''' posted -> draft '''
			self.action_draft()
			''' draft -> cancelled '''
			self.action_cancel()

	@api.onchange('motive_cancelation')
	def _onchange_motive_cancelation(self):
		if self.motive_cancelation.c_motivo in ['01','04']:
			self.motive_flag = True
			self.account_payment_id = None
		else:
			self.motive_flag = False
			self.account_payment_id = None

	def _get_proportion_payment(self,amount_paid,amount_due):
		
		proportion = amount_paid/amount_due if amount_due > 0 else 1
		if proportion > 1:
			proportion = 1
   
		return proportion

	def _synchronize_from_moves(self, changed_fields):
		''' Update the account.payment regarding its related account.move.
		Also, check both models are still consistent.
		:param changed_fields: A set containing all modified fields on account.move.
		'''
		if self._context.get('skip_account_move_synchronization'):
			return

		for pay in self.with_context(skip_account_move_synchronization=True):

			# After the migration to 14.0, the journal entry could be shared between the account.payment and the
			# account.bank.statement.line. In that case, the synchronization will only be made with the statement line.
			if pay.move_id.statement_line_id:
				continue

			move = pay.move_id
			move_vals_to_write = {}
			payment_vals_to_write = {}

			if 'journal_id' in changed_fields:
				if pay.journal_id.type not in ('bank', 'cash'):
					raise UserError(_("A payment must always belongs to a bank or cash journal."))

			if 'line_ids' in changed_fields:
				all_lines = move.line_ids
				liquidity_lines, counterpart_lines, writeoff_lines = pay._seek_for_lines()


				if counterpart_lines.account_id.account_type == 'asset_receivable':
					partner_type = 'customer'
				else:
					partner_type = 'supplier'


				payment_vals_to_write.update({
					'partner_type': partner_type,
				})

			move.write(move._cleanup_write_orm_values(move, move_vals_to_write))
			pay.write(move._cleanup_write_orm_values(pay, payment_vals_to_write))
			

	def _make_move_line(self,debit,credit,account,name,partner,date,currency,currency_amount):
		return (0,0,{
				'name': name,
				'date_maturity': date,
				'amount_currency': round(currency_amount,2),
				'currency_id': currency,
				'debit': abs(debit),
				'credit': abs(credit),
				'partner_id': partner,
				'account_id': account,
				})

	def cliente_entry_lines(self, entry_lines, total_pago_mnx, total_factura_mnx, total_amount_invoice, moneda_divisa, rec, invoice_id):
		#NOTA 22/04/24  Despues de un reporte de CXC por que no se cerraban las facturas, se decidio quitar la resta a la cuenta de banco y sumarlo a clientes.
		liquidity_description = f" Pago a la factura {invoice_id.name}"
		# Banco
		# print(f"9-)\n Debito = {total_pago_mnx-total_factor}\n Credito = {0}\n Descripcion = {liquidity_description}\n  cuenta = {self.outstanding_account_id.name}")
		entry_lines.append(self._make_move_line(total_pago_mnx,0,self.outstanding_account_id.id,liquidity_description,self.partner_id.id,self.date,invoice_id.currency_id.id,(total_amount_invoice/rec.tc_payment+rec.factor_comision)))
		# Cliente
		if moneda_divisa  > 0:
			moneda_divisa = moneda_divisa*-1
		# print(f"10-)\n Debito = {0}\n Credito = {total_factura_mnx}\n Descripcion = {invoice_id.name}\n  cuenta = {self.destination_account_id.name}")
		entry_lines.append(self._make_move_line(0,total_factura_mnx,self.destination_account_id.id,invoice_id.name,self.partner_id.id,self.date,invoice_id.currency_id.id,((moneda_divisa/rec.tc_payment)-rec.factor_comision)))#116
		return entry_lines

	def proveedor_entry_lines(self, entry_lines, total_pago_mnx, total_factura_mnx, total_amount_invoice, moneda_divisa, rec, invoice_id):
		liquidity_description = f" Pago a la factura {invoice_id.name}"
		# Banco
		if moneda_divisa > 0:
			moneda_divisa = moneda_divisa*-1
		# print(f"11-)\n Debito = {0}\n Credito = {total_pago_mnx}\n Descripcion = {liquidity_description}\n  cuenta = {self.outstanding_account_id.name}")
		entry_lines.append(self._make_move_line(0,total_pago_mnx,self.outstanding_account_id.id,liquidity_description,self.partner_id.id,self.date,invoice_id.currency_id.id,moneda_divisa/rec.tc_payment))
		if self.currency_id.name != rec.moneda_dr:
			# Proveedores
			# print(f"12-)\n Debito = {self.round_floor_ceil(((total_amount_invoice)),2)},\nCredoito = 0,\n Descripcion = {invoice_id.name}\n  cuenta = {self.destination_account_id.name}")
			entry_lines.append(self._make_move_line(self.round_floor_ceil(((total_amount_invoice)),2),0,self.destination_account_id.id,invoice_id.name,invoice_id.partner_id.id,self.date,self.currency_id.id,total_amount_invoice))
		else:
			# Proveedores
			# print(f"13-)\n Debito = {total_factura_mnx},\nCredoito = 0,\n Descripcion = {invoice_id.name}\n  cuenta = {self.destination_account_id.name}")
			entry_lines.append(self._make_move_line(total_factura_mnx,0,self.destination_account_id.id,invoice_id.name,self.partner_id.id,self.date,invoice_id.currency_id.id,total_amount_invoice/rec.tc_payment))
		return entry_lines


	def generate_entry_payment(self):
		# Lista de los apuntes de diario
		entry_lines = []
		# FIXME no tiene uso 
		invoices = []
		for rec in self.documentos_relacionados:

			amount = total_amount_invoice = rec.importe_pagado_moneda
			move_id = rec.move_id


			if move_id.move_type in ('out_invoice','out_refund'):
				# Cliente
				entry_lines = self.cliente_entry_lines(entry_lines, amount, amount, total_amount_invoice, amount, rec, move_id)
			
			else:
				# Proveedor
				entry_lines = self.proveedor_entry_lines(entry_lines, amount, amount, total_amount_invoice, amount, rec, move_id)
	
		

		asiento_contable = self.env['account.move'].search([('payment_id','=',self.id)])
		asiento_contable.line_ids.unlink()

		asiento_contable.line_ids =  entry_lines



	# Validar *****************************************************************************
	def action_post(self):
		if not self.is_internal_transfer:
			self.generate_entry_payment() 
		# Llamar a la implementación original
		self.create_impuestos_rep()
		res = super(cfdi_account_payment_inherit, self).action_post()
		_logger.info("Se ha ejecutado action_post en account.payment")
		if not self.is_internal_transfer:

			self._reconcile_invoice()
		return res



	def _reconcile_invoice(self):
		# ==== 'inbound' / 'outbound' ==== ./addons17
		
		if self.payment_type in ('inbound', 'outbound'):
			
			for payment in self:
				for docto in payment.documentos_relacionados:

					if docto.importe_pagado > 0 and docto.move_id:

						invoice_lines = docto.move_id.line_ids \
							.filtered(lambda line: not line.reconciled and line.account_id.account_type in ('asset_receivable','liability_payable'))


						if invoice_lines:
							payment_lines = self.line_ids.filtered(lambda line: not line.reconciled  and line.name == docto.move_id.name )

						(invoice_lines + payment_lines).reconcile()
	  
	def validation_timbre(self):
		if self.sustituye_pago == True and (self.pago_sustituye.id == False or self.pago_sustituye.id == None):
			raise ValidationError("No se ha seleccionado el pago a sustituir")

		if self.uuid:
			raise ValidationError("El CFDI ya fue timbrado!!")

		if not self.journal_id.serie:
			raise UserError("El método de pago no  cuenta con una serie configurada")

		if not self.env.user.tz:
			raise UserError("Por favor define una zona horaria en tu perfil")
		
		if not self.formadepagop_id:
			raise UserError("Por favor agregar la forma de pago")

		# Valida que las facturas asignadas tengan uuid para timbrar
		for documento in self.documentos_relacionados:
			if documento.uuid_documento == None or documento.uuid_documento == False:
				raise ValidationError(
					f"No se puede timbrar una pago con facturas no timbradas line{documento.move_id.name}" )

	def _compute_tipocambiop(self):
		for record in self:
			helper_obj = self.env['helper.open']
			helper_obj._calcula_tipo_cambio('account.payment',record.id)

	def get_tax_breakdown(self):
		query = """select name, payment_id, invoice_id, factor_type_id, rate_fee_id, tipo_impuesto_id, proportion, tax_type, sum(base_amount), sum(tax_amount), account_tax_id from
			detail_taxes_rep 
			where payment_id = {}
			group by name, payment_id, invoice_id, factor_type_id, rate_fee_id, tipo_impuesto_id, proportion, tax_type, account_tax_id;
		""".format(self.id)
		self.env.cr.execute(query)
		return self.env.cr.fetchall()

	def create_impuestos_rep(self):
		self.env['detail.taxes.rep'].create_detail_taxes_rep(self)

	def generar_impuestos_dr(self,invoice):
		traslados_dr = []
		retenciones_dr = []
		impuestos_dr = {}


		tax_totals = self.env['detail.taxes.rep'].search([('tax_type','!=',False),('invoice_id','=',invoice.id),('payment_id','=',self.id)])

		if tax_totals:

			if len(tax_totals) > 0:
				for tax in tax_totals:
					
					# consultamos el impuesto
					account_tax_id = self.env['account.tax'].search([('id', '=', tax.account_tax_id.id)],limit=1)
					#verificamos si es traslado
					if account_tax_id.traslado_retenido == "TRAS":					
						trasladosDR ={
							"BaseDR":f"{round(float(tax.base_amount),2)}",
							"ImpuestoDR":f"{account_tax_id.tipo_impuesto_id.c_impuesto}",
							"TipoFactorDR":f"{account_tax_id.tipo_factor_id.tipo_factor}",
							"TasaOCuotaDR": "{:.6f}".format(account_tax_id.tasa_o_cuota_id.valor_maximo),
							"ImporteDR":f"{round(float(tax.tax_amount),2)}",
						}
						traslados_dr.append(trasladosDR)
	  
					if account_tax_id.traslado_retenido == "RET":
						retencionesDR ={
							"BaseDR":f"{round(float(tax.base_amount),2)}",
							"ImpuestoDR":f"{account_tax_id.tipo_impuesto_id.c_impuesto}",
							"TipoFactorDR":f"{account_tax_id.tipo_factor_id.tipo_factor}",
							"TasaOCuotaDR": "{:.6f}".format(account_tax_id.tasa_o_cuota_id.valor_maximo),
							"ImporteDR":f"{abs(round(float(tax.tax_amount),2))}",
						}
						retenciones_dr.append(retencionesDR)
						
			if traslados_dr:
				impuestos_dr["TrasladosDR"] = traslados_dr
			if retenciones_dr:
				impuestos_dr["RetencionesDR"] = retenciones_dr
			return impuestos_dr

	def nodo_documentos_relacionados(self):
		documentos =[]
		# tax_breakdown_tuple = self.get_tax_breakdown()
		for documento in self.documentos_relacionados:

			json_documento = {}
			json_documento["IdDocumento"] = documento.uuid_documento
			json_documento["MonedaDR"] = documento.moneda_dr
			

			# equivalencia DR
			if self.currency_id.name != documento.moneda_dr:		
				json_documento["EquivalenciaDR"] = round((1/documento.tipocambio_dr),10)
			else:		                
				json_documento["EquivalenciaDR"] = '1'
			
			json_documento["NumParcialidad"] =str(documento.num_parcialidad)
			json_documento["ImpSaldoAnt"] = str(round(documento.imp_saldo_ant,2))
			json_documento["ImpPagado"] = str(round((documento.importe_pagado),2))
			json_documento["ImpSaldoInsoluto"] = str(abs(round(documento.imp_saldo_insoluto,2)))
			impuestos_dr = self.generar_impuestos_dr(documento.move_id)
			
			if impuestos_dr :
				json_documento["ObjetoImpDR"] = "02"
				json_documento["ImpuestosDR"] = impuestos_dr

			else:
				json_documento["ObjetoImpDR"] = "01"
			documentos.append(json_documento)

		return documentos

	# def get_campos_pdf(self):
	# 	open_pdf_color = self.env['ir.config_parameter'].sudo().get_param('open-facturacion.open_cfdi_color')
	# 	campos_pdf = {
	# 		"tipoComprobante": 'Comprobante de Pago',
	# 		"Comentarios": "",#self.communication no hay campo
	# 		"calleEmisor": self.company_id.street  or "",
	# 		"noExteriorEmisor":self.company_id.street2  or "",
	# 		"noInteriorEmisor":self.company_id.street2  or "",
	# 		"coloniaEmisor":self.company_id.city or "",
	# 		"codigoPostalEmisor":self.company_id.zip  or "",
	# 		"estadoEmisor":self.company_id.state_id.name or "",
	# 		"paisEmisor":self.company_id.partner_id.country_id.name,
	# 		# #######################################################Receptor
	# 		"calleReceptor": self.partner_id.street  or "",
	# 		"noExteriorReceptor":self.partner_id.numero_ext  or "",
	# 		"noInteriorReceptor":self.partner_id.numero_int  or "",
	# 		"coloniaReceptor":self.partner_id.colonia  or "",
	# 		"codigoPostalReceptor":self.partner_id.zip  or "",
	# 		"municipioReceptor":self.partner_id.municipio  or "",
	# 		"estadoReceptor":self.partner_id.state_id.name or "",
	# 		"paisReceptor": self.partner_id.country_id.name or "",
	# 		'color': open_pdf_color,
	# 		}        
	# 	return campos_pdf

	def generar_timbre(self):

		lista_conceptos = []
		complemento=[]
		
		# self.validation_timbre()

		helper_obj = self.env['helper.open']
		conf = self.env['api.configuration'].sudo().search([('id', '!=', 0)],limit=1)
		conf.validar_usuario()

		complemento.append({
			"Pagos20": {
				"Version": "2.0",
				"Pago": [{
					"FechaPago": self.env['helper.open'].format_date_t(self.date),
					"FormaDePagoP": str(self.formadepagop_id.c_forma_pago),
					"MonedaP": str(self.currency_id.name),
					"Monto": str(round(self.amount,2)),
					"DoctoRelacionado": self.nodo_documentos_relacionados()
				}],
			}
		})
		

		# ---------------------- Datos bancarios VOLVER REVISAR -------------------
		if self.no_operacion:
			complemento[0]['Pagos20']['Pago'][0]['NumOperacion']  = self.no_operacion
		if self.rfc_emisor_cta_ord and self.formadepagop_id.c_forma_pago in ['99','29','28','06','05','04','03','02']:
			complemento[0]['Pagos20']['Pago'][0]['RfcEmisorCtaOrd'] = self.rfc_emisor_cta_ord            
		if self.nom_banco_ord_ext_id and self.partner_id.vat ==  "XEXX010101000" and self.formadepagop_id.c_forma_pago in ['29','29','04','03','02'] or self.nom_banco_ord_ext_id and  self.formadepagop_id.c_forma_pago == '99':
			complemento[0]['Pagos20']['Pago'][0]['NomBancoOrdExt']  = self.nom_banco_ord_ext_id.banco.c_nombre
		if self.bank_account_ordenante and self.formadepagop_id.c_forma_pago in ['99','29','28','06','05','04','03','02']:
			complemento[0]['Pagos20']['Pago'][0]['CtaOrdenante'] = self.bank_account_ordenante                                   
		if self.rfc_emisor_cta_ben and self.formadepagop_id.c_forma_pago in ['99','29','28','05','04','03','02']:
			complemento[0]['Pagos20']['Pago'][0]['RfcEmisorCtaBen'] = self.rfc_emisor_cta_ben      
		if self.bank_account_beneficiario and self.formadepagop_id.c_forma_pago in ['99','29','28','05','04','03','02']:
			complemento[0]['Pagos20']['Pago'][0]['CtaBeneficiario'] = self.bank_account_beneficiario            

		# ---------------------------------------------------------------------------------------------
		

		# REVISAMOS SI LA MONEDA ES DIFERENTE DE MXN
		if complemento[0]["Pagos20"]["Pago"][0]["MonedaP"] != 'MXN':
				complemento[0]["Pagos20"]["Pago"][0]["TipoCambioP"] = f"{round(self.tipocambiop,self.decim)}"
		else:
				complemento[0]["Pagos20"]["Pago"][0]["TipoCambioP"] = "1"

		# Estructura Json
		
		data = self.env['cfdi.nodes'].get_comprobante(self.journal_id.serie,str(self.name),
			self.env['helper.open'].format_date_t(fields.Date.context_today(self)),
			"03","XXX","P",False,self.env.user.company_id.zip,0)
		
		
		lista_conceptos.append(self.env['cfdi.nodes'].get_conceptos('Pago','P'))
		
		data['Comprobante']['SubTotal'] = 0
		data['Comprobante']['Total'] = 0
		data['Comprobante']['Exportacion'] = "01"
		data['Comprobante']['Emisor'] = self.env['cfdi.nodes'].get_emisor(self.env.company)
		data['Comprobante']['Receptor'] = self.env['cfdi.nodes'].get_receptor(self.partner_id,'P')
		data['Comprobante']['Conceptos'] = lista_conceptos
		data['Comprobante']['Complemento'] = complemento
		data['CamposPDF'] = helper_obj.get_campos_pdf(self, 'P')
		data['logo'] = self.env['helper.open'].get_logo()
		
		#Si el codigo postal es foraneo ponemos el de la empresa.
		if self.partner_id.country_id.code != 'MX':
			if not self.es_factoraje: # SE MODIFICA SOLO SI NO ES FACTORAJE DE LO CONTRARIO DEBE SER EL DEL BANCO
				data["Comprobante"]["Receptor"]["DomicilioFiscalReceptor"] = self.env.user.company_id.zip

		# CFDIRelacionados (Para reemplazo de pagos)
		if self.sustituye_pago == True:
			data["Comprobante"]["CfdiRelacionados"] = self.env['cfdi.nodes'].get_cfdi_relacionados(
				"04",
				[self.pago_sustituye.uuid],
			)

			# Actualiza el otro a Reemplazado
			self.pago_sustituye.message_post(body=f"Reemplazado a {self.name}")	

		if self.debug_payment:
			self.get_json_data(data)
			return True

		_logger.warning(data)
		response = helper_obj.timbrarXMLconJSON(data,"cuarzo20p",conf)

		_logger.warning(response)
		
		if '__values__' in response['result']:
			if response['result']['__values__']['code'] == '200':
				data = json.loads(response['result']['__values__']['data'])
				xml = xmltodict.parse(data['XML'])
				fecha_timbrado = xml.get('cfdi:Comprobante',False).get('cfdi:Complemento', False).get('tfd:TimbreFiscalDigital',False).get('@FechaTimbrado',False)
		else:
			if response['code'] == '200':
				# Suponiendo que response['result'] es la cadena XML que has recibido
				xml_response = response['result']
				try:
					# Decodificar el contenido del return
					start = xml_response.find('<return>') + len('<return>')
					end = xml_response.find('</return>')
					encoded_xml = xml_response[start:end]

					# Convertir entidades HTML a texto
					decoded_xml = html.unescape(encoded_xml)

					# Parsear el XML
					root = ET.fromstring(decoded_xml)

					# Buscar la fecha de timbrado
					fecha_timbrado = root.find('FechaTimbrado').text

				except ET.ParseError as e:
					_logger.warning(f"Error al parsear XML: {e}")
				except Exception as e:
					_logger.warning(f"Se produjo un error: {e}")

		uuid = response['pdfData']['uuid']
		pdf_data = response['pdfData']['result']
		result_xml = response['resultXml']
		
		self.xml_file = result_xml
		self.uuid = uuid
		self.timbrada = "Timbrada"
		self.fecha_timbrado = fecha_timbrado.split("T")[0]
		# if not test:
		xml_file = f"{uuid}.xml"
		pdf_filename = f"{uuid}.pdf"
		self.env['helper.open'].attatchment_xml(xml_file,result_xml.encode(),'account.payment',self)
		self.env['helper.open'].attatchment_pdf(pdf_filename,pdf_data,'account.payment',self)
		# else:
		#     raise ValidationError(response['__values__']['message'])
		return True   

	# Generar documeto del json enviado a timbrar
	def get_json_data(self, json_info):
		# Convierte el JSON proporcionado en una cadena JSON formateada.
		json_data = json.dumps(json_info, indent=4)
		# Crea un objeto BytesIO para manejar el contenido del archivo en memoria.
		file_content = io.BytesIO()
		# Escribe la cadena JSON codificada en UTF-8 en el objeto BytesIO.
		file_content.write(json_data.encode('utf-8'))
		# Restablece el puntero del archivo a la posición inicial para poder leerlo desde el principio.
		file_content.seek(0)
		# Codifica el contenido del archivo en base64, lo que es necesario para almacenar archivos binarios en Odoo.
		file_content_base64 = base64.b64encode(file_content.getvalue())
		# Define el nombre del archivo que se va a adjuntar, utilizando el nombre del objeto actual.
		attachment_name = f'pago_{self.name}.json'
		# Crea un nuevo registro de adjunto en el modelo 'ir.attachment' con el contenido JSON.
		self.env['ir.attachment'].create({
			'name': attachment_name,  # Nombre del archivo adjunto.
			'type': 'binary',         # Tipo de adjunto, en este caso binario.
			'datas': file_content_base64,  # Contenido del archivo en base64.
			'res_model': 'account.payment',  # Modelo relacionado con el adjunto.
			'res_id': self.id,        # ID del registro relacionado.
			'mimetype': 'application/json'  # Tipo MIME del archivo, en este caso JSON.
		})

#*************************Reimprimir pago***************************************************
	def reprint_pdf(self):
		"""
		Reimprime el PDF de un pago a partir del XML adjunto.
		
		Raises:
			UserError: Si no se encuentra el archivo XML adjunto
		"""
		try:
			# Buscar adjuntos XML del pago
			xml_attachment = self._find_xml_attachment()
			print('************_find_xml_attachment******_find_xml_attachment')
			if not xml_attachment:
				raise UserError("Para reimprimir necesitas tener adjunto el Archivo XML")
			
			# Regenerar PDF desde el XML
			self._regenerate_pdf_from_xml(xml_attachment.datas)
			print('************_regenerate_pdf_from_xml******_regenerate_pdf_from_xml')
		except Exception as e:
			_logger.error(f"Error al reimprimir PDF para pago {self.id}: {str(e)}")
			raise UserError(f"No se pudo reimprimir el PDF: {str(e)}")

	def _find_xml_attachment(self):
		"""
		Busca el archivo XML adjunto al pago
		
		Returns:
			ir.attachment: Primer archivo XML encontrado o None
		"""
		attachments = self.env['ir.attachment'].sudo().search([
			('res_model', '=', 'account.payment'),
			('res_id', '=', self.id)
		])
		
		for attachment in attachments:
			if attachment.mimetype == 'application/xml' or attachment.name.endswith('.xml'):
				return attachment
		return None

	def _regenerate_pdf_from_xml(self, xml_data):
		"""
		Regenera el PDF a partir de los datos XML
		
		Args:
			xml_data (bytes): Datos del XML en base64
		"""
		try:
			# Decodificar y formatear XML
			xml_string = base64.b64decode(xml_data).decode('utf-8')
			formated_xml = xml_string.replace('"', '\"')
			
			# Obtener logo de la compañía
			if not self.company_id.logo:
				raise UserError("La compañía no tiene logo configurado")
			logo = self.company_id.logo.decode("utf-8")
			
			# Preparar datos para el PDF
			helper_obj = self.env['helper.open']
			data = helper_obj.get_campos_pdf(self, 'P')
			open_pdf_color = self.env['ir.config_parameter'].sudo().get_param('open-facturacion.open_cfdi_color')
			
			# Construir payload para reimpresión
			data_xml = {
				'xml': formated_xml,
				'plantilla': "cuarzo20p",
				'logoB64': logo,
				'color': open_pdf_color,
			}
			data_xml.update(data)
			
			# Generar nuevo PDF
			response = helper_obj.reprint_cfdi(data_xml)
			if not response or 'uuid' not in response or 'result' not in response:
				raise UserError("Respuesta inválida del servicio de reimpresión")
			
			# Crear nuevo adjunto
			uuid=response['uuid']
			helper_obj.create_attachment(filename = uuid, filedata=response['result'], model="account.payment", res_id=self.id, file_type='pdf', operation='standard', uuid=uuid)

		except Exception as e:
			_logger.error(f"Error al regenerar PDF: {str(e)}")
			raise

	@api.onchange('uuid_manual')
	def _onchange_uuid(self):
		"""
		Actualiza el campo 'timbrada' basado en el uuid modificado.
		"""
		helper_obj = self.env['helper.open']
		if helper_obj.validar_uuid_en_campo('uuid_manual', self) == True:
			self.timbrada = "Timbrada"
			self.uuid = self.uuid_manual
	
	@api.constrains('uuid_manual')
	def _check_uuid_manual(self):
		for record in self:
			if record.uuid_manual and record.env['helper.open'].validar_uuid_en_campo('uuid_manual', record):
				record.write({
					'timbrada': "Timbrada",
					'uuid': record.uuid_manual
				})