# -*- coding: utf-8 -*
from odoo import models, fields, api
import requests
import logging
import json

_logger = logging.getLogger(__name__)

class web_service(models.AbstractModel):
	_name = 'web.service'
	_description = 'Modulo que contiene el metodo que genera tokens por medio de un webservice para todos los servicios OpenSolution'

	def generate_token(self,url_conf,user,password):
		token = False
		uuid = False
		expired = False
		url = '{}auth/login'.format(url_conf)
		files={'username':(None, user), 'password': (None, password)}
		response = requests.post(url, files)
		response = response.json() 
		if response.get('access_token',False):
			token = response.get('access_token')
			uuid = response['user_info']['id']
			expired = response.get('expired_in')
		return token,uuid,expired