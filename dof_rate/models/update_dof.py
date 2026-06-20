# -*- coding: utf-8 -*-

from bs4 import BeautifulSoup
from urllib.request import urlopen
import ssl
from collections import defaultdict
from datetime import datetime, timedelta

from odoo import fields, models



class ResCurrencyRateProviderInherit(models.Model):
    _inherit = "res.currency.rate.provider"

    service = fields.Selection(
        selection_add=[("DOF", "Diario oficial de la Federación")],
        ondelete={"DOF": "set default"},
    )

    def paridad_dolar_dof(self,i_day, i_mounth, i_year, f_day, f_mounth, f_year ):
        
        flag_rate = True
        content = defaultdict(dict)
        url = "https://dof.gob.mx/indicadores_detalle.php?cod_tipo_indicador=158&dfecha={}%2F{}%2F{}&hfecha={}%2F{}%2F{}".format( i_day, i_mounth, i_year, f_day, f_mounth, f_year)
        
        ssl_context = ssl._create_unverified_context()
        contents = urlopen(url, context=ssl_context).read()
        soup = BeautifulSoup( contents )
        table = soup.find('table', class_='Tabla_borde')
        rows = table.find_all('td', class_='txt')   

        for row in rows:
            if flag_rate == True:
                date_rate = row.text.strip()
                date_rate = datetime.strptime(date_rate, '%d-%m-%Y')
                if date_rate.weekday() == 4:
                    date_rate = date_rate + timedelta(days=3)
                else:
                    date_rate = date_rate + timedelta(days=1)
                date_rate = date_rate.strftime('%Y-%m-%d')
                flag_rate = False
                continue
            if flag_rate == False :
                content[date_rate]['USD'] = 1/float(row.text.strip())
                content[date_rate]['MXN'] = '1.0'
                flag_rate = True

        return content
    

    def _get_supported_currencies(self):
        self.ensure_one()
        if self.service != "DOF":
            return super()._get_supported_currencies()
        return ["USD"]

    def _obtain_rates(self, base_currency, currencies, date_from, date_to):
        self.ensure_one()
        if self.service != "DOF":
            return super()._obtain_rates(
                base_currency, currencies, date_from, date_to
            )
        return self.paridad_dolar_dof(
            date_from.strftime('%d'),
            date_from.strftime('%m'),
            str(date_from.year),
            date_to.strftime('%d'),
            date_to.strftime('%m'),
            str(date_to.year),
        )