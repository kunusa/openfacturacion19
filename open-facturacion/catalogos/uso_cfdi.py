# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging
import requests
import json

class UsoCFDI(models.Model):
    _name = 'cfdi.uso_cfdi'
    _description= 'Tabla de catalogo de uso de cfdi'
    _order ='c_uso_cfdi asc'
    _rec_name = "descripcion"

    c_uso_cfdi = fields.Char(string='c_UsoCFDI')	
    descripcion = fields.Char(string='Descripción')
    fisica = fields.Char(string='Física')
    moral = fields.Char(string='Moral')
    fecha_inicio_vigencia = fields.Date(string='Fecha inicio de vigencia')# no viene
    fecha_fin_vigencia = fields.Date(string='Fecha fin de vigencia')# no viene
    display_name = fields.Char('Name', compute='_compute_display_name', readonly=True,store= True)     

    
    @api.depends('descripcion')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.descripcion} - [{rec.c_uso_cfdi} ...]"  
    
    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None,order=None):
        args = list(args or [])
        if name :
            args += ['|', ('descripcion', operator, name), ('c_uso_cfdi', operator, name)]
        return self._search(args, limit=limit,order=order, access_rights_uid=name_get_uid)

    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  

        uso_cfdi_list = self.env['helper.open'].updatecatalog('cfdi_uso_cfdi')

        for uso_cfdi in uso_cfdi_list:
            uso_cfdi_dict = {}

            cfdi_uso = self.env['cfdi.uso_cfdi'].search([("c_uso_cfdi","=",uso_cfdi.get("c_uso_cfdi"))])

            uso_cfdi_dict["c_uso_cfdi"] = uso_cfdi.get("c_uso_cfdi")
            uso_cfdi_dict["descripcion"] = uso_cfdi.get("descripcion")
            uso_cfdi_dict["fisica"] = uso_cfdi.get("fisica")
            uso_cfdi_dict["moral"] = uso_cfdi.get("moral")
            uso_cfdi_dict["fecha_inicio_vigencia"] = uso_cfdi.get("fecha_inicio_vigencia")
            uso_cfdi_dict["fecha_fin_vigencia"] = uso_cfdi.get("fecha_fin_vigencia")

            if cfdi_uso:
                cfdi_uso.update(uso_cfdi_dict)
            else:
                self.env['cfdi.uso_cfdi'].create(uso_cfdi_dict)