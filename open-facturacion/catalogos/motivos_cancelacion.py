from odoo import api, fields, models


class CMotivosCancelacion(models.Model):
    _name = 'cfdi.motivos_cancelacion'
    _description = 'Catalogos de motivos de cancelacion'

    name = fields.Char(string='Descripcion')
    c_motivo = fields.Char(string='Clave')
    
    #Este catalogo no existe

    def sincroniza(self):

        """ 
            Consulta el API para obtener para obtener informacion de los catalogos y
            actualizar los registros ya existentes
        """  

        mot_cancelacion_list = self.env['helper.open'].updatecatalog('cfdi_motivos_cancelacion')

        for motivo_cancelacion in mot_cancelacion_list:

            mot_cancelacion_dict = {}

            cfdi_motivo_cancelacion = self.env['cfdi.motivos_cancelacion'].search([("c_motivo","=",motivo_cancelacion.get("c_motivo"))])

            mot_cancelacion_dict["c_motivo"] = motivo_cancelacion.get("c_motivo")
            mot_cancelacion_dict["name"] = motivo_cancelacion.get("descripcion")

            if cfdi_motivo_cancelacion:
                cfdi_motivo_cancelacion.update(mot_cancelacion_dict)
            else:
                self.env['cfdi.motivos_cancelacion'].create(mot_cancelacion_dict)
