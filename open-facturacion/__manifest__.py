# -*- coding: utf-8 -*-
{
    'name': "open-facturacion-40",

    'summary': """
        Módulo de Facturación CFDI 4.0 para México. Timbrado de comprobantes (I, E, P, T), cancelaciones, facturas globales y validación SAT integrada.""",

    'description': """
        **Módulo de Facturación Electrónica CFDI 4.0 para México**

        **Características principales:**
        ✅ Timbrado de CFDIs tipo Ingreso (I), Egreso (E), Pago (P) y Traslado (T)  
        ✅ Validación previa según requisitos SAT antes del timbrado  
        ✅ Generación de facturas globales con complementos fiscales  
        ✅ Cancelación simplificada de CFDIs (incluye manejo de acuse de cancelación)  
        ✅ Integración directa con principales PACs (Proof of Concept autorizados por el SAT)  
        ✅ Portal para clientes con consulta y descarga de facturas  
        ✅ Reportes fiscales preconfigurados (DIOT, contabilidad electrónica)  

        **Beneficios:**  
        ✔ Cumplimiento automático con regulaciones SAT  
        ✔ Reduce errores con validaciones integradas  
        ✔ Soporte técnico especializado en fiscalidad mexicana  
        ✔ Actualizaciones periódicas ante cambios normativos  

        **Requisitos:**  
        • Odoo 19.0 o superior  
        • Credenciales válidas de PAC  

        **Empresa:**  
        Open Solution S de RL de CV  
        📞 +52 33 3620 8814  
        ✉ info@opensolution.com.mx  
        🌐 https://erp.opensolution.com.mx  

        *Incluye soporte técnico y documentación completa.*
        """,

    # Configuración para Odoo Store
    'images': [
		'static/description/thumbnail.jpeg'
    ],

    'price': 0,
    'currency': 'USD',
    'support': "https://erp.opensolution.com.mx",
    'license': 'OPL-1',
    
    'author': "Open Solution",
    'website': "https://erp.opensolution.com.mx",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'OpenSolution/OpenSolution',
    'version': '19.0.1.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base', 'product', 'account', 'token', 'sale', 'payment'],

    'external_dependencies': {
        'python': ['requests', 'beautifulsoup4', 'xmltodict'],
    },

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'data/decimal_precision.xml',
        'data/parametros.xml',
        'data/email_template.xml',
        'views/catalogos/productos_servicios.xml',
        'views/catalogos/motivos_cancelacion.xml',
        'views/catalogos/uso_cfdi.xml',
        'views/catalogos/tipo_relacion.xml',
        'views/catalogos/clave_unidad.xml',
        'views/catalogos/regimen_fiscal.xml',
        'views/catalogos/forma_pago.xml',
        'views/catalogos/metodo_pago.xml',
        'views/catalogos/impuestos.xml',
        'views/catalogos/tasa_cuota.xml',
        'views/catalogos/tipo_factor.xml',
        'views/catalogos/bancos.xml',
        'views/catalogos/periodicidad.xml',
        'views/catalogos/meses.xml',
        'views/res_config_settings.xml', 
        'views/account_journal.xml',
        'views/account_move.xml',
        'views/sale_order.xml',
        'views/global_invoice_wizard.xml',
        'views/res_partner.xml',
        'views/account_payment_doctos.xml',
        'views/account_tax.xml',
        'views/product_template.xml',
        'views/account_payment.xml',
        'views/account_tax_detail.xml',
        'views/res_company.xml',
        'views/cron.xml',
        'views/menus.xml'
    ],
}
