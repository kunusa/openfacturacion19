# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging
import requests
import json

class MetodoPago(models.Model):
    _name = 'cfdi.metodo_pago'
    _rec_name = "descripcion"

    _logger = logging.getLogger(__name__)

    c_metodo_pago = fields.Char("Codigo")	
    descripcion = fields.Char("Descripcion")	
    fecha_inicio_vigencia = fields.Date(string='Fecha de inicio de Vigencia')#No viene
    fecha_fin_vigencia = fields.Date(string='Fecha de Fin de Vigencia')#No viene
    display_name = fields.Char('Name', compute='_compute_display_name', readonly=True,store= True)     
     
    
    @api.depends('descripcion')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.descripcion} - [{rec.c_metodo_pago} ...]"  

    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None,order=None):
        args = list(args or [])
        if name :
            args += ['|', ('descripcion', operator, name), ('c_metodo_pago', operator, name)]
        return self._search(args, limit=limit, order=order, access_rights_uid=name_get_uid)
    

    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  

        metodo_pago_list = self.env['helper.open'].updatecatalog('cfdi_metodo_pago')

        for metodo_pago in metodo_pago_list:
            metodo_pago_dict = {}

            cfdi_metodo_pago = self.env['cfdi.metodo_pago'].search([("c_metodo_pago","=",metodo_pago.get("c_metodo_pago"))])


            metodo_pago_dict["c_metodo_pago"] = metodo_pago.get("c_metodo_pago")
            metodo_pago_dict["descripcion"] = metodo_pago.get("descripcion")

            if cfdi_metodo_pago:
                cfdi_metodo_pago.update(metodo_pago_dict)
            else:
                self.env['cfdi.metodo_pago'].create(metodo_pago_dict)
