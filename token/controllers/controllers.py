# -*- coding: utf-8 -*-
from odoo import http

# class Diot(http.Controller):
#     @http.route('/token/token/', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/token/token/objects/', auth='public')
#     def list(self, **kw):
#         return http.request.render('token.listing', {
#             'root': '/token/token',
#             'objects': http.request.env['token.token'].search([]),
#         })

#     @http.route('/token/token/objects/<model("token.token"):obj>/', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('token.object', {
#             'object': obj
#         })