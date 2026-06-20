# -*- coding: utf-8 -*-
{
    'name': "Constancia Fiscal",

    'summary': """Actualizar campos con el pdf de constancia fiscal""",

    'description': """Este modulo agiliza el cargado de constancia fiscal en el cliente""",

    'author': "Open Solution",
    'website': "http://www.opensolution.com.mx",

    'category': 'OpenSolution',
    'version': '17.0.1.0.0',

    'depends': ['base', 'open-facturacion'],

    'data': [
        'security/ir.model.access.csv',
        'views/client_pdf.xml',
    ],
    'installable': True,
    'application': False,
}
