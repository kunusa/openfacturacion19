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
    fecha_inicio_de_vigencia = fields.Date(string='Fecha inicio de vigencia')	#no viene
    fecha_fin_de_vigencia = fields.Date(string='Fecha fin de vigencia') #no viene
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
        return self._search(args, limit=limit, order=order, access_rights_uid=name_get_uid)
    

    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  

        forma_pago_list = self.env['helper.open'].updatecatalog('cfdi_forma_pago')

        for forma_pago in forma_pago_list:
            forma_pago_dict = {}

            cfdi_forma_pago = self.env['cfdi.forma_pago'].search([("c_forma_pago","=",forma_pago.get("c_forma_pago"))])
            

            forma_pago_dict["c_forma_pago"] = forma_pago.get("c_forma_pago")
            forma_pago_dict["descripcion"] = forma_pago.get("descripcion")
            forma_pago_dict["bancarizado"] = forma_pago.get("bancarizado")


            forma_pago_dict["num_op"] =  forma_pago.get("num_op")
            forma_pago_dict["rfc_emisor"] =  forma_pago.get("rfc_emisor")
            forma_pago_dict["cuenta_ordenante"] =  forma_pago.get("cuenta_ordenante")
            forma_pago_dict["patron_cta_ordenante"] =  forma_pago.get("patron_cta_ordenante")
            forma_pago_dict["rfc_emisor_cta_benef"] =  forma_pago.get("rfc_emisor_cta_benef")
            forma_pago_dict["cta_benenf"] =  forma_pago.get("cta_benenf")
            forma_pago_dict["patron_cta_benef"] =  forma_pago.get("patron_cta_benef")
            forma_pago_dict["tipo_cad_pago"] =  forma_pago.get("tipo_cad_pago")
            forma_pago_dict["nom_banco_emisor_cta_ord_ext"] =  forma_pago.get("nom_banco_emisor_cta_ord_ext")
            forma_pago_dict["fecha_inicio_de_vigencia"] =  forma_pago.get("fecha_inicio_de_vigencia")
            forma_pago_dict["fecha_fin_de_vigencia"] =  forma_pago.get("fecha_fin_de_vigencia")

            if cfdi_forma_pago:
                cfdi_forma_pago.update(forma_pago_dict)
            else:
                self.env['cfdi.forma_pago'].create(forma_pago_dict)
