# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.exceptions import ValidationError
from odoo.tools import mute_logger
from odoo.tests import TransactionCase, tagged

# command: odoo  -d *bd* -i *modulo* --test-enable --stop-after-init --log-level=test

@tagged('post_install', '-at_install')
class TestCfdi(TransactionCase):
    def setUp(self):
        super(TestCfdi, self).setUp()

    def test_get_emisor(self):
        company = self.env['res.company'].create({
            'name': 'Mi Empresa',
            'company_registry': 'ABC123',
            # 'property_account_position_id': 23
        })
        emisor = self.env['cfdi.nodes'].get_emisor(company)
        print(emisor)
    
    def test_get_receptor(self): 
        partner = self.env['res.partner'].create({
            'name': 'Empresa normal',
            'zip': '45234',
            'vat': "CURM9607313I7"
        })
        global_partner = self.env['res.partner'].create({
            'name': 'Empresa Global',
            'zip': '45234',
            'vat': "XAXX010101000"
        })
        external_partner =self.env['res.partner'].create({
            'name': 'Empresa Extranjera',
            'zip': '45234',
            'vat': "XEXX010101000"
        })
        test = [partner, global_partner, external_partner]
        journal = self.env['account.journal'].create({
            'name': 'Diario mamalón',
            'code': 'M1996',
            'type': 'sale',
        })
        
        for rec in test:
            invoice = self.env['account.move'].create({
            'partner_id': rec.id,
            'name': 'test',
            'journal_id': journal.id
            })
            receptor = self.env['cfdi.nodes'].get_receptor(rec,'I')
            print(receptor)

    def test_get_conceptos(self):

        partner = self.env['res.partner'].create({
            'name': 'Empresa normal',
            'zip': '45234',
            'vat': "CURM9607313I7"
        })

        currency = self.env['res.currency'].create({
            'name': 'MX2',
            'rate': '1',
            'full_name': 'Mexican peso',
            'active': True,
            'currency_unit_label': 'Pesos',
            'currency_subunit_label': 'Centavos',
            'rounding': 0.010000,
            'symbol': '$',
            'decimal_places': 2,
            'position': 'after'
        })

        cfdi_producto = self.env['cfdi.clave_prod_serv'].create({
            'c_claveprodserv': '50202200',
            'descripcion': 'Bebidas alcoholicas'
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

        tax = self.env['account.tax'].create({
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

        cfdi_clave = self.env['cfdi.clave_unidad'].create({
            'c_claveunidad': 'H87',
            'nombre': 'PIEZA'
        })

        product = self.env['product.template'].create({
            'name': 'Tequila',
            'clave_prod_catalogo_sat_id':cfdi_producto.id,
            'clave_unidad_clave_catalogo_sat_id':cfdi_clave.id,
            'default_code': '40405010'
        })

        concepto_p = self.env['cfdi.nodes'].get_conceptos("P",product,5,32,currency,partner,currency)
        concepto_e = self.env['cfdi.nodes'].get_conceptos("E",product,3,322,currency,partner,currency)
        concepto_i = self.env['cfdi.nodes'].get_conceptos("I",product,45,4,currency,partner,currency,tax)
        print(concepto_p)
        print(concepto_e)
        print(concepto_i)

    def test_get_comprobante(self):

        comprobante = self.env['cfdi.nodes'].get_comprobante("RP","P17979","2024-07-12T12:38:25","01","USD","I","PUE","44950","17.8288","Pago inmediato")

        print(comprobante)

    def test_get_catalogos(self):
        

        banco = self.env['cfdi.bancos'].create({
            'c_nombre': 'Scotiabank Inverlat, S.A.',
            'clave_institucion_financiera': '044'
        })

        clave_unidad = self.env['cfdi.clave_unidad'].create({
            'c_claveunidad': '36',
            'nombre': 'Pie cúbico por minuto por pie cuadrado',
            'descripcion': 'Se requiere factor de conversión',
            'simbolo': 'Las unidades marcadas como borradas en el catálogo internacional de UNECE, serán retenidas indefinidamente en las listas de códigos. En su caso, estas unidades podrán ser reinstalado a través del proceso de mantenimiento.',
            'nota': 'Ft³ / (min / ft²)'
        })

        impuesto = self.env['cfdi.impuestos'].create({
            'c_impuesto': '001',
            'descripcion': 'ISR',
            'retencion': 'Si',
            'traslado': 'No',
            'local_o_federal': 'Federal'
        })

        tasa_cuota = self.env['cfdi.tasa_cuota'].create({
            'rango_o_fijo': 'Fijo',
            'valor_minimo': 0.00,
            'valor_maximo': 0.16,
            'impuesto': 'IVA',
            'factor': 'Tasa',
            'traslado': 'Si',
            'retencion': 'No'
        })

        clave_producto = self.env['cfdi.clave_prod_serv'].create({
            'c_claveprodserv': '31181703',
            'descripcion': 'Deflectores de aceite',
            'incluir_iva_trasladado': 'Opcional',
            'incluir_ieps_trasladado': 'Opcional',
            'palabras_similares': 'Caja para empacar'
        })

        forma_pago = self.env['cfdi.forma_pago'].create({
            'c_forma_pago': '02',
            'descripcion': 'Cheque nominativo',
            'bancarizado': 'Si',
            'num_op': 'Opcional',
            'cuenta_ordenante': 'Opcional',
            'rfc_emisor': 'Opcional',
            'patron_cta_ordenante': '[0-9]{11}|[0-9]{18}',
            'rfc_emisor_cta_benef': 'Opcional',
            'cta_benenf': 'Opcional',
            'patron_cta_benef': '[0-9]{10,11}|[0-9]{15,16}|[0-9]{18}|[A-Z0-9_]{10,50}',
            'tipo_cad_pago': 'No',
            'nom_banco_emisor_cta_ord_ext': 'Si el RFC del emisor de la cuenta ordenante es XEXX010101000, este campo es obligatorio.'
        })

        meses = self.env['cfdi.c_meses'].create({
            'clave': '01',
            'description': 'Enero'
        })

        metodo_pago = self.env['cfdi.metodo_pago'].create({
            'c_metodo_pago': 'PUE',
            'descripcion': 'PAgo en una sola exhibición'
        })
    
        periodicidad = self.env['cfdi.c_periodicidad'].create({
            'clave': 'PUE',
            'description': 'PAgo en una sola exhibición'
        })

        tipo_realacion = self.env['cfdi.tipo_relacion'].create({
            'c_tipo_relacion': '01',
            'descripcion': 'Nota de crédito de los documentos relacionados'
        })       

        uso_cfdi = self.env['cfdi.uso_cfdi'].create({
            'c_uso_cfdi': 'D01',
            'descripcion': 'Honorarios médicos, dentales y gastos hospitalarios.',
            'fisica': 'Si',
            'moral': 'No'
        }) 

        print(banco)
        print(clave_unidad)
        print(impuesto)
        print(tasa_cuota)
        print(clave_producto)
        print(forma_pago)
        print(meses)
        print(metodo_pago)
        print(periodicidad)
        print(tipo_realacion)
        print(uso_cfdi)

    def test_get_cfdi_relacionados(self):
        node = self.env['cfdi.nodes'].get_cfdi_relacionados(
            '01',
            ['11111111-1111-1111-1111-111111111111', '22222222-2222-2222-2222-222222222222'],
        )
        self.assertEqual(node['TipoRelacion'], '01')
        self.assertEqual(
            node['CfdiRelacionado'],
            ['11111111-1111-1111-1111-111111111111', '22222222-2222-2222-2222-222222222222'],
        )

    def test_agregar_cfdi_relacionados_en_nota_credito(self):
        partner = self.env['res.partner'].create({
            'name': 'Cliente CFDI Relacionados',
            'zip': '44950',
            'vat': 'CURM9607313I7',
        })
        journal = self.env['account.journal'].create({
            'name': 'Ventas CFDI Rel',
            'code': 'VCR1',
            'type': 'sale',
        })
        tipo_relacion = self.env['cfdi.tipo_relacion'].create({
            'c_tipo_relacion': '01',
            'descripcion': 'Nota de crédito de los documentos relacionados',
        })
        factura_origen = self.env['account.move'].create({
            'partner_id': partner.id,
            'journal_id': journal.id,
            'move_type': 'out_invoice',
            'uuid': '11111111-1111-1111-1111-111111111111',
        })
        nota_credito = self.env['account.move'].create({
            'partner_id': partner.id,
            'journal_id': journal.id,
            'move_type': 'out_refund',
            'tipo_de_relacion_id': tipo_relacion.id,
            'invoice_relacionados': [(6, 0, [factura_origen.id])],
        })
        comprobante = {'Comprobante': {}}
        result = nota_credito._agregar_cfdi_relacionados(comprobante, self.env['cfdi.nodes'])
        relacionados = result['Comprobante']['CfdiRelacionados']
        self.assertEqual(relacionados['TipoRelacion'], '01')
        self.assertEqual(
            relacionados['CfdiRelacionado'],
            ['11111111-1111-1111-1111-111111111111'],
        )

    def test_sin_cfdi_relacionados_no_agrega_nodo(self):
        partner = self.env['res.partner'].create({
            'name': 'Cliente sin relación',
            'zip': '44950',
            'vat': 'CURM9607313I7',
        })
        journal = self.env['account.journal'].create({
            'name': 'Ventas sin rel',
            'code': 'VSR1',
            'type': 'sale',
        })
        factura = self.env['account.move'].create({
            'partner_id': partner.id,
            'journal_id': journal.id,
            'move_type': 'out_invoice',
        })
        comprobante = {'Comprobante': {}}
        result = factura._agregar_cfdi_relacionados(comprobante, self.env['cfdi.nodes'])
        self.assertNotIn('CfdiRelacionados', result['Comprobante'])