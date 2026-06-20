# -*- coding: utf-8 -*-

from odoo import api, fields, models

class cfdi_res_config_settings_inherit(models.TransientModel):
	_inherit = 'res.config.settings'

	decimal_precision_type = fields.Selection([('precision', "Tecnico"), ('currency', "Divisa")], default='precision', string='Precisión decimal',
		help="""Este campo permite seleccionar el método de redondeo que se utilizará para el CFDI. Opciones: 
		1. **Técnico**: El dígito para el redondeo se tomará de los parámetros configurables establecidos en el sistema. Esto permite un mayor control sobre el redondeo. 
		2. **Divisa**: El dígito para el redondeo se tomará de la moneda que se esté utilizando en el registro actual. Esto asegura que el redondeo se realice de acuerdo con las normas de la divisa correspondiente. """)

	global_invoice_type = fields.Selection([('global', "Global"), ('product', "Producto")], default='global', string='Tipo de Factura Global',
		help="""Seleciona el metodo de llenado de la factura gloval:
		1. **Global**: Las lineas de las facturas usaran el producto configurado para marcar el total de la factura
		2. **Producto**: Las lineas se llenaran con cada producto de las facturas o ventas tal cual estan. """)

	product_global_invoice_id = fields.Many2one(comodel_name = 'product.template', string='Producto Global', config_parameter="open-facturacion.product_global_invoice_id")

	def set_values(self):
		super(cfdi_res_config_settings_inherit, self).set_values()
		self.env['ir.config_parameter'].sudo().set_param('open-facturacion.decimal_precision_type', self.decimal_precision_type)
		self.env['ir.config_parameter'].sudo().set_param('open-facturacion.global_invoice_type', self.global_invoice_type)

	@api.model
	def get_values(self):
		res = super(cfdi_res_config_settings_inherit, self).get_values()
		product_global_invoice_id = self.env['ir.config_parameter'].sudo().get_param('open-facturacion.product_global_invoice_id')

		if product_global_invoice_id:
			if product_global_invoice_id.isdigit():
				product_global_invoice_id = int(product_global_invoice_id)
			else:
				product_global_invoice_id = False

		res.update({
			'decimal_precision_type': self.env['ir.config_parameter'].sudo().get_param('open-facturacion.decimal_precision_type'),
			'global_invoice_type': self.env['ir.config_parameter'].sudo().get_param('open-facturacion.global_invoice_type'),
		})
		return res