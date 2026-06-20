from odoo import models, fields, api
import logging
import requests
import json


class CatalogoMeses(models.Model):
    _name = 'cfdi.c_meses'
    _rec_name = "description"

    clave = fields.Char(string = "Clave")
    description = fields.Char(string = "Descripcion")
    initial_date = fields.Date(string='Fecha inicio de vigencia')
    final_date = fields.Date(string='Fecha fin de vigencia')# no viene
    
    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  

        meses_list = self.env['helper.open'].updatecatalog('cfdi_c_meses')

        for meses in meses_list:
            meses_dict = {}

            cfdi_meses = self.env['cfdi.c_meses'].search([("clave","=", meses.get("clave"))])

            meses_dict["clave"] = meses.get("clave")
            meses_dict["description"] =  meses.get("descripcion")
            meses_dict["initial_date"] =  meses.get("fechainiciodevigencia")

            if cfdi_meses:
                cfdi_meses.update(meses_dict)
            else:
                self.env['cfdi.c_meses'].create(meses_dict)
