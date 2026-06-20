# -*- coding: utf-8 -*-
# from odoo import http


# class DofRate(http.Controller):
#     @http.route('/dof_rate/dof_rate', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/dof_rate/dof_rate/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('dof_rate.listing', {
#             'root': '/dof_rate/dof_rate',
#             'objects': http.request.env['dof_rate.dof_rate'].search([]),
#         })

#     @http.route('/dof_rate/dof_rate/objects/<model("dof_rate.dof_rate"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('dof_rate.object', {
#             'object': obj
#         })
