# -*- coding: utf-8 -*-

from odoo.exceptions import ValidationError
from odoo import models, fields, api
from odoo import exceptions
import datetime
import calendar
import tempfile
import logging
import hashlib
import base64
import os
import json
import requests

_logger = logging.getLogger(__name__)

class api_configuration(models.Model):
	_name = 'api.configuration'
	_description = "Configuracion del usuario y contraseña para el api"
	_rec_name = "usuario"

	usuario = fields.Char(string='Usuario', required=True, )
	url = fields.Char(string='URL', required=True, )
	contrasena = fields.Char(string='Contraseña', required=True)
	token = fields.Char(string='token', copy=False)
	uuid = fields.Char(string='uuid', copy=False)
	feha_exp = fields.Datetime()
	state = fields.Selection([
		('validar', 'No Confirmado'),
		('validado', 'Confirmado'),
	], string='Estado', index=True, readonly=True, default='validar',
		tracking=True, copy=False,
		help=" * El estado 'No Confirmado' se usa cuando el usuario no está activo en el servicio api.\n"
			 " * El estado 'validado' se establece cuando el usuario está activo en el servicio api.", color="green")

#Esta funcion llena el uuid, el token asi como su fecha de vencimiento 
	def validar_usuario(self):
		hoy = datetime.datetime.now()
		if self.feha_exp:
			if self.feha_exp <= hoy:
				token,uuid,expired = self.env['web.service'].generate_token(self.url,self.usuario,self.contrasena)
				self.uuid=uuid
				self.token=token
				h=hoy.hour
				m=hoy.minute
				m+=int(expired)
				if m >= 60:
					m=m-60
					h+=1
				if h == 24:
					if m > 0:
						h=0				
				hoy_expired = datetime.datetime(hoy.year, hoy.month, hoy.day, hour=h, minute=m)
				self.feha_exp = hoy_expired
				if self.uuid and self.token:
					self.state = 'validado'
			else:
				self.state = 'validado'
		else:	
			token,uuid,expired = self.env['web.service'].generate_token(self.url,self.usuario,self.contrasena)
			self.uuid=uuid
			self.token=token
			h=hoy.hour
			m=hoy.minute
			m+=int(expired)
			if m >= 60:
				m=m-60
				h+=1
			if h == 24:
				if m > 0:
					h=0	
			hoy_expired = datetime.datetime(hoy.year, hoy.month, hoy.day, hour=h, minute=m)
			self.feha_exp = hoy_expired
			if self.uuid and self.token:
				self.state = 'validado'

	def volver_a_validar_usuario(self):
		self.state = 'validar'

	@api.onchange('usuario','contrasena')
	def _onchange_sin_validar_usuario(self):
		self.state = 'validar'

	@api.onchange('url')
	def _onchange_url(self):
		if self.url!= None and self.url != False:
			if self.url[len(self.url) - 1] != '/':
				self.url = self.url + "/"
