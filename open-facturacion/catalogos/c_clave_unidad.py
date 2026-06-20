# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging
import requests
import json

class ClaveUnidad(models.Model):
    _name = 'cfdi.clave_unidad'
    _rec_name = 'nombre'
    _description =u'Catálogo de unidades de medida para los conceptos en el CFDI. Version 2.0'

    _logger = logging.getLogger(__name__)

    c_claveunidad = fields.Char(string="Clave Unidad", required=True)	
    nombre = fields.Char()
    display_name = fields.Char('Name', compute='_compute_display_name', readonly=True,store= True)
    descripcion = fields.Char()
    nota = fields.Text()
    fecha_de_inicio_de_vigencia = fields.Date(string='Inicio de Vigencia')# siempre es none	
    fecha_de_fin_de_vigencia = fields.Date(string='Fin de Vigencia')#siempre es none
    simbolo = fields.Char()
   
    
    @api.depends('nombre')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.c_claveunidad} - [{rec.nombre} ...]"   

                 
    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None,order=None):
        args = list(args or [])
        if name :
            args += ['|', ('nombre', operator, name), ('c_claveunidad', operator, name)]
        return self._search(args, limit=limit,order=order, access_rights_uid=name_get_uid)
    
    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """          

        clave_list = self.env['helper.open'].updatecatalog('cfdi_clave_unidad')

        for clave_unidad in clave_list:
            clave_dict = {}

            cfdi_clave = self.env['cfdi.clave_unidad'].search([("c_claveunidad","=",clave_unidad.get("c_claveunidad"))])
            
            clave_dict["c_claveunidad"] = clave_unidad.get("c_claveunidad")
            clave_dict["nombre"] = clave_unidad.get("nombre")
            clave_dict["descripcion"] = clave_unidad.get("descripcion","")
            clave_dict["simbolo"] = clave_unidad.get("simbolo","")
            clave_dict["nota"] = clave_unidad.get("nota","")

            if cfdi_clave:
                cfdi_clave.update(clave_dict)
            else:
                self.env['cfdi.clave_unidad'].create(clave_dict)
