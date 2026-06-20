# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging
import requests
import json

class Impuestos(models.Model):
    _name = 'cfdi.impuestos'
    _description = 'Catalogo impuestos SAT'
    _rec_name = "descripcion"

    c_impuesto = fields.Char(string='c_Impuesto')
    descripcion = fields.Char(string='Descripción')
    retencion = fields.Char(string='Retención')
    traslado = fields.Char(string='Traslado')
    local_o_federal = fields.Char(string='Local o federal')
    entidad_en_quien_se_aplica = fields.Char(string='Entidad en la que aplica')#siemre viene vacio 


    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  

        impuestos_list = self.env['helper.open'].updatecatalog('cfdi_impuestos')

        for impuesto in impuestos_list:
            impuesto_dict = {}

            cfdi_impuesto = self.env['cfdi.impuestos'].search([("c_impuesto","=",impuesto.get("c_impuesto"))])

            impuesto_dict["c_impuesto"] = impuesto.get("c_impuesto")
            impuesto_dict["descripcion"] = impuesto.get("descripcion")
            impuesto_dict["retencion"] = impuesto.get("retencion")
            impuesto_dict["traslado"] = impuesto.get("traslado")
            impuesto_dict["local_o_federal"] = impuesto.get("local_o_federal")
            impuesto_dict["entidad_en_quien_se_aplica"] = impuesto.get("entidad_en_quien_se_aplica")

            if cfdi_impuesto:
                cfdi_impuesto.update(impuesto_dict)
            else:
                self.env['cfdi.impuestos'].create(impuesto_dict)