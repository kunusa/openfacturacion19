# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging
import requests
import json

class TipoRelacion(models.Model):
    _name = 'cfdi.tipo_relacion'
    _rec_name = "descripcion"

    c_tipo_relacion = fields.Char(string='c_TipoRelacion')
    descripcion = fields.Char(string='Descripción')
    fecha_inicio_vigencia = fields.Date(string='Fecha inicio de vigencia')# No viene
    fecha_fin_vigencia = fields.Date(string='Fecha fin de vigencial') # No viene

    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  
        
        relacion_list = self.env['helper.open'].updatecatalog('cfdi_tipo_relacion')

 
        for relacion in relacion_list:
            relacion_dict = {}

            cfdi_relacion = self.env['cfdi.tipo_relacion'].search([("c_tipo_relacion","=",relacion.get("c_tipo_relacion"))])

            relacion_dict["c_tipo_relacion"] = relacion.get("c_tipo_relacion")
            relacion_dict["descripcion"] = relacion.get("descripcion")
            relacion_dict["fecha_inicio_vigencia"] = relacion.get("fecha_inicio_vigencia","")
            relacion_dict["fecha_fin_vigencia"] = relacion.get("fecha_fin_vigencia","")

            if cfdi_relacion:
                cfdi_relacion.update(relacion_dict)
            else:
                self.env['cfdi.tipo_relacion'].create(relacion_dict)