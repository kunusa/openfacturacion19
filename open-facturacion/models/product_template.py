
from odoo import models, fields, api

#Agrega el campo para seleccionar la clave de productos segun el catalogo del sat
class ProductTemplate(models.Model):
    _name = 'product.template'
    _inherit = 'product.template'

    clave_prod_catalogo_sat_id = fields.Many2one('cfdi.clave_prod_serv',string='Productos y Servicios', help='Clave Producto y Servicios segun el catalogo del sat')
    clave_unidad_clave_catalogo_sat_id = fields.Many2one('cfdi.clave_unidad',string='Clave Unidad', help='Unidad de medida utilizada segun el catalogo del sat')
    #fraccion_arancelaria_catalogo_sat_id = fields.Many2one('cfdi.fraccion_arancelaria',string='Fracción Arancelaria', help='Fracción Arancelaria según el catalogo del sat')
    #unidad_aduana = fields.Many2one(comodel_name='cfdi.unidad_aduana', string='Unidad Aduana', help="Unidad de Medida para operaciones de comercio exterior")