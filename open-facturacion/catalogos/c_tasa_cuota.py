# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging
import requests
import json

class TasaCuota(models.Model):
    _name = 'cfdi.tasa_cuota'
    _rec_name = "valor_maximo"

    _logger = logging.getLogger(__name__)

    taz_id  = fields.Integer(string="ID de la taza")
    rango_o_fijo = fields.Char(string='Rango o Fijo')
    valor_minimo  = fields.Float(string='Valor mínimo')	
    valor_maximo = fields.Float(string='Valor máximo')
    impuesto = fields.Char(string='Impuesto')
    factor = fields.Char(string='Factor')
    traslado = fields.Char(string='Traslado')
    retencion = fields.Char(string='Retención')
    fecha_inicio_vigencia = fields.Char(string='Fecha inicio de vigencia')#Siempre viene vacio
    fecha_fin_vigencia = fields.Char(string='Fecha fin de vigencia')#Siempre viene vacio


    def sincroniza(self):
 
        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  

        tasa_cuota_list = self.env['helper.open'].updatecatalog('cfdi_tasa_cuota')

        for tasa_cuota in tasa_cuota_list:
            tasa_dict = {}

            cfdi_tasa_cuota = self.env['cfdi.tasa_cuota'].search([("taz_id","=",tasa_cuota.get("taz_id"))])

            tasa_dict["taz_id"] = tasa_cuota.get("taz_id")
            tasa_dict["rango_o_fijo"] = tasa_cuota.get("rango_o_fijo")
            tasa_dict["valor_minimo"] = tasa_cuota.get("valor_minimo")
            tasa_dict["valor_maximo"] = tasa_cuota.get("valor_maximo")
            tasa_dict["impuesto"] = tasa_cuota.get("impuesto")
            tasa_dict["factor"] = tasa_cuota.get("factor")
            tasa_dict["traslado"] = tasa_cuota.get("traslado")
            tasa_dict["retencion"] = tasa_cuota.get("retencion")

            if cfdi_tasa_cuota:
                cfdi_tasa_cuota.update(tasa_dict)
            else:
                self.env['cfdi.tasa_cuota'].create(tasa_dict)
