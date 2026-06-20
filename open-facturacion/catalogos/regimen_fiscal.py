# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging
import requests
import json

class RegimenFiscal(models.Model):
    _name = 'account.fiscal.position'
    _inherit = "account.fiscal.position"

    _logger = logging.getLogger(__name__)

    c_regimenfiscal = fields.Char(string='c_RegimenFiscal') 	
    descripcion = fields.Char(string='Descripción')
    fisica = fields.Char(string='Se aplica a persona Física')
    moral = fields.Char(string='Se aplica a Persona Moral')	
    fecha_inicio_vigencia = fields.Date(string='Fecha de inicio de vigencia')	
    fecha_fin_vigencia = fields.Date(string='Fecha de fin de vigencia')
    display_name = fields.Char('Name', compute='_compute_display_name', readonly=True,store= True)        


    @api.depends('descripcion')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.descripcion} - [{rec.c_regimenfiscal} ...]"      
    
    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None,order=None):
        args = list(args or [])
        if name :
            args += ['|', ('name', operator, name), ('c_regimenfiscal', operator, name)]
        return self._search(args, limit=limit,order=order, access_rights_uid=name_get_uid)


    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  

        regimen_list = self.env['helper.open'].updatecatalog('cfdi_regimen_fiscal')

        for regimen in regimen_list:
            regimen_dict = {}

            cfdi_regimen = self.env['account.fiscal.position'].search([("c_regimenfiscal","=",regimen.get("c_regimenfiscal"))])

            regimen_dict["c_regimenfiscal"] = regimen.get("c_regimenfiscal")
            regimen_dict["descripcion"] = regimen.get("descripcion")
            regimen_dict["fisica"] = regimen.get("fisica")
            regimen_dict["moral"] = regimen.get("moral")
            regimen_dict["name"] = regimen.get("descripcion")

            if cfdi_regimen:
                cfdi_regimen.update(regimen_dict)
            else:
                self.env['account.fiscal.position'].create(regimen_dict)
