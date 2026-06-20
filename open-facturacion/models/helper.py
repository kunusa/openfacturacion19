
from uuid import UUID
from datetime import datetime
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from bs4 import BeautifulSoup
import requests
import base64
import re
import json
import pytz
import logging
import xml.etree.ElementTree as ET


_logger = logging.getLogger(__name__)

class Helpers(models.AbstractModel):
	_name = 'helper.open'

	def updatecatalog(self, table):

		""" Consulta el API para obtener la informacion de los catalogos deseados
			Args:
				table (Char): Nombre de la tabla a consultar
			Returns:
				List: Lista de diccionarios del catalogo consultado
		"""   

		conf = self.env['api.configuration'].sudo().search([])
		conf.validar_usuario()
		url = '{}users/updates/catalog/{}'.format(conf.url, table)
		headers = {"Authorization": "Bearer {}".format(conf.token),'content-type': "application/json;charset=iso-8859-1"}
		response = requests.get(url, headers=headers)
		response = response.json()
		return response

	def updateallcatalog(self):

		""" Consulta el API para actualizar todos los catalogos"""   

		self.env['cfdi.bancos'].sincroniza()
		self.env['cfdi.clave_unidad'].sincroniza()
		self.env['cfdi.impuestos'].sincroniza()
		self.env['cfdi.tasa_cuota'].sincroniza()
		self.env['cfdi.tipo_factor'].sincroniza()
		self.env['cfdi.clave_prod_serv'].sincroniza()
		self.env['cfdi.forma_pago'].sincroniza()
		self.env['cfdi.c_meses'].sincroniza()
		self.env['cfdi.metodo_pago'].sincroniza()
		self.env['cfdi.motivos_cancelacion'].sincroniza()
		self.env['cfdi.c_periodicidad'].sincroniza()
		self.env['account.fiscal.position'].sincroniza()
		self.env['cfdi.tipo_relacion'].sincroniza()
		self.env['cfdi.uso_cfdi'].sincroniza()

	# Multitimbrado
	def timbrarXMLconJSON(self,cfdi,plantilla, conf):
		conf.validar_usuario()
		# Convertir diccionario a JSON bytes
		json_bytes = json.dumps(cfdi).encode('utf-8')
		# Codificar los bytes en Base64
		base64_encoded = base64.b64encode(json_bytes).decode('utf-8')
		url = '{}cfdi/timbrarXMLconJSON'.format(conf.url)
		data = {
			"jsonB64": base64_encoded,
			"plantilla":plantilla,
		}

		json_string = json.dumps(data)
		headers = {"Authorization": "Bearer {}".format(conf.token),'content-type': "application/json;charset=iso-8859-1"}

		response = requests.post(url, json_string,headers=headers)
		
		if response.status_code != 200:
			try:
				response_data = json.loads(response.text)
			except:
				raise UserError(f"Error del Servidor: {response.text}")
			raise UserError(f"{response_data['detail']}")
		else:
			response_data = response.json()
			if '__values__' in response_data and 'code' in response_data['__values__']:
				# Es un error de validación del SAT
				error_code = response_data['__values__']['code']
				error_msg = response_data['__values__']['message']
				raise ValidationError(f"Error del SAT ({error_code}): {error_msg}")
			elif 'result' in response_data:
				return response_data
			else:
				# Respuesta inesperada
				raise ValidationError("Respuesta del servidor no reconocida")


	def format_date_t(self, date=''):
		# Obtiene la zona horaria del usuario
		tz = pytz.timezone(self.env.user.tz)
		# Obtiene la hora actual en la zona horaria del usuario
		now = datetime.now(tz)
		# Formatea la hora actual en el formato deseado
		current_time = now.strftime("%H:%M:%S")
		# Retorna la fecha y la hora en el formato 'YYYY-MM-DDTHH:MM:SS'
		return f"{date}T{current_time}"

	def get_rate(self,currency,date):

		rate = self.env['res.currency.rate'].search([
			('currency_id', '=', currency.id),
			('name', '=', date),
		], limit=1).inverse_company_rate
		if not rate:
			raise UserError(f"No se ha configurado el tipo de cambio para la fecha {date}")

		return rate

	# FIXME
	# Este metodo puede estar duplicado por el de arriba
	def _calcula_tipo_cambio(self,modelo,id):

		company_id = self.env.company
		record_id = self.env[modelo].search([('id', '=', id)], limit=1)
		decimales = record_id.currency_id.decimal_places

		for record in self:

			if company_id and record_id.currency_id:
				obj_currency = self.env['res.currency']

				if company_id.currency_id == record_id.currency_id:
					record.tipocambiop = 1
	 
				else:
					record.tipocambiop = round(1/obj_currency.with_context(date=record.date)._get_conversion_rate(record.currency_id[0], record.currency_id, company_id, record.date),decimales)

	def proportion_payment(self,amount_paid,amount_due):
		return amount_paid/amount_due if amount_due > 0 else 1

	def attatchment_xml(self,filename,filedata,model,res_id,pago=False):
		if pago:
			datas = base64.encodebytes(filedata.encode('UTF-8'))
		else:
			datas = base64.encodebytes(filedata)
		attatchment_file = self.env['ir.attachment'].create({
			'name': filename,
			'datas': datas,
			'store_fname': f"{filename}.xml",
			'res_model' : model,
			'type': 'binary',
			'description': 'CFDI XML',
			'res_id': res_id.id
		})  
		return attatchment_file
	
	def attatchment_pdf(self,filename,filedata,model,res_id):
		print (self,filename,res_id)
		attatchment_file = self.env['ir.attachment'].create({
			'name': filename,
			'datas': filedata, # no se formatea por que lo mandan en b64
			'store_fname': f"{filename}.pdf",
			'res_model' : model,
			'type': 'binary',
			'description': 'CFDI PDF',
			'res_id': res_id.id
		})
		return attatchment_file

	def get_logo(self):
		logo=False
		company = self.env.user.company_id
		if company.logo:
			BytesLogo = company.logo
			logo=BytesLogo.decode("utf-8")
		return logo

	def precision_digits(self, currency_id = False):
		# Establece el número de dígitos decimales por defecto
		digits = 2
		# Obtiene el tipo de precisión decimal configurado
		decimal_precision_type = self.env['ir.config_parameter'].sudo().get_param('open-facturacion.decimal_precision_type')
		# Ajusta los dígitos según el tipo de precisión
		if decimal_precision_type == 'precision':
			# Busca la precisión decimal para el precio del producto
			precision = self.env['decimal.precision'].search([('name', '=', 'CFDI')], limit=1)
			if precision:
				digits = precision.digits
		elif decimal_precision_type == 'currency':
			if not currency_id:
				raise UserError('Requerimos la divisa para optener sus decimales')
			# Verifica si hay una moneda asociada y obtiene sus lugares decimales
			if currency_id:
				digits = currency_id.decimal_places
		return digits

	def download_file_cfdi(self,res_id,model,mimetype,uuid):
		# create attachment
		attachment_obj = self.env['ir.attachment']
		# # get base url
		base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
		name_file = f"{uuid}.{mimetype[12:]}"
		attachment_id = attachment_obj.search([('res_id','=',res_id.id),('res_model','=',model),('mimetype','=',mimetype),('name','=',name_file)])
		if not attachment_id:
			UserError("No existe el documento adjunto")
		# download file
		return {
			'type': 'ir.actions.act_url',
			'url': '{}/web/content/{}?download=true'.format(str(base_url),str(attachment_id.id)),
			'target': 'new'
		}

	def reprint_cfdi(self,data):
		conf = self.env['api.configuration'].sudo().search([])
		conf.validar_usuario()
		url = '{}cfdi/generarFacturaPDF'.format(conf.url)
		json_string = json.dumps(data)
		headers = {"Authorization": "Bearer {}".format(conf.token),'content-type': "application/json;charset=iso-8859-1"}
		response = requests.post(url, json_string,headers=headers)
		response = response.json()
		return response

	# -------------------------------------------------------------------------
	# Cancelación CFDI: parsing de respuestas (factura vs pago)
	# -------------------------------------------------------------------------

	def _extract_api_values(self, raw_json):
		"""Extrae el dict __values__ desde respuestas planas o anidadas en result."""
		if not raw_json or not isinstance(raw_json, dict):
			return {}
		if isinstance(raw_json.get('__values__'), dict):
			return raw_json['__values__']
		result = raw_json.get('result')
		if isinstance(result, dict) and isinstance(result.get('__values__'), dict):
			return result['__values__']
		return {}

	def _extract_sat_code_from_cancel(self, values, message=''):
		"""Obtiene código SAT CA### del code o del mensaje."""
		code = values.get('code') if values else None
		if code is not None:
			code_str = str(code).strip().upper()
			if code_str.startswith('CA') and len(code_str) >= 5:
				return code_str
		if message:
			match = re.search(r'CA\d{3}', message, re.IGNORECASE)
			if match:
				return match.group(0).upper()
		return None

	def is_cancel_success(self, code):
		"""Códigos de aceptación de cancelación ante el PAC/SAT."""
		if code is None:
			return False
		if code in (201, 202):
			return True
		code_str = str(code).strip()
		return code_str in ('201', '202')

	def is_cancel_already_cancelled(self, code=None, message='', sat_code=None):
		"""CA205 o mensaje de comprobante ya cancelado (idempotente)."""
		if sat_code == 'CA205':
			return True
		if code is not None and str(code).strip().upper() == 'CA205':
			return True
		msg = (message or '').lower()
		needles = (
			'ya cancel',
			'ya está cancel',
			'ya esta cancel',
			'previamente cancel',
			'already cancel',
			'cancelado previamente',
			'comprobante cancelado',
		)
		return any(n in msg for n in needles)

	def is_cancel_accepted(self, parsed):
		"""Éxito de cancelación o ya cancelado en SAT."""
		if not parsed:
			return False
		return parsed.get('is_success') or parsed.get('is_already_cancelled')

	def parse_cancel_response(self, raw_json):
		"""
		Normaliza respuesta de cancelación (folioCancelado / cancelarFacturaPDF).
		Returns:
			dict: values, code, message, sat_code, is_success, is_already_cancelled, raw
		"""
		values = self._extract_api_values(raw_json)
		code = values.get('code')
		message = values.get('message') or ''
		if not message and raw_json and isinstance(raw_json, dict):
			message = raw_json.get('detail') or raw_json.get('message') or ''
		sat_code = self._extract_sat_code_from_cancel(values, message)
		is_success = self.is_cancel_success(code)
		is_already = self.is_cancel_already_cancelled(code, message, sat_code)
		return {
			'values': values,
			'code': code,
			'message': message,
			'sat_code': sat_code,
			'is_success': is_success,
			'is_already_cancelled': is_already,
			'raw': raw_json,
		}

	def ensure_cancel_accepted_or_raise(self, raw_json):
		"""Parsea cancelación; UserError si no es éxito ni ya cancelado."""
		parsed = self.parse_cancel_response(raw_json)
		if self.is_cancel_accepted(parsed):
			return parsed
		msg = parsed.get('message') or _('No se pudo cancelar el CFDI ante el SAT.')
		if parsed.get('sat_code'):
			msg = '[%s] %s' % (parsed['sat_code'], msg)
		elif parsed.get('code'):
			msg = '[%s] %s' % (parsed['code'], msg)
		raise UserError(msg)

	def cancel_cfdi(self,uuid,rfcEmisor,rfcReceptor,total,conf,motivo='',folioSustitucion=''):
		conf.validar_usuario()
		url = '{}cfdi/cancelarFacturaPDF'.format(conf.url)
		data = {
			"uuid": uuid,
			"rfcEmisor": rfcEmisor,
			"rfcReceptor": rfcReceptor,
			"total": total,
			"motivo":motivo,
			"folioSustitucion":folioSustitucion or ''
		}
		json_string = json.dumps(data)
		headers = {"Authorization": "Bearer {}".format(conf.token),'content-type': "application/json;charset=iso-8859-1"}
		response = requests.post(url, json_string,headers=headers)
		response = response.json()
		return response
	
	def cancel_invoice15(self,uuid,rfcEmisor,rfcReceptor,total,motivo='',folioSustitucion=''):
		conf = self.env['api.configuration'].sudo().search([])
		conf.validar_usuario()
		url = '{}cfdi/folioCancelado'.format(conf.url)


		data = {
			"keyCSD": "keyCSD",
			"cerCSD": "cerCSD",
			"passCSD": "passCSD",
			"uuid": uuid,
			"rfcEmisor": rfcEmisor,
			"rfcReceptor": rfcReceptor,
			"total": total,
			"motivo":motivo,
			"folioSustitucion":folioSustitucion or ''
		}
		json_string = json.dumps(data)
		headers = {"Authorization": "Bearer {}".format(conf.token),'content-type': "application/json;charset=iso-8859-1"}
		response = requests.post(url, json_string,headers=headers)
		response = response.json()

		return response

	def get_acuse_pdf(self,logo,color,xml,conf):
		conf.validar_usuario()
		url = '{}cfdi/generarAcuseCancelacionPDF'.format(conf.url)

		data_xml = base64.b64decode(xml)
		string_data = data_xml.decode('utf-8')

		data = {
			"xml": string_data,
			"logoB64": logo,
			"color": color
		}
		json_string = json.dumps(data)
		headers = {"Authorization": "Bearer {}".format(conf.token),'content-type': "application/json;charset=iso-8859-1"}
		response = requests.post(url, json_string,headers=headers)
		response = response.json()

		return response

	def send_email(self, template, email_to, email_from, ids, modelo, attachment=False, subject=False, force_send=True):
		try:
			email_values = {}
			template = self.env.ref(template)
			template.email_to = email_to
			template.email_from = email_from
			
			if attachment:
				# Asegurarse de que attachment es una lista de IDs válidos
				if isinstance(attachment, str):
					# Si es un string, probablemente es un nombre de modelo - no válido para adjuntos
					raise ValueError("Attachment debe ser una lista de IDs de adjuntos")
				elif isinstance(attachment, (list, tuple)):
					# Asignar los IDs de adjuntos correctamente
					template.attachment_ids = [(6, 0, attachment)]
			
			if subject:
				email_values = {'subject': subject}
				
			self.env['mail.template'].browse(template.id).send_mail(int(ids), force_send=force_send, email_values=email_values)
			
		except Exception as error:
			error_msg = f"Ha ocurrido un error al intentar enviar el correo electrónico: {str(error)}"
			try:
				if modelo and ids:
					# Asegurarse de que modelo es un nombre técnico válido, no un ID
					if modelo.isdigit():
						raise ValueError("El parámetro 'modelo' debe ser el nombre técnico del modelo, no un ID")
						
					model_register = self.env[modelo].browse(int(ids))
					if model_register.exists():
						model_register.message_post(body=error_msg)
			except Exception as inner_error:
				_logger.error(f"Error al registrar mensaje: {str(inner_error)}")
				
		return True
	
	def status_invoice(self,uuid, rfcEmisor, rfcReceptor, amount):
		conf = self.env['api.configuration'].sudo().search([])
		conf.validar_usuario()
		url = '{}cfdi/statusfolio'.format(conf.url)
		data = {
			"uuid": uuid,
			"rfcEmisor": rfcEmisor,
			"rfcReceptor": rfcReceptor,
			"total": str(amount)
		}

		json_string = json.dumps(data)
		headers = {"Authorization": "Bearer {}".format(conf.token),'content-type': "application/json;charset=iso-8859-1"}
		response = requests.post(url, json_string,headers=headers)
		response = response.json()

		return response

	def change_desc_products(self,lines,xml_string):
	
		root = ET.fromstring(xml_string)

		namespaces = {
			'cfdi': 'http://www.sat.gob.mx/cfd/4',
			'xsi': 'http://www.w3.org/2001/XMLSchema-instance',
			'tfd': 'http://www.sat.gob.mx/TimbreFiscalDigital'
		}


		for line,concepto in zip(lines,root.findall('.//cfdi:Concepto', namespaces)):

			concepto.set('Descripcion', line.name)


		xml_modificado = ET.tostring(root, encoding='utf-8', xml_declaration=True).decode('utf-8')

		return xml_modificado

#********************Campso pdf

	def get_campos_pdf(self, modelo_id, type_cfdi):
		"""
		Obtiene los campos necesarios para generar un PDF de CFDI según el modelo proporcionado.
		Args:
			modelo_id (record): Registro de Odoo (account.move o account.payment)
			type_cfdi (str): Tipo de comprobante CFDI
		Returns:
			dict: Diccionario con todos los campos necesarios para el PDF. Diccionario vacío en caso de error.
		Raises:
			AttributeError: Si algún campo requerido no existe en el modelo o no es esperado
		"""
		# Validación básica de parámetros
		if not modelo_id or not type_cfdi:
			raise ValueError(f"Modelo {modelo_actual} o tipo cfdi {type_cfdi} Faltante")
		try:
			modelo_actual = modelo_id._name
			if modelo_actual not in ['account.move', 'account.payment']:
				raise ValueError(f"Modelo {modelo_actual} no soportado")
				
			# Obtener color desde parámetros del sistema
			open_pdf_color = self.env['ir.config_parameter'].sudo().get_param('open-facturacion.open_cfdi_color') or ""
			
			# Obtener comentarios usando la función existente
			comentarios = self.get_comentarios(modelo_id)
			
			# Campos comunes para ambos modelos
			campos_pdf = {
				"tipoComprobante": type_cfdi,
				"Comentarios": comentarios,
				"color": open_pdf_color,
				# Emisor (usando company_id que es estándar en Odoo)
				"calleEmisor": modelo_id.company_id.street or "",
				"noExteriorEmisor": modelo_id.company_id.street2 or "",
				"noInteriorEmisor": modelo_id.company_id.street2 or "",
				"coloniaEmisor": modelo_id.company_id.city or "",
				"codigoPostalEmisor": modelo_id.company_id.zip or "",
				"estadoEmisor": modelo_id.company_id.state_id.name or "",
				"paisEmisor": modelo_id.company_id.country_id.name or "",
				# Receptor (usando partner_id que es tiene nuestra implementacion)
				"calleReceptor": modelo_id.partner_id.street or "",
				"noExteriorReceptor": modelo_id.partner_id.numero_ext or "",
				"noInteriorReceptor": modelo_id.partner_id.numero_int or "",
				"coloniaReceptor": modelo_id.partner_id.colonia or "",
				"codigoPostalReceptor": modelo_id.partner_id.zip or "",
				"municipioReceptor": modelo_id.partner_id.municipio or "",
				"estadoReceptor": modelo_id.partner_id.state_id.name or "",
				"paisReceptor": modelo_id.partner_id.country_id.name or "",
			}
			# Campos específicos por modelo
			if modelo_actual == 'account.move':
				campos_pdf.update({
					# Agregar campos específicos para facturas si es necesario
					"coloniaEmisor": modelo_id.company_id.city or "",
				})
				direccion_entrega = bool(self.env['ir.config_parameter'].sudo().get_param('open-facturacion.direccion_entrega'))
				if direccion_entrega:
					etiquetas = [
						{
							"nombre" : "Dirección de entrega", 
							"valor" : self.check_address(self.partner_shipping_id)
						}
					]
					campos_pdf['etiquetas'] = etiquetas
			elif modelo_actual == 'account.payment':
				campos_pdf.update({
					# Agregar campos específicos para pagos si es necesario
					"municipioEmisor": modelo_id.company_id.municipio or "",
				})
			return campos_pdf
		except Exception as e:
			_logger.error(f"Error en get_campos_pdf: {str(e)}")
			return {}

	def get_comentarios(self, modelo_id):
		"""
		Obtiene los comentarios/observaciones de un registro según su modelo.
		Args:
			modelo_id (record): Registro de Odoo del cual se obtendrán los comentarios.
							Puede ser un account.move (factura) o account.payment (pago).
		Returns:
			str: Texto con los comentarios/observaciones del registro. Cadena vacía si no hay comentarios
				o si el modelo no está soportado.
		Ejemplo:
			comentarios = self.get_comentarios(factura_id)
		"""
		# Validación básica del parámetro de entrada
		if not modelo_id:
			return ""
		try:
			modelo_actual = modelo_id._name
			comentarios = ""
			# Obtener comentarios según el tipo de modelo
			if modelo_actual == 'account.move':
				# Para facturas, usa el campo observaciones

				# Caso 1: No hay observaciones ni narración
				if not modelo_id.observaciones and not modelo_id.narration:
					return "Ninguno"
				
				# Caso 2: Solo hay observaciones
				if not modelo_id.narration:
					return modelo_id.observaciones or "Ninguno"
				
				# Caso 3: Procesar narración HTML
				narration_text = BeautifulSoup(modelo_id.narration, features="lxml").get_text()
				
				# Combinar narración con observaciones si ambas existen
				if narration_text and modelo_id.observaciones:
					return f"{narration_text}-{modelo_id.observaciones}"
				elif narration_text:
					return narration_text
				else:
					return modelo_id.observaciones or "Ninguno"
			elif modelo_actual == 'account.payment':
				# Para pagos, usa el campo ref (referencia)
				comentarios = modelo_id.ref or ""
			# Se pueden agregar más modelos aquí si es necesario
			return comentarios
		except Exception as e:
			# En caso de cualquier error inesperado, retornar cadena vacía
			_logger.warning(f"Error al obtener comentarios: {str(e)}")
			return ""

#***************************Manejo de Adjuntos**********************************

	def create_attachment(self, filename, filedata, model, res_id, file_type='pdf', operation='standard', uuid=None):
		"""
		Función unificada para crear adjuntos de XML y PDF con soporte para diferentes escenarios
		
		Args:
			filename (str): Nombre del archivo (sin extensión)
			filedata (bytes/str): Datos del archivo (XML o PDF)
			model (str): Modelo al que se asociará el adjunto
			res_id (record): Registro al que se asociará el adjunto
			file_type (str): Tipo de archivo ('pdf' o 'xml')
			operation (str): Tipo de operación ('standard', 'reprint', 'payment')
			uuid (str): UUID del documento (requerido para reimpresiones)
		
		Returns:
			ir.attachment: Registro del adjunto creado
		"""
		try:
			# Validaciones básicas
			if not all([filename, filedata, model, res_id]):
				raise ValueError("Faltan parámetros obligatorios")
			
			# Configuración según tipo de operación
			if operation == 'reprint':
				if not uuid:
					raise ValueError("Se requiere UUID para reimpresiones")
				filename = f"R-{uuid}.PDF"
				description = f"CFDI {file_type.upper()} regenerado"
				sudo = True
			else:
				filename = f"{filename}.{file_type}"
				description = f"CFDI {file_type.upper()}"
				sudo = False
			
			# Procesamiento de datos según tipo de archivo
			if file_type == 'xml':
				if isinstance(filedata, str):
					if operation == 'payment':
						filedata = filedata.encode('UTF-8')
					datas = base64.encodebytes(filedata)
				else:
					datas = base64.encodebytes(filedata)
			else:  # PDF
				datas = filedata  # Se asume que ya viene en base64
			
			# Diccionario base para el adjunto
			attachment_vals = {
				'name': filename,
				'res_name': filename,
				'datas': datas,
				'store_fname': f"{filename}.{file_type}",
				'res_model': model,
				'type': 'binary',
				'description': description,
				'res_id': res_id.id if hasattr(res_id, 'id') else res_id
			}
			
			# Crear el adjunto con o sin sudo según sea necesario
			attachment_obj = self.env['ir.attachment']
			if sudo:
				attachment_obj = attachment_obj.sudo()
				
			attachment = attachment_obj.create(attachment_vals)
			
			return attachment
			
		except Exception as e:
			_logger.error(f"Error al crear adjunto {filename}: {str(e)}")
			raise UserError(f"No se pudo crear el archivo adjunto: {str(e)}")

#******************Tipo de cambio**********************************************

	def compute_exchange_rate(self, from_currency, to_currency=None, date=None):
		"""
		Calcula el tipo de cambio entre monedas, usando como referencia la moneda de la compañía
		
		:param from_currency: Moneda origen (record o string 'USD', 'EUR', etc.)
		:param to_currency: Moneda destino (opcional, si no se especifica usa la moneda de la compañía)
		:param date: Fecha para la consulta (opcional, usa fecha actual si no se especifica)
		:return: Tipo de cambio calculado
		"""
		try:
			# Obtener el ambiente de monedas
			currency_env = self.env['res.currency']
			
			# Convertir parámetros a records si son strings
			if isinstance(from_currency, str):
				from_currency = currency_env.search([('name', '=', from_currency)], limit=1)
			
			# Si no se especifica moneda destino, usar la moneda de la compañía
			if to_currency is None:
				to_currency = self.env.user.company_id.currency_id
			elif isinstance(to_currency, str):
				to_currency = currency_env.search([('name', '=', to_currency)], limit=1)
			
			# Validar que existen ambas monedas
			if not from_currency or not to_currency:
				raise UserError("Una o ambas monedas no están configuradas en el sistema")
				
			# Si son la misma moneda, retornar 1
			if from_currency == to_currency:
				return 1.0
				
			# Usar fecha actual si no se especifica
			date = date or fields.Date.today()
			
			# Calcular tipo de cambio
			company = self.env.company
			print(company)
			rate = from_currency._get_conversion_rate(
				from_currency, 
				to_currency, 
				company, 
				date
			)
			
			# Para conversiones a la moneda de la compañía, Odoo maneja correctamente la tasa
			return rate
			
		except Exception as e:
			raise UserError(f"Error al calcular el tipo de cambio: {str(e)}")


	def es_uuid_valido(self, uuid_str, version=None):
		"""
		Valida un UUID para usar en Odoo
		
		Args:
			uuid_str (str): UUID a validar
			version (int, optional): Versión específica de UUID (1-5)
			
		Returns:
			bool: True si es válido
			
		Raises:
			ValidationError: Si el UUID no es válido (para usar en constraints)
		"""
		try:
			uuid_obj = UUID(str(uuid_str))
			if version is not None and uuid_obj.version != version:
				raise ValueError(f"UUID versión {uuid_obj.version} no coincide con la requerida {version}")
			return True
		except (ValueError, AttributeError, TypeError) as e:
			error_msg = f"El valor '{uuid_str}' no es un UUID válido"
			raise ValidationError(error_msg) from e

	@api.model
	def validar_uuid_en_campo(self, field_name, record):
		"""
		Valida un campo específico que debe contener un UUID
		
		Args:
			field_name (str): Nombre del campo a validar
			record (recordset): Registro que contiene el campo
			
		Returns:
			bool: True si es válido
			
		Raises:
			ValidationError: Si el campo no contiene un UUID válido
		"""
		valor = getattr(record, field_name)
		if not valor:
			return True  # Consideramos vacío como válido
		
		return self.es_uuid_valido(valor)