# -*- coding: utf-8 -*-

from odoo import models, api
from odoo.exceptions import ValidationError

class CfdiNodes(models.AbstractModel):
    _name = 'cfdi.nodes'
    _description = 'Nodos para Generación de Cfdi'

    def get_receptor(self, partner_id, doc_type) :
        """ Crea diccionario para Nodo Receptor facaturacion 4.0
            Args:
                doc_type (Char): Indica el tipo del CFDI (E,P,I,T,N)
                partner_id (Many2one) : Registo del res.partner 
            Returns:
                Dict: Nodo Receptor
        """
        if partner_id and partner_id:
            receptor = {
                "Rfc": partner_id.vat,
                "Nombre": partner_id.name,
                "DomicilioFiscalReceptor": partner_id.zip,
                "RegimenFiscalReceptor": partner_id.property_account_position_id.c_regimenfiscal,
                "UsoCFDI": partner_id.uso_cfdi_id.c_uso_cfdi,
            }
            
            if doc_type == 'P':
                receptor['UsoCFDI'] = "CP01"

            #si es factura global
            if partner_id.vat == "XAXX010101000":
                if doc_type in ["I","E","P"]:
                    receptor['UsoCFDI'] = "S01"
                    receptor['RegimenFiscalReceptor'] = '616'
                    receptor['DomicilioFiscalReceptor'] = self.env.user.company_id.zip
                else: 
                    return False
            #si es cliente extranjero
            if partner_id.vat == "XEXX010101000":
                if doc_type in ["I","E","P"]:
                    receptor['RegimenFiscalReceptor'] = '616'
                    receptor['DomicilioFiscalReceptor'] = self.env.user.company_id.zip
                else: 
                    return False
            return receptor
    
    def get_emisor(self,company_id):
        # se cambio de company register a vat
        emisor = {
            "Rfc": company_id.vat,
            "Nombre": company_id.name,
            "RegimenFiscal": company_id.clave_prod_catalogo_sat_id.c_regimenfiscal,
        }
        return emisor

    def get_conceptos(self,product_name,tipo_cfdi, product_id = False, cantidad = False, valor_unitario = False, company_currency_id = False, partner_id = False , currency_id = False,tax = False, descuento = False):
        """ Crea los conceptos de la factura
            Args:
                product_name (Char): Descripcion del produco
                tipo_cfdi (Char): Indica el tipo del CFDI (E,P,I)
                product_id (Many2one) : Registo del producto
                cantidad (Float): Cantidad del producto
                valor_unitario (Float): Valor unitario del producto
                company_currency_id (Many2one): Moneda de la compañia
                partner_id (Many2one): Registro del cliente
                currency_id (Many2one): Moneda de la factura
                tax (Many2Many): Impuesto de la linea del factura
                descuento (float): descuento de la linea de factura
            Returns:
                Dict: Diccionario de concepto
        """
        if tipo_cfdi == 'P':

            concepto = {
                'ClaveProdServ' : "84111506",
                'Cantidad' : "1",
                'ClaveUnidad' : "ACT",
                'Descripcion' : "Pago",
                'ObjetoImp' : "01",
                'ValorUnitario' : "0",
                'Importe' : "0"
            }          

            return concepto

        elif tipo_cfdi in ['E','I']: 

            concepto = {
                'ClaveProdServ' : product_id.clave_prod_catalogo_sat_id.c_claveprodserv,
                'Cantidad' : cantidad,
                'ClaveUnidad' : product_id.clave_unidad_clave_catalogo_sat_id.c_claveunidad,
                'Descripcion' : product_name,
                'ValorUnitario' : valor_unitario,
                'NoIdentificacion' : product_id.default_code,
                'Unidad' : product_id.clave_unidad_clave_catalogo_sat_id.nombre
            }

            if descuento:
                concepto['Descuento'] = descuento*cantidad
                valor_unitario = valor_unitario-descuento
            if tax:
                concepto['Impuestos'] =  self.get_impuestos(valor_unitario, currency_id, company_currency_id, partner_id,cantidad,product_id, tax)
                concepto['ObjetoImp'] = "02"
            else:
                concepto['ObjetoImp'] = "01"                

            return concepto

    def get_comprobante(self,serie,folio,fecha,forma_pago,moneda,tipo_comprobante,metodo_pago,codigo_postal,total,tipo_cambio= False,condiciones_pago= False):
        #FIXME se modifico falta modificar la documentacion
        #Si se modifica esta función, se debe modificar la dumentacion de esta función
        """ Crea el comprobante de la factura
            Args:
                serie (Char): Es el número de serie que utiliza el contribuyente para control interno de su información.
                folio (Char): Es el folio de control interno que asigna el contribuyente al comprobante.
                fecha (Char): Es la fecha y hora de expedición del comprobante fiscal. Se expresa en la forma AAAA-MM-DDThh:mm:ss. 
                forma_pago (Char): Clave de forma de pago con la que se liquidó el comprobante de operaciones. 
                moneda (Char): Se debe registrar la clave de la moneda utilizada para expresar los montos.
                tipo_comprobante (Char): Se debe registrar la clave con la que se identifica el tipo de comprobante fiscal para el contribuyente emisor.
                metodo_pago (Char): Se debe registrar la clave que corresponda depende si se paga en una sola exhibición o en parcialidades.
                tipo_cambio (Char): Se puede registrar el tipo de cambio FIX conforme a la moneda registrada en el comprobante.
                condiciones_pago (Char): Se pueden registrar las condiciones comerciales aplicables para el pago del comprobante fiscal.
                codigo_postal (Char): Se debe registrar el código postal del lugar de expedición del comprobante.
                total (Float): Es la suma del subtotal, menos los descuentos aplicables, más las contribuciones recibidas.
            Returns:
                Diccionario: Información que compone el comprobante
        """   

        invoice = {
                "Comprobante":{
                    "Version": "4.0",
                    "Serie": serie,
                    "Folio": folio,
                    "Fecha": fecha,
                    "NoCertificado": "",
                    "Moneda": moneda if tipo_comprobante == 'P' else moneda.name,
                    "TipoDeComprobante": tipo_comprobante,
                    "LugarExpedicion": codigo_postal
                }
            }

        if total > 0:
            invoice['Comprobante']['Total'] = total

        if tipo_comprobante != "P":
            invoice['Comprobante']['FormaPago'] = forma_pago
            invoice['Comprobante']['MetodoPago'] = metodo_pago

        if tipo_cambio:
            invoice['Comprobante']['TipoCambio'] = tipo_cambio

        if condiciones_pago:
            invoice['Comprobante']['CondicionesDePago'] = condiciones_pago
        
        if  tipo_comprobante != 'P' and moneda.id != self.env.user.company_id.currency_id.id:
            tc = self.env['helper.open'].get_rate(moneda,fecha)
            invoice['Comprobante']['TipoCambio'] = tc

        return invoice
        
    def get_impuestos(self, valor_unitario,currency_id, company_currency_id, partner_id,cantidad,product_id,tax):
        translados = [] 
        retenciones = []
        impuestos = {}
        helper_open_obj = self.env['helper.open']
        decimales = helper_open_obj.precision_digits()
        for linea in tax:
            line_computed = linea.compute_all(valor_unitario,currency=currency_id or company_currency_id,quantity=cantidad,product=product_id,partner=partner_id)['taxes']
            for imp in line_computed:
                if (linea.traslado_retenido is None) or (not linea.traslado_retenido):
                    raise ValidationError(f"FACT00001: El impuesto {linea.name} no  tiene asignado si es Traslado o Retencion")
                if linea.traslado_retenido == "TRAS":
                        translado ={
                            "Base":  valor_unitario*cantidad,
                            "Impuesto": linea.tipo_impuesto_id.c_impuesto,
                            "TipoFactor": linea.tipo_factor_id.tipo_factor,
                            "TasaOCuota": "{:02.6f}".format(linea.tasa_o_cuota_id.valor_maximo),
                            "Importe": round(imp['amount'],decimales)    
                        }
                        translados.append(translado)
                elif linea.traslado_retenido == "RET":
                        retencion ={
                            "Base": valor_unitario,
                            "Impuesto": linea.tipo_impuesto_id.c_impuesto,
                            "TipoFactor": linea.tipo_factor_id.tipo_factor,
                            "TasaOCuota": "{:02.6f}".format(linea.tasa_o_cuota_id.valor_maximo),
                            "Importe": abs(round(imp['amount'],decimales))             
                        }
                        retenciones.append(retencion) 
            if len(translados) > 0 :
                impuestos["Traslados"]= translados 
            if len(retenciones) > 0 :
                impuestos["Retenciones"]= retenciones 
        return impuestos

    def get_global(self,modelo,cfdi):
        if modelo.partner_id.vat == "XAXX010101000":
            global_info = {
                "Periodicidad": modelo.c_periodicidad.clave,
                "Meses": modelo.c_meses.clave,  
                "Año": modelo.year,   
            }
            cfdi['Comprobante']['InformacionGlobal']= global_info
        return cfdi

    def get_cfdi_relacionados(self, tipo_relacion, uuids):
        """Arma el nodo CfdiRelacionados del comprobante para el PAC."""
        return {
            "TipoRelacion": tipo_relacion,
            "CfdiRelacionado": list(uuids),
        }

