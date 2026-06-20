# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging
import requests
import json

class Aduanas(models.Model):
    _name = 'cfdi.bancos'
    _description = u"Catálogo de aduanas (tomado del anexo 22, apéndice I de la RGCE 2015)."
    _rec_name = "c_nombre"

    _logger = logging.getLogger(__name__)

    c_nombre = fields.Char(string='Nombre del Banco', required=True)
    rfc_banco = fields.Char(string='RFC Institucion Bancaria') #Siempre viene vacio
    cp_banco = fields.Char(string='CP') #No se esta mandando
    clave_institucion_financiera = fields.Char(string='Clave Institucion Financiera')
    regimen_fiscal_id = fields.Many2one('account.fiscal.position', string='Regimen Fiscal')

    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """           

        bancos_list = self.env['helper.open'].updatecatalog('cfdi_bancos')

        for banco in bancos_list:
            banco_dict = {}

            cfdi_banco = self.env['cfdi.bancos'].search([("clave_institucion_financiera","=",banco.get("clave_institucion_financiera"))])

            banco_dict["clave_institucion_financiera"] = banco.get("clave_institucion_financiera")
            banco_dict["rfc_banco"] = banco.get("rfc_banco")
            banco_dict["c_nombre"] = banco.get("c_nombre")
            
            if cfdi_banco:
                cfdi_banco.update(banco_dict)
            else:
                self.env['cfdi.bancos'].create(banco_dict)
