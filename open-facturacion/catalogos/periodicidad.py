from odoo import models, fields, api
import logging
import requests
import json


class CatalogoPeriodicidad(models.Model):
    _name = 'cfdi.c_periodicidad'
    _rec_name = "description"

    clave = fields.Char(string = "Clave")
    description = fields.Char(string = "Descripcion")
    initial_date = fields.Date(string='Fecha inicio de vigencia')
    final_date = fields.Date(string='Fecha fin de vigencia')#No viene


    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  

        periodicidad_list = self.env['helper.open'].updatecatalog('cfdi_c_periodicidad')

        for periodicidad in periodicidad_list:
            period_dict = {}

            cfdi_periodicidad = self.env['cfdi.c_periodicidad'].search([("clave","=",periodicidad.get("clave"))])


            period_dict["clave"] = periodicidad.get("clave")
            period_dict["description"] = periodicidad.get("descripcion")
            period_dict["initial_date"] = periodicidad.get("fechainiciodevigencia")

            if cfdi_periodicidad:
                cfdi_periodicidad.update(period_dict)
            else:
                self.env['cfdi.c_periodicidad'].create(period_dict)
