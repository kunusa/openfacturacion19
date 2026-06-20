# -*- coding: utf-8 -*-
{
    'name': "OpenSolution Connector - Gestión de Tokens",
    
    'summary': """
        Conexión segura.
        Administración centralizada de tokens de autenticación, renovación automática.""",

    'description': """
        **Módulo de Gestión de Tokens**

        **Funcionalidades clave:**
        ✅ Autenticación automatizada
        ✅ Generación y renovación inteligente de tokens de acceso
        ✅ Gestión centralizada de credenciales (usuario, contraseña, URL del servicio)
        ✅ Validación de vigencia de tokens con notificaciones
        ✅ Integración lista para complementos de facturación electrónica
        ✅ Soporte para múltiples ambientes (producción/pruebas)

        **Beneficios:**
        ✔ Cumplimiento con normativa SAT para autenticación en servicios PAC
        ✔ Elimina errores por tokens expirados
        ✔ Interfaz unificada para administración de conexiones
        ✔ Configuración en un solo lugar para todos los módulos opensolution

        **Compatibilidad:**
        • Odoo 17.0+
        • PACs autorizados por el SAT México
        • CFDI 4.0

        **Soporte Técnico:**
        Open Solution
        📞 +52 33 3620 8814
        ✉ soporte@opensolution.com.mx
        🌐 https://erp.opensolution.com.mx
    """,
    
    'author': "Open Solution",
    'website': "https://erp.opensolution.com.mx",
    'license': 'OPL-1',
    
    'category': 'OpenSolution/OpenSolution',
    'version': '17.0.1.0.0',
    
    'depends': ['base'],
    
    'data': [
		'security/security.xml',
		'security/ir.model.access.csv',
		'data/parametros.xml',
		'views/config_api.xml',
	],
    
    'demo': [
        'demo/demo.xml',
    ],
    
    # Configuración para Odoo Store
    'images': [
		'static/description/thumbnail.jpeg'
    ],
    'price': 0.00,
    'currency': 'USD',
    'support': 'soporte@opensolution.com.mx',
    
    'installable': True,
    'application': True,
    'auto_install': False,
    
    # Para certificación Odoo Store
    'external_dependencies': {
        'python': ['requests'],
    },
}