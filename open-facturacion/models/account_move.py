# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET
from datetime import datetime
import html

import xmltodict
import logging
import base64
import json
import io

_logger = logging.getLogger(__name__)

class cfdi_account_move_inherit(models.Model):
	_inherit = 'account.move'

	#Rate
	@api.depends('currency_id', 'company_id.currency_id')
	def _compute_not_company_currency(self):
		for rec in self:
			rec.not_company_currency = rec.currency_id and rec.currency_id != rec.company_id.currency_id

	#Rate
	@api.depends('currency_id', 'not_company_currency', 'use_custom_rate', 'invoice_date')
	def _compute_currency_rate(self):
		for rec in self:
			rate = rec.currency_id.with_context(data=rec.invoice_date).rate
			rec.currency_rate = 1 / (rate or rec.currency_id.rate)

	#Rate
	@api.depends('line_ids.debit', 'line_ids.credit', 'line_ids.currency_id', 'line_ids.amount_currency',
		'line_ids.amount_residual', 'line_ids.amount_residual_currency', 'line_ids.payment_id.state',
		'custom_rate','use_custom_rate')
	def _compute_amount(self):
		for move in self:
			super(cfdi_account_move_inherit, move.with_context(
				use_custom_rate=move.use_custom_rate,
				custom_rate=move.custom_rate))._compute_amount()

	#Rate
	def _compute_amount_total_company_currency(self):
		for rec in self:
			amount_total = rec.amount_total if rec.amount_total else 0.00
			custom_rate = rec.currency_rate if rec.currency_rate else 0.00
			if rec.use_custom_rate:
				custom_rate = rec.custom_rate if rec.custom_rate else 0.00
			if rec.not_company_currency:
				rec.amount_total_company_currency = amount_total * custom_rate
			else:
				rec.amount_total_company_currency = amount_total

	#*****Rate*****
	not_company_currency = fields.Boolean(string='TC Definido Por Usuario', compute='_compute_not_company_currency')
	use_custom_rate = fields.Boolean(string='TC Usuario', readonly=True, states={'draft': [('readonly', False)]})
	currency_rate = fields.Float(string='TC Sistema',compute='_compute_currency_rate', digits=(12, 6), readonly=True, store=True, help="Tipo de cambio de esta Factura")
	custom_rate = fields.Float(string='TC Usuario', digits=(12, 6))
	amount_total_company_currency = fields.Float(string="Cantidad en Moneda de la Empresa", compute='_compute_amount_total_company_currency')
	#*****Cancelación*****
	motive_cancelation = fields.Many2one(comodel_name='cfdi.motivos_cancelacion', string='Motivo de cancelación')
	motive_flag = fields.Boolean(string='')
	account_invoice_id = fields.Many2one(comodel_name='account.move', string='Factura nueva',index=True)
	fac_estatus_cancelacion = fields.Char("Estatus Cancelación", default="", copy=False)
	estatus_cancelacion = fields.Char(string='Estado de cancelacion', copy=False)
	mensaje_cancelacion = fields.Char(string='Mensaje de cancelacion', copy=False)
	#*****Emisor*****
	rfc_emisor = fields.Char(string='RFC Emisor', default= lambda self: self.env.user.company_id.vat)
	regimen_emisor = fields.Many2one(comodel_name='account.fiscal.position',string='Regimen Fiscal',)
	compania_calle = fields.Char(string='Calle', readonly=True, default=lambda self: self.env.user.company_id.street)
	compania_ciudad = fields.Char(string='Ciudad', readonly=True, default=lambda self: self.env.user.company_id.city)
	compania_estado = fields.Char(string='Estado', readonly=True, default=lambda self: self.env.user.company_id.state_id.name)
	compania_pais = fields.Char(string='Pais', readonly=True, default=lambda self: self.env.user.company_id.country_id.name)
	compania_zip = fields.Char(string='CP', readonly=True, default=lambda self: self.env.user.company_id.zip)
	#*****Receptor*****
	rfc_cliente_factura = fields.Char(string='RFC Receptor')
	regimen_receptor = fields.Many2one(comodel_name='account.fiscal.position', string='Regimen Fiscal')
	street_receptor = fields.Char(string = 'Calle', related='partner_id.street')
	city_receptor = fields.Char(string = 'Ciudad', related='partner_id.city')
	state_id_receptor = fields.Char(string = 'Estado', related='partner_id.state_id.name')
	zip_receptor = fields.Char(string = 'CP', related='partner_id.zip')
	country_id_receptor = fields.Char(string = 'Pais', related='partner_id.country_id.name')
	uso_cfdi_id = fields.Many2one('cfdi.uso_cfdi', string='Uso CFDI')
	forma_pago_id = fields.Many2one('cfdi.forma_pago', string='Forma Pago')
	metodo_pago_id = fields.Many2one('cfdi.metodo_pago', string='Metodo de pago')
	#*****Timbrado*****
	uuid = fields.Char(string="UUID",copy=False, tracking=True)
	fecha_timbrado = fields.Char(string="Fecha de Timbrado",copy=False, tracking=True)
	fac_timbrada = fields.Char('CFDI', default="Sin Timbrar", copy=False, tracking=True)
	xml_file = fields.Char('archivo xml',copy=False)
	fac_folio = fields.Char('Folio CFDI', copy=False)
	fac_serie = fields.Char('Serie CFDI', copy=False)
	#*****Global*****
	is_global_invoice = fields.Boolean(string='Es Factura Global?', default = False)
	c_meses = fields.Many2one(comodel_name='cfdi.c_meses', string='Meses',copy=False)
	c_periodicidad = fields.Many2one(comodel_name='cfdi.c_periodicidad', string='Periodicidad',copy=False)
	year = fields.Integer(string='Año')
	#*****realcionados*****
	tipo_de_relacion_id = fields.Many2one('cfdi.tipo_relacion', string='Tipo de Relacion')
	id_partner = fields.Integer(compute='compute_id_partner')
	invoice_relacionados = fields.Many2many('account.move', 'cfdisrelacionados', 'field_1', 'field_2', string='Documentos relacionados') 
	cfdi_relacionados = fields.Char(string='CFDI Relacionados')
	#*****debug*****
	debug_invoice = fields.Boolean(string='Generar Json',default=False)
	#*****otros*****
	observaciones = fields.Text(string='Observaciones')
	serie_id = fields.Char(string='Serie CFDI', related='journal_id.serie',  store=True)
	discount_round = fields.Boolean(string="Redondeo Descuento SAT", help="Descuento que redonde al tercer digito, si es 5 o menor redondea hacia abajo de lo contrario hacia arriba",default=True)

	#TODO se genrara una tarea solo para esto
	# impuestos_locales = fields.Many2many(comodel_name='account.tax', string='impuestos')
	# local_tax_by_group = fields.Binary(string="Impuestos", compute='_compute_local_tax_by_group')

	#Rate
	def _inverse_amount_total(self):
		for move in self:
			super(cfdi_account_move_inherit, move.with_context(
				use_custom_rate=move.use_custom_rate,
				custom_rate=move.custom_rate))._inverse_amount_total()

	#  No existe en odoo17
	# @api.onchange('date', 'currency_id', 'use_custom_rate')
	# def _onchange_currency(self):
	# 	currency = self.currency_id or self.company_id.currency_id
    
	# 	if self.env.context.get('default_custom_rate'):
	# 		self.custom_rate = self.env.context.get('default_custom_rate')
	# 	else:
	# 		self.custom_rate = 1 / self.currency_id.with_context(data=self.invoice_date).rate

	# 	if self.is_invoice(include_receipts=True):
	# 		for line in self._get_lines_onchange_currency():
	# 			line.currency_id = currency
	# 			line._onchange_currency()
	# 	else:
	# 		for line in self.line_ids:
	# 			line._onchange_currency()
				
	# 	#Ya no existe en odoo17 _onchange_currency() 
	# 	# super(cfdi_account_move_inherit, self.with_context(
	# 	# 		use_custom_rate=self.use_custom_rate,
	# 	# 		custom_rate=self.custom_rate))

	@api.onchange('journal_id')
	def _onchange_journal_id(self):
		if not self.use_custom_rate and self.journal_id:
			self.currency_id = self.journal_id.currency_id.id or self.journal_id.company_id.currency_id.id

	# Los metodos _onchange_price_subtotal y _recompute_dynamic_lines
	# No existen en odoo17
	# @api.onchange('custom_rate')
	# def onchange_custom_rate(self):
	# 	self.invoice_line_ids._onchange_price_subtotal()
	# 	self._recompute_dynamic_lines(recompute_all_taxes=True)

	@api.depends('partner_id')
	def compute_id_partner(self):
		if self.partner_id:
			self.id_partner = self.env['res.partner'].search([('id','=', self.partner_id.id)]).id
		else:
			self.id_partner = 0

	# account.move
	def check_address(self, partner_id):
		text=''
		if partner_id.street:
			text+=f'Calle: {partner_id.street}'
		if partner_id.numero_ext:
			text+=f', N°: {partner_id.numero_ext}'
		if partner_id.numero_int:
			text+=f'-{partner_id.numero_int}'
		text+='\n'
		if partner_id.street2:
			text+=f'Calle # 2: {partner_id.street2}'
		if partner_id.colonia:
			text+=f', Colonia: {partner_id.colonia}'
		if partner_id.zip:
			text+=f', CP: {partner_id.zip}'
		text+='\n'
		if partner_id.municipio:
			text+=f'Municipio: {partner_id.municipio}'
		if partner_id.city:
			text+=f', Ciudad: {partner_id.city}'
		if partner_id.state_id:
			text+=f', Estado: {partner_id.state_id.name}'
		if partner_id.country_id:
			text+=f', País: {partner_id.country_id.name}'
		return text
		
	@api.onchange('metodo_pago_id')
	def validationPPD(self):
		if self.metodo_pago_id.c_metodo_pago == 'PPD':
			self.forma_pago_id = self.forma_pago_id.search([('c_forma_pago','=','99')],limit=1).id or False
		elif self.metodo_pago_id.c_metodo_pago == 'PUE' and self.forma_pago_id.c_forma_pago == '99':
			self.forma_pago_id = False
			return {
				'warning': {
					'title': 'Advertencia',
					'message': 'No puedes seleccionar la forma de pago 99 cuando el método de pago es PUE.',
				}
			}
	@api.onchange('uuid')
	def onchange_uuid(self):
		if self.uuid:
			self.fac_timbrada ='Timbrada'
	@api.onchange('motive_cancelation')
	def _onchange_motive_cancelation(self):
		if self.motive_cancelation.c_motivo in ['01','04']:
			self.motive_flag = True
			self.account_invoice_id = None
		else:
			self.motive_flag = False
			self.account_invoice_id = None
   
	@api.model
	def create(self, vals):

		result =  super(cfdi_account_move_inherit, self).create(vals)

		result.rfc_cliente_factura = result.partner_id.vat
		result.metodo_pago_id = result.partner_id.metodo_pago_id.id
		result.uso_cfdi_id = result.partner_id.uso_cfdi_id.id
		result.forma_pago_id = result.partner_id.forma_pago_id.id
		result.regimen_receptor = result.partner_id.property_account_position_id.id
		result.rfc_cliente_factura = result.partner_id.vat
  
		return result
    
	@api.onchange('partner_id')
	def _onchange_rfc_emisor(self):
		if self.partner_id.vat == False:
			return
		else:
			self.rfc_cliente_factura = self.partner_id.vat
			self.metodo_pago_id = self.partner_id.metodo_pago_id.id
			self.uso_cfdi_id = self.partner_id.uso_cfdi_id.id
			self.forma_pago_id = self.partner_id.forma_pago_id.id
			self.regimen_receptor = self.partner_id.property_account_position_id.id

		if self.partner_id.vat == 'XAXX010101000':
			self.is_global_invoice = True 
			uso_cfdi = self.env['cfdi.uso_cfdi'].search([('c_uso_cfdi','=','S01')])
			self.uso_cfdi_id = uso_cfdi.id
		else:
			self.is_global_invoice = False 
			self.uso_cfdi_id = self.partner_id.uso_cfdi_id.id

	def get_json_data(self, json_info):

		json_data = json.dumps(json_info, indent=4)
		file_content = io.BytesIO()
		file_content.write(json_data.encode('utf-8'))
		file_content.seek(0)

		file_content_base64 = base64.b64encode(file_content.getvalue())
		attachment_name = f'factura_{self.name}.json'
		self.env['ir.attachment'].create({
			'name': attachment_name,
			'type': 'binary',
			'datas': file_content_base64,
			'res_model': 'account.move',
			'res_id': self.id,
			'mimetype': 'application/json'
		})

	#Boton
	def status_folio(self, all_records=False):
		helper = self.env['helper.open']
		conf = self.env['api.configuration'].sudo().search([('id', '!=', 0)], limit=1)
		conf.validar_usuario()
		if all_records:
			invoice_ids = self.env['account.move'].search([('state', '=', 'cancel')])
			for invoice in invoice_ids:
				if not invoice.uuid:
					continue
				response = helper.status_invoice(
					invoice.uuid,
					invoice.rfc_emisor,
					invoice.rfc_cliente_factura,
					invoice.amount_total,
				)
				_logger.warning("REPONSE DE ESTATUS FACTURA")
				_logger.warning(response)
				vals = invoice.get_vals_response(response)
				invoice.write(vals)
		else:
			if not self.uuid:
				raise UserError(_("No hay UUID para consultar el estatus del folio."))
			response = helper.status_invoice(
				self.uuid,
				self.rfc_emisor,
				self.rfc_cliente_factura,
				self.amount_total,
			)
			_logger.warning("REPONSE DE ESTATUS FACTURA")
			_logger.warning(response)
			if response:
				vals = self.get_vals_response(response)
				self.write(vals)

	def get_vals_response(self, response):
		vals = {}
		if not response:
			return vals
		api_values = self.env['helper.open']._extract_api_values(response)
		if not api_values:
			return vals
		if 'Estado' in api_values:
			vals['fac_estatus_cancelacion'] = api_values['Estado']
			if api_values['Estado'] != 'No Encontrado':
				es_cancelable = api_values.get('EsCancelable', '')
				vals['mensaje_cancelacion'] = (
					f"La Factura es {es_cancelable} y se encuentra en estado {api_values['Estado']}"
				)
		if 'EstatusCancelacion' in api_values:
			vals['estatus_cancelacion'] = api_values['EstatusCancelacion']
		return vals
	
	# def get_campos_pdf(self ,tipo_cfdi_name):
	# 	# observaciones + condiciones

	# 	open_pdf_color = self.env['ir.config_parameter'].sudo().get_param('open-facturacion.open_cfdi_color')
	# 	observaciones_factu = ""

	# 	if self.narration:
	# 		narration = BeautifulSoup(self.narration,features="lxml")

	# 		if narration.get_text():
	# 			observaciones_factu =f"{narration.get_text()}-{self.observaciones}"
	# 		else:
	# 			observaciones_factu =self.observaciones
    
	# 	elif not self.observaciones:
	# 		observaciones_factu = "Ninguno"

	# 	domicilio_receptor = f"{self.partner_id.street  or ''} {self.partner_id.numero_ext  or ''} {self.partner_id.numero_int or ''} {self.partner_id.colonia  or ''} {self.partner_id.municipio  or ''} {self.partner_id.state_id.name or ''} {self.partner_id.country_id.name  or ''}"
	# 	# domicilio_receptor = f"{self.partner_id.street  or ''}"
	# 	CamposPDF={
	# 		"tipoComprobante": tipo_cfdi_name, #Emisor
	# 		"Comentarios": observaciones_factu or "Ninguno",
	# 		"calleEmisor": self.compania_calle  or "",
	# 		"noExteriorEmisor":self.company_id.street2  or "",
	# 		"noInteriorEmisor":self.company_id.street2  or "",
	# 		"coloniaEmisor":self.compania_ciudad or "",
	# 		"codigoPostalEmisor":self.company_id.zip  or "",
	# 		"estadoEmisor":self.compania_estado or "",
	# 		"paisEmisor":self.company_id.partner_id.country_id.name  or "",
	# 		# RECEPTOR
	# 		# "paisReceptor":self.partner_id.country_id.name  or "",
			
   	# 		"calleReceptor": domicilio_receptor or "",
	# 		# "noExteriorReceptor":self.partner_id.numero_ext  or "",
	# 		# "noInteriorReceptor":self.partner_id.numero_int  or "",
	# 		# "coloniaReceptor":self.partner_id.colonia  or "",
	# 		"codigoPostalReceptor":self.partner_id.zip  or "",
	# 		# "municipioReceptor":self.partner_id.municipio  or "",
	# 		# "estadoReceptor":self.partner_id.state_id.name or "",
	# 		"color": open_pdf_color,
	# 	}
	# 	direccion_entrega = bool(self.env['ir.config_parameter'].sudo().get_param('open-facturacion.direccion_entrega'))
	# 	if direccion_entrega:
	# 		etiquetas = [
	# 			{
	# 				"nombre" : "Dirección de entrega", 
	# 				"valor" : self.check_address(self.partner_shipping_id)
	# 			}
	# 		]
	# 		CamposPDF['etiquetas'] = etiquetas
	# 	return CamposPDF

	def validaciones(self,tipo_cfdi,tipo_cfdi_name):
		if self.xml_file:
			raise UserError(_("Esta factura ya tiene un xml de timbrado"))
		if not self.serie_id:
			raise UserError(_("No se encontró el número de serie"))
		if not tipo_cfdi and  not tipo_cfdi_name:
			raise UserError(_("No se recibio tipo de cfdi para ser timbrado"))
		if self.uuid:
			raise UserError("La factura ya ha sido previamente timbrada")

	# Boton
	def descargar_factura_pdf(self):
		return self.env['helper.open'].download_file_cfdi(self,'account.move','application/pdf',self.uuid)

	# Boton
	def descargar_factura_xml(self):
		return self.env['helper.open'].download_file_cfdi(self,'account.move','application/xml',self.uuid)


	def make_acuse_cancelation(self, accuse_xml = False):
		try:
			conf = self.env['api.configuration'].sudo().search([])
			if not accuse_xml:
				accuse_xml = self.env['ir.attachment'].search([('res_id','=',self.id),('res_model','=','account.move'),('name','=',f"{self.uuid}_acuse.xml")], limit = 1)
			response = self.env['helper.open'].get_acuse_pdf(self.company_id.logo.decode("utf-8"),self.env.user.company_id.color_cfdi,accuse_xml.datas,conf)
			self.env['helper.open'].attatchment_pdf(f"{self.uuid}_acuse.pdf",response.get('result'),'account.move',self)        
		except Exception as error:
			self.message_post(body= f"Ocurrio un error al momento de obtener el acuse {error} ")

	def save_acuse(self, response):
		try:
			api_values = self.env['helper.open']._extract_api_values(response)
			if not api_values or not api_values.get('data'):
				return False
			dict_data = json.loads(api_values.get('data'))
			acuse = dict_data.get('acuse')
			uuid = dict_data.get('uuid')
			uuid = list(uuid.keys())[0]
			do_attach_xml = self.env['helper.open'].attatchment_xml(f"{uuid}_acuse.xml",acuse.encode(),'account.move',self)
			return do_attach_xml
		except Exception as error:
			self.message_post(body= f"Ocurrio un error al momento de guardar el acuse {error} ")
			return False

	# Boton
	def open_cancel(self):
		"""Cancelación contable; si hay CFDI timbrado, cancela ante SAT primero."""
		if self.fac_timbrada == 'Sin Timbrar' or not self.uuid:
			self.button_cancel()
			return
		self.cancelar_factura_timbrada()
	
	#TODO SE COMENTA LA FUNCIÓN PARA USAR LA DE LA FACTURACIÓN 15  UNA VEZ SE HAGA LA MOFICACIÓN EN EL API SE USARÁ NUEVAMENTE 
	# def cancelar_factura_timbrada(self):
	# 	# FIXME Generar una función que revise que no tenga pagos la factura
	# 	if self.uuid:
	# 		conf = self.env['api.configuration'].sudo().search([],limit=1)
	# 		if not self.motive_cancelation:
	# 			raise UserError("Establece un motivo de cancelación si es el 01 recuerdad relacionar con la nueva factura esta")
	# 		# FIXME.- Verificar que verique su contraparte con pagos   
	# 		cfdi_relacionado = ""
	# 		if self.account_invoice_id:
	# 			cfdi_relacionado = self.account_invoice_id.uuid        
	# 		response = self.env['helper.open'].cancel_cfdi(self.uuid,self.rfc_emisor,self.rfc_cliente_factura,self.amount_total,conf,self.motive_cancelation.c_motivo,cfdi_relacionado)
	# 		_logger.warning("RESPONSE DE CANCELACION-----------------")
	# 		_logger.warning(response)                                                                                                                                                                                                                                                           
	# 		if response['result']['__values__']['code'] in ('201,202'):
	# 			vals = self.get_vals_response(response)
	# 			vals['fac_timbrada'] = "Timbre Cancelado"
	# 			acuse_xml = self.save_acuse(response)
	# 			self.make_acuse_cancelation(acuse_xml)
	# 			self.write(vals)
	# 			self.button_draft() # natural
	# 			self.button_cancel() # natural
	# 		else:
	# 			raise UserError(response['result']['__values__']['message'])
	# 	else:
	# 		self.button_draft() # natural
	# 		self.button_cancel() # natural
	

	def cancelar_factura_timbrada(self):
		#TODO SE USA ESTA FUNCIÓN MIENTRAS SE HACE LA MODIFICACIÓN EN EL API.  POSTERIORMENTE SE ELIMINARÁ ESTE MÉTODO Y SE USARÁ EL MÉTODO DE ARRIBA CON EL NUEVO APO
		if self.uuid:
			if not self.motive_cancelation:
				raise UserError("Establece un motivo de cancelación si es el 01 recuerdad relacionar con la nueva factura esta")
			# FIXME.- Verificar que verique su contraparte con pagos   
			cfdi_relacionado=""
			if self.account_invoice_id:
				cfdi_relacionado = self.account_invoice_id.uuid
			else:
				cfdi_relacionado = ""            
			helper = self.env['helper.open']
			response = helper.cancel_invoice15(
				self.uuid,
				self.rfc_emisor,
				self.rfc_cliente_factura,
				self.amount_total,
				self.motive_cancelation.c_motivo,
				cfdi_relacionado,
			)
			_logger.warning("RESPONSE DE CANCELACION-----------------")
			_logger.warning(response)
			parsed = helper.ensure_cancel_accepted_or_raise(response)
			vals = {'fac_timbrada': 'Timbre Cancelado'}
			if parsed.get('is_already_cancelled'):
				vals['mensaje_cancelacion'] = parsed.get('message') or _(
					'El CFDI ya estaba cancelado en el SAT; se actualizó el registro en Odoo.'
				)
				self.message_post(body=vals['mensaje_cancelacion'])
			else:
				acuse_xml = self.save_acuse(response)
				if acuse_xml:
					self.make_acuse_cancelation(acuse_xml)
			status_vals = self.get_vals_response(response)
			vals.update(status_vals)
			self.write(vals)
			self.button_cancel()
		else:
			self.button_cancel()

	def validar_campos(self):
		if self.xml_file:
			raise UserError(_("Esta factura ya tiene un xml de timbrado"))
		if not self.serie_id:
			raise UserError(_("No se encontró el número de serie"))
		if self.uuid:
			raise UserError("La factura ya ha sido previamente timbrada")
		# No esta en pruebas
		if self.rfc_cliente_factura == False or self.rfc_cliente_factura ==  None:
				raise ValidationError("FACT004 : Hay campos en el cliente %s sin informacion requerida para Timbrar: no tiene ningun RFC asignado(RFC Ventas en General), favor de asignarlo primero" % (self.partner_id.name))
		if self.partner_id.email == False:
			raise ValidationError("FACT004 : Hay campos en el cliente %s sin informacion requerida para Timbrar: no tiene asignado ningun Correo Electronico, favor de asignarlo primera" % (self.name))
		#Validacionciones Atributos de Factura
		if self.forma_pago_id.descripcion == False:
			raise ValidationError("FACT004 :  Hay campos en esta factura sin informacion requerida para Timbrar: La forma de pago no ha sido asignada")
		# if self.codigo_postal_id.c_estado == False:
		#     raise ValidationError("FACT004 :  Hay campos en esta factura sin informacion requerida para Timbrar: xpedicion no ha sido asignada")
		if self.metodo_pago_id.descripcion == False:
			raise ValidationError("FACT004 :  Hay campos en esta factura sin informacion requerida para Timbrar: El método de pago no ha sido asignada")
		
		if self.uso_cfdi_id.descripcion == False:
			raise ValidationError("FACT004 :  Hay campos en esta factura sin informacion requerida para Timbrar: el Uso de CFDI no ha sido asignado")

		self._validar_cfdi_relacionados()

		#Valida los datos Fiscales de la Compañia
		if self.env.user.company_id.vat == False:
			raise ValidationError("Error de Validacion : La compania %s no tiene ningun RFC asignado, favor de asignarlo primero" % (self.env.user.company_id.name))
		
		for invoice in self:
			if invoice.move_type in ('in_invoice', 'in_refund') and invoice.reference:
				if self.search([('move_type', '=', invoice.move_type), ('reference', '=', invoice.reference), ('company_id', '=', invoice.company_id.id), ('commercial_partner_id', '=', invoice.commercial_partner_id.id), ('id', '!=', invoice.id)]):
					raise UserError(_("Se detectó una referencia de proveedor duplicada. Probablemente haya codificado dos veces la misma factura/reembolso."))
			
		product_id = []
		for j in self.invoice_line_ids.filtered(lambda e: e.display_type not in ('line_section','line_note')):
			product_id.append(j.product_id)
			#Valida que los impuestos asignados contengan sus correspondientes claves
			for taxs in j.tax_ids:
				if taxs.tipo_impuesto_id.descripcion == False:
					raise ValidationError(
						"FACT00001: El impuesto %s no  tiene asignada ninguna clave del Catalogo del Sat que lo identifique" % (taxs.name))
			#Valida que los productos asignados cuenten con las claves del sat asignadas
			for record_product in product_id:
				if record_product.clave_unidad_clave_catalogo_sat_id.nombre == False:
					raise ValidationError("FACT002: Clave de unidad de medida del producto %s no asignada" % (record_product.name))
				else:
					if record_product.clave_prod_catalogo_sat_id.descripcion == False:
						raise ValidationError("FACT002: Clave de unidad de medida del producto %s no asignada" % (record_product.name))

	is_created = fields.Boolean()
	is_nota_de_credito = fields.Boolean()

	#Boton
	def reprint_pdf(self):
		file_attach = self.env['ir.attachment'].sudo().search([('res_model', '=', 'account.move'),('res_id', '=',self.id)])
		if file_attach:
			for attachment in file_attach:
				if attachment.mimetype == 'application/xml' or attachment.name.endswith('.xml'):
					self.regenerate_pdf(attachment.datas)
		else: 
			raise UserError("Para Reimprimir necesitas tener adjunto el Archivo XML")


	def regenerate_pdf(self, file):
		xml_string = base64.b64decode(file).decode('utf-8')
		xml_string = self.env['helper.open'].change_desc_products(self.invoice_line_ids,xml_string)
		formated_xml = xml_string.replace('"', '\"')
		BytesLogo = self.company_id.logo
		logo=BytesLogo.decode("utf-8")
		helper_obj = self.env['helper.open']
		data = helper_obj.get_campos_pdf(self, "I")
		if data['Comentarios']:
			data['comentarios'] = data['Comentarios']
			del data['Comentarios']
		else:
			del data['Comentarios']
		open_pdf_color = self.env['ir.config_parameter'].sudo().get_param('open-facturacion.open_cfdi_color')
		data_xml = { 
			'xml': formated_xml,
			'plantilla': "cuarzo40",
			'logoB64' : logo,
			'color': open_pdf_color
		}
		
		data_xml.update(data)
		
		response = self.env['helper.open'].reprint_cfdi(data_xml)
		self._debug_comprobante(response,'response')
		self.env["ir.attachment"].sudo().create({
			'name': f"R-{response['uuid']}.PDF",
			'res_name': f"R-{response['uuid']}.PDF",
			'type': 'binary',   
			'res_model': 'account.move',
			'res_id': self.id,
			'datas': response['result'],
			})

	#********** Factura gloval ******************************************
	def action_open_wizard(self):
		selected_orders = self.filtered(lambda order: order.id in self.env.context.get('active_ids'))
		current_date = datetime.now()
		current_year = current_date.year
		current_month = f"{current_date.month:02d}"
		month_id = self.env['cfdi.c_meses'].search([('clave','=',current_month)],limit=1).id
		if month_id:
			return {
				'name': 'global_invoice_wizard_form',
				'type': 'ir.actions.act_window',
				'view_mode': 'form',
				'res_model': 'global.invoice.wizard',
				'target': 'new',
				'context': {'active_ids': selected_orders.ids,
							'default_year': current_year,
							'default_c_meses': month_id, 
							'modelo': self._name}
		}

#*********************************Timbrado****************************************
	def generar_timbre(self):
		"""
		Función principal para generar el timbre fiscal de facturas y notas de crédito.
		Maneja tanto facturas (out_invoice) como notas de crédito (out_refund).
		
		Returns:
			str: UUID del documento timbrado
		"""
		# Obtener configuración de API
		conf = self.env['api.configuration'].sudo().search([], limit=1)
		
		if self.move_type not in ("out_invoice", "out_refund"):
			return False
		
		# Validar campos obligatorios antes de continuar
		self.validar_campos()
		
		# Determinar tipo de CFDI (I=Ingreso, E=Egreso)
		tipo_cfdi = 'I' if self.move_type == "out_invoice" else 'E'
		
		# Inicializar objetos helper y cfdi
		helper_obj = self.env['helper.open']
		cfdi_nodes_obj = self.env['cfdi.nodes']
		
		# Validar usuario en el api
		conf.validar_usuario()
		
		# Obtener serie según tipo de documento
		serie = self._get_serie_documento()
		
		# Construir estructura básica del CFDI
		comprobante = self._construir_comprobante_base(cfdi_nodes_obj, helper_obj, tipo_cfdi, serie)
		
		# CFDI relacionados (notas de crédito, sustitución, etc.)
		comprobante = self._agregar_cfdi_relacionados(comprobante, cfdi_nodes_obj)
		
		# Agregar conceptos al comprobante
		comprobante = self._agregar_conceptos(cfdi_nodes_obj, comprobante, tipo_cfdi)
		
		# Debug: Mostrar request
		self._debug_comprobante(comprobante,'REQUEST')
		
		# Opcionalmente guardar JSON
		if self.debug_invoice:
			self.get_json_data(comprobante)
			return True
		
		# Obtener plantilla CFDI o usar valor por defecto
		cfdi_template = self.env['ir.config_parameter'].sudo().get_param("cfdi.template", "cuarzo40")
		
		# Se muestra el comprobante en el log con _logger.warning
		self._debug_comprobante(comprobante, 'comprobante')
		
		# Agregar Campos PDF al comprobante
		comprobante['CamposPDF'] = helper_obj.get_campos_pdf(self, tipo_cfdi)
		
		# Agregar logo al comprobante
		comprobante['logo'] = helper_obj.get_logo()
		
		# Timbrar el documento
		response = helper_obj.timbrarXMLconJSON(comprobante, cfdi_template, conf)
		
		# Procesar respuesta y extraer datos importantes
		fecha_timbrado, uuid = self._procesar_respuesta_timbrado(response)
		
		# Guardar datos del timbre en el documento
		self._guardar_datos_timbrado(uuid, response['resultXml'], fecha_timbrado)
		
		# Adjuntar archivos XML y PDF al documento
		self._adjuntar_archivos(helper_obj, uuid, response['resultXml'], response['pdfData']['result'])
		
		# Enviar correo
		self.reenviar_factura_template()

		return uuid

	# Métodos auxiliares para modularizar la funcionalidad

	def _get_serie_documento(self):
		"""Obtiene la serie del documento según su tipo."""
		if self.move_type == 'out_invoice':
			return self.journal_id.serie
		elif self.move_type == 'out_refund':
			return self.journal_id.serie_nc
		return self.journal_id.code

	def _construir_comprobante_base(self, cfdi_nodes_obj, helper_obj, tipo_cfdi, serie):
		"""
		Construye la estructura base del comprobante CFDI.
		
		Args:
			cfdi_nodes_obj: Objeto para generar nodos CFDI
			helper_obj: Objeto helper con funciones auxiliares
			tipo_cfdi: Tipo de comprobante (I/E)
			serie: Serie del documento
			
		Returns:
			dict: Estructura base del comprobante
		"""
		comprobante = cfdi_nodes_obj.get_comprobante(
			serie, str(self.name[9:]), helper_obj.format_date_t(self.invoice_date),
			self.forma_pago_id.c_forma_pago, self.currency_id, tipo_cfdi,
			self.metodo_pago_id.c_metodo_pago, self.env.user.company_id.zip,
			self.amount_total
		)
		
		# Agregar emisor y receptor
		comprobante['Comprobante']['Emisor'] = cfdi_nodes_obj.get_emisor(self.env.user.company_id)
		comprobante['Comprobante']['Receptor'] = cfdi_nodes_obj.get_receptor(self.partner_id, tipo_cfdi)
		comprobante['Comprobante']['Exportacion'] = "01"
		
		# Agregar datos globales si aplican
		return cfdi_nodes_obj.get_global(self, comprobante)

	def _agregar_cfdi_relacionados(self, comprobante, cfdi_nodes_obj):
		"""Agrega Comprobante.CfdiRelacionados cuando hay tipo y documentos relacionados."""
		if not self.tipo_de_relacion_id and not self.invoice_relacionados:
			return comprobante

		self._validar_cfdi_relacionados()

		uuids = [move.uuid for move in self.invoice_relacionados if move.uuid]
		comprobante['Comprobante']['CfdiRelacionados'] = cfdi_nodes_obj.get_cfdi_relacionados(
			self.tipo_de_relacion_id.c_tipo_relacion,
			uuids,
		)
		return comprobante

	def _validar_cfdi_relacionados(self):
		"""Valida tipo de relación y UUIDs de CFDI relacionados antes de timbrar."""
		if not self.tipo_de_relacion_id and not self.invoice_relacionados:
			return

		if self.invoice_relacionados and not self.tipo_de_relacion_id:
			raise ValidationError(
				_("Debe indicar el tipo de relación cuando hay documentos relacionados.")
			)
		if self.tipo_de_relacion_id and not self.invoice_relacionados:
			raise ValidationError(
				_("Debe seleccionar al menos un CFDI relacionado.")
			)

		uuids = []
		for move in self.invoice_relacionados:
			if not move.uuid:
				raise ValidationError(
					_("El documento %s no tiene UUID timbrado.") % (move.name or move.display_name)
				)
			if move.partner_id != self.partner_id:
				raise ValidationError(
					_("El documento %s no pertenece al mismo cliente que esta factura.")
					% (move.name or move.display_name)
				)
			uuids.append(move.uuid)

		if not uuids:
			raise ValidationError(
				_("Debe incluir al menos un CFDI relacionado con UUID válido.")
			)

	def _agregar_conceptos(self, cfdi_nodes_obj, comprobante, tipo_cfdi):
		"""
		Agrega los conceptos (líneas de factura) al comprobante.
		
		Args:
			cfdi_nodes_obj: Objeto para generar nodos CFDI
			comprobante: Estructura del comprobante
			tipo_cfdi: Tipo de comprobante (I/E)
			
		Returns:
			dict: Comprobante con conceptos agregados
		"""
		lista_conceptos = []
		for linea in self.invoice_line_ids.filtered(lambda e: e.display_type not in ('line_section', 'line_note')):
			descuento = (linea.price_unit) * (linea.discount / 100) if linea.discount else linea.discount
			concepto = cfdi_nodes_obj.get_conceptos(
				linea.name, tipo_cfdi, linea.product_id, linea.quantity,
				linea.price_unit, linea.company_currency_id, linea.partner_id,
				linea.currency_id, linea.tax_ids, descuento
			)
			lista_conceptos.append(concepto)
		
		comprobante['Comprobante']['Conceptos'] = lista_conceptos
		return comprobante

	def _debug_comprobante(self, comprobante, nombre):
		"""Maneja el modo debug mostrando el request."""
		_logger.warning(f"***************************{nombre}***********************************")
		_logger.warning(comprobante)
		_logger.warning("*********************************************************************")

	def _procesar_respuesta_timbrado(self, response):
		"""
		Procesa la respuesta del servicio de timbrado para extraer UUID y fecha.
		
		Args:
			response: Respuesta del servicio de timbrado
			
		Returns:
			tuple: (fecha_timbrado, uuid)
		"""
		fecha_timbrado = None
		uuid = response['pdfData']['uuid']
		
		if '__values__' in response['result'] and response['result']['__values__']['code'] == '200':
			data = json.loads(response['result']['__values__']['data'])
			xml = xmltodict.parse(data['XML'])
			fecha_timbrado = xml.get('cfdi:Comprobante', {}).get('cfdi:Complemento', {}).get('tfd:TimbreFiscalDigital', {}).get('@FechaTimbrado', '')
		elif response['code'] == '200':
			try:
				xml_response = response['result']
				start = xml_response.find('<return>') + len('<return>')
				end = xml_response.find('</return>')
				encoded_xml = xml_response[start:end]
				decoded_xml = html.unescape(encoded_xml)
				root = ET.fromstring(decoded_xml)
				fecha_timbrado = root.find('FechaTimbrado').text
			except (ET.ParseError, Exception) as e:
				_logger.warning(f"Error al procesar XML de respuesta: {e}")
		
		return fecha_timbrado, uuid

	def _guardar_datos_timbrado(self, uuid, result_xml, fecha_timbrado):
		"""Guarda los datos del timbre en el documento."""
		self.write({
			'xml_file': result_xml,
			'uuid': uuid,
			'fac_timbrada': "Timbrada",
			'fac_folio': self.name[9:],
			'fac_serie': self.serie_id,
			'fecha_timbrado': fecha_timbrado.split("T")[0] if fecha_timbrado else False
		})

	def _adjuntar_archivos(self, helper_obj, uuid, result_xml, pdf_data):
		"""Adjunta los archivos XML y PDF generados al documento."""
		xml_file = f"{uuid}.xml"
		pdf_filename = f"{uuid}.pdf"
		helper_obj.create_attachment(filename = uuid, filedata=result_xml.encode(), model="account.move", res_id=self.id, file_type='xml', operation='standard', uuid=uuid)
		# helper_obj.create_attachment(xml_file, result_xml.encode(), 'account.move', self)
		helper_obj.create_attachment(filename = uuid, filedata=pdf_data, model="account.move", res_id=self.id, file_type='pdf', operation='standard', uuid=uuid)
		# helper_obj.create_attachment(pdf_filename, pdf_data, 'account.move', self)
		_logger.info(f"Documento timbrado con UUID: {uuid}")

#*********************************Enviar correo****************************************
	def reenviar_factura_template(self):
		"""
		Función optimizada para reenviar facturas por correo electrónico.
		Recopila destinatarios, valida información y envía el correo con los archivos adjuntos.
		
		Raises:
			UserError: Si no hay destinatarios configurados o falta correo del usuario
		"""
		if self.debug_invoice: 
			return True
			
		try:
			# 1. Obtener destinatarios
			email_to = self._obtener_destinatarios()
			
			if not email_to:
				self.message_post(body="No se han configurado destinatarios para el cliente")
				return True

			# 2. Validar y obtener remitente
			email_from = self.env.user.company_id.email
			if not email_from:
				self.message_post(body="No se encontró correo electrónico configurado para la compañía")
				return True

			# 3. Preparar datos del correo
			template_id = 'open-facturacion.reinvoice_email'
			subject = f"CFDI EMITIDO ({self.fac_folio})"
			
			# 4. Obtener adjuntos
			attachment_ids = self._obtener_adjuntos()
			
			# 5. Enviar correo
			self.env['helper.open'].send_email(
				template_id, 
				email_to, 
				email_from, 
				self.id, 
				'account.move',
				attachment=attachment_ids, 
				subject=subject,
			)

		except Exception as e:
			_logger.error(f"Error al reenviar factura {self.fac_folio}: {str(e)}")
			self.message_post(body= f"No se pudo enviar la factura: {str(e)}")

	# Métodos auxiliares
	def _obtener_destinatarios(self):
		"""
		Recopila todos los correos destinatarios de:
		- Contactos de notificación del cliente
		- Contactos de notificación de la dirección de envío
		- Correo principal del cliente
		
		Returns:
			str: Cadena con correos separados por comas
		"""
		destinatarios = set()  # Usamos set para evitar duplicados

		# Agregar correos de notificación del cliente principal
		if self.partner_id:
			destinatarios.update(
				notifica.correo for notifica in self.partner_id.partner_notifica_ids 
				if notifica.correo
			)
			
			# Agregar correo principal del cliente si existe
			if self.partner_id.email:
				destinatarios.add(self.partner_id.email)

		# Agregar correos de notificación de la dirección de envío
		if self.partner_shipping_id:
			destinatarios.update(
				notifica.correo for notifica in self.partner_shipping_id.partner_notifica_ids 
				if notifica.correo
			)
		return ','.join(filter(None, destinatarios)) if destinatarios else None

	def _obtener_adjuntos(self):
		"""
		Busca y retorna todos los IDs de archivos adjuntos relacionados con esta factura
		
		Returns:
			list: Lista de IDs de los adjuntos encontrados
		"""
		attachments = self.env['ir.attachment'].search([
			('res_id', '=', self.id),
			('res_model', '=', self._name)
		])
		"""
		En Odoo 17 si estás usando template.attachment_ids con los IDs originales Odoo 
		está reasignando la relación de esos adjuntos desde la factura al template,
		por lo cual, para mantener los adjuntos en la factura, se genera la copia.
		"""
		for record in attachments:
			record.copy()
		return attachments.ids if attachments else []
