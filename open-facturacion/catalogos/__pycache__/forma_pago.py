# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging
import requests
import json

class FormaPago(models.Model):
    _name = 'cfdi.forma_pago'
    _description = u"Catálogo de formas de pago."
    _order ='c_forma_pago asc'
    _rec_name = "descripcion"

    _logger = logging.getLogger(__name__)

    c_forma_pago = fields.Char(string='c_FormaPago',index=True)
    descripcion = fields.Char(string='Descripción')
    bancarizado = fields.Char(string='Bancarizado')
    num_op = fields.Char(string='Número de operación')
    rfc_emisor = fields.Char(string='RFC del Emisor de la cuenta ordenante')
    cuenta_ordenante = fields.Char(string='Cuenta Ordenante')	
    patron_cta_ordenante = fields.Char(string='Patrón para cuenta ordenante')	
    rfc_emisor_cta_benef = fields.Char(string='RFC del Emisor/Cuenta de Beneficiario')	
    cta_benenf = fields.Char(string='Cuenta del Benenficiario')
    patron_cta_benef = fields.Char(string='Patrón para la cuenta Beneficiaria')	
    tipo_cad_pago = fields.Char(string='Tipo Cadena Pago')	
    nom_banco_emisor_cta_ord_ext = fields.Char(string='Nombre del Banco emisor de la cuenta ordenante en caso de extranjero')	
    fecha_inicio_de_vigencia = fields.Date(string='Fecha inicio de vigencia')	
    fecha_fin_de_vigencia = fields.Date(string='Fecha fin de vigencia')
    display_name = fields.Char('Name', compute='_compute_display_name', readonly=True,store= True)      
     

    @api.depends('descripcion')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.descripcion} - [{rec.c_forma_pago} ...]"  
                
    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, name_get_uid=None,order=None):
        args = list(args or [])
        if name :
            args += ['|', ('descripcion', operator, name), ('c_forma_pago', operator, name)]
        return self._search(args, limit=limit,order=order, access_rights_uid=name_get_uid)
    

    def sincroniza(self):

        obj_forma_pago = self.env['cfdi.forma_pago']
        helpers = self.env['helper.open']
        updatecatalog = helpers.updatecatalog('cfdi_forma_pago')

        arr_forma_pago = updatecatalog
        for ws_forma_pago in arr_forma_pago:
                None
                arr_uso = obj_forma_pago.search([("c_forma_pago","=",ws_forma_pago["c_forma_pago"])]);
                metodo = {}
                if len(arr_uso)>0:
                    metodo = arr_uso[0]
                metodo["c_forma_pago"] = ws_forma_pago["c_forma_pago"]
                metodo["descripcion"] = ws_forma_pago["descripcion"]
                metodo["bancarizado"] = ws_forma_pago["bancarizado"]
                if "num_op" in ws_forma_pago:
                    metodo["num_op"] = ws_forma_pago["num_op"]
                if "rfc_emisor" in ws_forma_pago:
                    metodo["rfc_emisor"] = ws_forma_pago["rfc_emisor"]
                if "cuenta_ordenante" in ws_forma_pago:
                    metodo["cuenta_ordenante"] = ws_forma_pago["cuenta_ordenante"]
                if "patron_cta_ordenante" in ws_forma_pago:
                    metodo["patron_cta_ordenante"] = ws_forma_pago["patron_cta_ordenante"]
                if "rfc_emisor_cta_benef" in ws_forma_pago:
                    metodo["rfc_emisor_cta_benef"] = ws_forma_pago["rfc_emisor_cta_benef"]
                if "cta_benenf" in ws_forma_pago:
                    metodo["cta_benenf"] = ws_forma_pago["cta_benenf"]
                if "patron_cta_benef" in ws_forma_pago:
                    metodo["patron_cta_benef"] = ws_forma_pago["patron_cta_benef"]
                if "tipo_cad_pago" in ws_forma_pago:
                    metodo["tipo_cad_pago"] = ws_forma_pago["tipo_cad_pago"]
                if "nom_banco_emisor_cta_ord_ext" in ws_forma_pago:
                    metodo["nom_banco_emisor_cta_ord_ext"] = ws_forma_pago["nom_banco_emisor_cta_ord_ext"]
                if "fecha_inicio_de_vigencia" in ws_forma_pago:
                    metodo["fecha_inicio_de_vigencia"] = ws_forma_pago["fecha_inicio_de_vigencia"]
                if "fecha_fin_de_vigencia" in ws_forma_pago:
                    metodo["fecha_fin_de_vigencia"] = ws_forma_pago["fecha_fin_de_vigencia"]

                if len(arr_uso)>0:
                    obj_forma_pago.update(metodo)
                else:
                    obj_forma_pago.create(metodo)
        else:
            None;