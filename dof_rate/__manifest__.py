# -*- coding: utf-8 -*-
{
    'name': "Currency update DOF",
    "version": "19.0.1.0.0",
    "category": "Financial Management/Configuration",
    'summary': """ACtualiza el tipo de cambio (USD)""",
    'description': """
        Actualiza el tipo de cambio del dolar(USD) a pesos (MXN), cada dia de acuerdo al Diario Oficial de la Federación""",
    'author': "easyprocess-solutions",
    'price': 36,
    'currency': 'USD',
    'license': 'OPL-1',
    'support': "soporte@opensolution.com.mx",    
    'website': "https://www.opensolution.com.mx/",

    # any module necessary for this one to work correctly
    'depends': ['base', 'currency_rate_update'],

    'external_dependencies': {
        'python': ['beautifulsoup4'],
    },

    # always loaded
    'data': [
        #"security/ir.model.access.csv",
        #'views/update_dof.xml',
    ],

}
