# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging
import requests
import json

class TipoFactor(models.Model):
    _name = 'cfdi.tipo_factor'
    _rec_name = "tipo_factor"

    tipo_factor = fields.Char(string='Tipo de Factor')
    tipo_id = fields.Integer(string="ID WS")

    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  

        # No devuelve nada
        factor_list = self.env['helper.open'].updatecatalog('cfdi_tipo_factor')
  
        for factor in factor_list:
            factor_dict = {}

            cfdi_factor = self.env['cfdi.tipo_factor'].search([("tipo_id","=",factor.get("tipo_id"))])

            factor_dict["tipo_id"] = factor.get("tipo_id")
            factor_dict["tipo_factor"] = factor.get("tipo_factor")

            if cfdi_factor:
                cfdi_factor.update(factor_dict)
            else:
                self.env['cfdi.tipo_factor'].create(factor_dict)
