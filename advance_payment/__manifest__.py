# -*- coding: utf-8 -*-
{
    'name': "open-anticipos-cfdi",
    
    'summary': """
        Gestión profesional de anticipos con CFDI 4.0 para México.
        Integración completa con facturación electrónica y validación SAT.""",
    
    'description': """
        **Módulo de Gestión de Anticipos CFDI 4.0 para México**

        **Funcionalidades clave:**
        ✅ Registro y seguimiento de anticipos en órdenes de venta
        ✅ Generación automática de CFDI de anticipo válido ante el SAT
        ✅ Aplicación automática de anticipos a facturas finales
        ✅ Configuración flexible de políticas de anticipo
        ✅ Integración con módulo de facturación electrónica open-facturacion-40
        ✅ Reportes detallados de anticipos pendientes/aplicados

        **Beneficios:**
        ✔ Cumplimiento fiscal con regulaciones mexicanas
        ✔ Flujo automatizado desde anticipo hasta factura final
        ✔ Reducción de errores manuales
        ✔ Transparencia en el manejo de pagos anticipados

        **Compatibilidad:**
        • Odoo 17.0
        • Requiere módulo open-facturacion-40

        **Soporte:**
        Open Solution
        📞 +52 33 3620 8814
        ✉ soporte@opensolution.com.mx
        🌐 https://erp.opensolution.com.mx
    """,
    
    'author': "Open Solution",
    'website': "https://erp.opensolution.com.mx",
    'license': 'OPL-1',
    
    # Category reference: usa la misma categoría que tu módulo principal
    'category': 'OpenSolution/OpenSolution',
    'version': '17.0.1.0.0',
    
    # Dependencias incluyendo tu módulo de facturación
    'depends': ['sale', 'account', 'open-facturacion'],
    
    'data': [
        'security/ir.model.access.csv',
        'data/advance_data.xml',
        # 'data/anticipos_sequence.xml',
        'views/sale_order_views.xml',
        'views/account_move_views.xml',
        'views/advance_payment_views.xml',
        # 'views/res_config_settings_views.xml',
        # 'report/anticipos_report_views.xml',
    ],
    
    # Configuración para Odoo Store
    'images': [
        'static/description/icon.png',
    ],

    'price': 149.00,
    'currency': 'USD',
    'support': 'soporte@opensolution.com.mx',
    
    'installable': True,
    'application': True,
    'auto_install': False,
    
    # Para certificación Odoo Store
    'external_dependencies': {
        'python': [],
    },
}