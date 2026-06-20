# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging


class ClaveProdServicios(models.Model):
    _name = 'cfdi.clave_prod_serv'
    _description=u"Catálogo de productos / servicios."
    _rec_name = 'descripcion'

    c_claveprodserv = fields.Text(string='Clave producto/servicio')
    descripcion = fields.Char(string='Descripción')
    fechainiciovigencia = fields.Date(string='Inicio de Vigencia') #viene vacio
    fechafinvigencia = fields.Date(string='Fin de la Vigencia')	 #viene vacio
    incluir_iva_trasladado = fields.Char(string='Incluir IVA Traslado')	
    incluir_ieps_trasladado = fields.Char(string='Incluir IEPS Trasladado')
    complemento_que_debe_incluir = fields.Char(string='Complemento que debe incluir') #viene vacio
    palabras_similares = fields.Char(string='Palabras Similares')  
    display_name = fields.Char('Name', compute='_compute_display_name', readonly=True,store= True) 
     

    @api.depends('descripcion')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.c_claveprodserv} - [{rec.descripcion[0:30]} ...]"  

    
    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None,order=None):
        args = list(args or [])
        if name :
            args += ['|', ('descripcion', operator, name), ('c_claveprodserv', operator, name)]
        return self._search(args, limit=limit, order=order, access_rights_uid=name_get_uid)
    
    def sincroniza(self):

        """ 
        Consulta el API para obtener para obtener informacion de los catalogos y
        actualizar los registros ya existentes
        """  

        prod_serv_list = self.env['helper.open'].updatecatalog('cfdi_clave_prod_serv')

        for prod_serv in prod_serv_list:
            prod_serv_dict = {}

            cfdi_prod_serv = self.env['cfdi.clave_prod_serv'].search([("c_claveprodserv","=",prod_serv.get("c_claveprodserv"))])

            prod_serv_dict["c_claveprodserv"] = prod_serv.get("c_claveprodserv")
            prod_serv_dict["descripcion"] = prod_serv.get("descripcion")
            prod_serv_dict["fechainiciovigencia"] = prod_serv.get("fechainiciovigencia")
            prod_serv_dict["fechafinvigencia"] = prod_serv.get("fechafinvigencia")
            prod_serv_dict["incluir_iva_trasladado"] = prod_serv.get("incluir_iva_trasladado")
            prod_serv_dict["incluir_ieps_trasladado"] = prod_serv.get("incluir_ieps_trasladado")
            prod_serv_dict["complemento_que_debe_incluir"] = prod_serv.get("complemento_que_debe_incluir")
            prod_serv_dict["palabras_similares"] = prod_serv.get("palabras_similares")

            if cfdi_prod_serv:
                cfdi_prod_serv.update(prod_serv_dict)
            else:
                self.env['cfdi.clave_prod_serv'].create(prod_serv_dict)
