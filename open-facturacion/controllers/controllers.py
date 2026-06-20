# -*- coding: utf-8 -*-
# from odoo import http


# class OrendainReports(http.Controller):
#     @http.route('/orendain_reports/orendain_reports', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/orendain_reports/orendain_reports/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('orendain_reports.listing', {
#             'root': '/orendain_reports/orendain_reports',
#             'objects': http.request.env['orendain_reports.orendain_reports'].search([]),
#         })

#     @http.route('/orendain_reports/orendain_reports/objects/<model("orendain_reports.orendain_reports"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('orendain_reports.object', {
#             'object': obj
#         })
