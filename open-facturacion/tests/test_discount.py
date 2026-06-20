
from odoo.tests import TransactionCase, tagged
from odoo import fields
import random

# command: odoo  -d *bd* -i *modulo* --test-enable --stop-after-init --log-level=test

@tagged('post_install', '-at_install')
class TestDiscount(TransactionCase):
	def setUp(self):
		super(TestDiscount, self).setUp()

	# Receptor
	def test_timbrar_discount(self):
		metodo_pago_id = self.env['cfdi.metodo_pago'].create({
			'c_metodo_pago': 'PPD',
			'descripcion': 'Pago en parcialidades o diferido',
		})
		uso_cfdi_id = self.env['cfdi.uso_cfdi'].create({
			'c_uso_cfdi': 'G03',
			'descripcion': 'Gastos en general',
		})
		forma_pago_id = self.env['cfdi.forma_pago'].create({
			'c_forma_pago': '99',
			'descripcion': 'Por definir',
		})
		position_id = self.env['account.fiscal.position'].create({
			'c_regimenfiscal': '626',
			'name': 'Régimen Simplificado de Confianza',
		})
		partner_id = self.env['res.partner'].create({
			'name': 'ESCUELA KEMPER URGATE',
			'zip': '42501',
			'vat': 'EKU9003173C9',
			'email': 'chermosillo@opensolution.com',
			'metodo_pago_id': metodo_pago_id.id,
			'uso_cfdi_id': uso_cfdi_id.id,
			'forma_pago_id': forma_pago_id.id,
			'property_account_position_id': position_id.id,
		})
		# Emisor
		position2_id = self.env['account.fiscal.position'].create({
			'c_regimenfiscal': '601',
			'name': 'General de Ley Personas Morales',
		})
		prod_serv_id = self.env['cfdi.clave_prod_serv'].create({
			'c_claveprodserv': '56101500',
			'descripcion': 'Muebles',
		})
		clave_unidad_id = self.env['cfdi.clave_unidad'].create({
			'c_claveunidad': 'H87',
			'nombre': 'Pieza',
		})
		cfdi_impuesto = self.env['cfdi.impuestos'].create({
			'c_impuesto': '002',
			'descripcion': 'IVA',
			'retencion': 'Si',
			'traslado': 'Si',
			'local_o_federal': 'Federal'
		})

		cfdi_tipo_factor = self.env['cfdi.tipo_factor'].create({
			'tipo_factor': 'Tasa'
		})

		cfdi_tasa_cuota = self.env['cfdi.tasa_cuota'].create({
			'rango_o_fijo': 'Fijo',
			'valor_minimo': 0.00,
			'valor_maximo': 0.16,
			'impuesto': 'IVA',
			'factor': 'Tasa',
			'traslado': 'Sí',
			'retencion': 'No',
		})
		tax_id = self.env['account.tax'].create({
			'name': 'IVA(16%) VENTAS',
			'type_tax_use': 'sale',
			'amount_type': 'percent',
			'active': True,
			'amount': 16.0000,
			'tipo_impuesto_id': cfdi_impuesto.id,
			'tipo_factor_id': cfdi_tipo_factor.id,
			'tasa_o_cuota_id': cfdi_tasa_cuota.id,
			'traslado_retenido': 'TRAS'
		})
		categ_id = self.env['product.category'].create({
            'name': 'test category',
            'parent_id': False,
        })
		product_id = self.env['product.product'].create({
			'name': 'facturacion prueba',
			'sale_ok': True,
			'type': 'service',
			'invoice_policy': 'order',
			'list_price': 1000.00,
			'taxes_id': [(6, 0, [tax_id.id,])],
			'clave_prod_catalogo_sat_id':prod_serv_id.id,
			'clave_unidad_clave_catalogo_sat_id': clave_unidad_id.id,
			'standard_price':1500.33,
			'default_code':'Z-FAC001',
			'categ_id':categ_id.id,
		})

		discount = float(round(random.uniform(0.00, 99.99), 2))
		account_id = self.env['account.move'].create({
			'move_type': 'out_invoice',
			'invoice_date': fields.Date.from_string('2024-11-15'),
			'rfc_cliente_factura':partner_id.vat,
			'currency_id': 33,# 33 es pesos mexicanos, 2 Dolares
			'invoice_payment_term_id': 1,
			'partner_id': partner_id.id,
			'regimen_receptor': position_id.id,
			'regimen_emisor': position2_id.id,
			'metodo_pago_id': metodo_pago_id.id,
			'forma_pago_id': forma_pago_id.id,
			'uso_cfdi_id': uso_cfdi_id.id,
			'narration':' ',
            'invoice_line_ids': [{
				'product_id': product_id.id,
				'quantity': 1,
				'discount' : discount,
				'price_unit': product_id.standard_price,
				'tax_ids':[(6, 0, [tax_id.id,])],
				'price_subtotal':product_id.standard_price,
			}]
		})
		configuration_id = self.env['api.configuration'].create({
			'url': 'http://apt.opensolution.com.mx:8001/',
			'usuario': 'orendain',
			'contrasena': 'Orendain22.',
		})
		account_id.action_post()
		if configuration_id.url == 'http://apt.opensolution.com.mx:8001/':
			uuid = account_id.generaCFDI(configuration_id,test=True)
			print('**********************************************************************************')
			print('Descuento')
			print(discount)
			print(f'UUID dela funcion {uuid}')
			print(f'UUID en la factura {account_id.uuid}')
			print(f'Nombre de la compañia {account_id.company_id.name}')
			print(f'Nombre del cliente {account_id.partner_id.name}')
			print('**********************************************************************************')