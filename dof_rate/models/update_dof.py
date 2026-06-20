# -*- coding: utf-8 -*-

from bs4 import BeautifulSoup
from urllib.request import urlopen
import ssl
import xml.sax
from collections import defaultdict
from datetime import date, timedelta
from urllib.request import urlopen
from datetime import datetime

from odoo import _, api, fields, models



class ResCurrencyRateProviderInherit(models.Model):
    _inherit = "res.currency.rate.provider"

    service = fields.Selection(
        selection_add=[("ECB", "European Central Bank"),("DOF", "Diario oficial de la Federación")],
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
   
        print(content)
        
        return content
    

    def _get_supported_currencies(self):
        self.ensure_one()
        if self.service != "ECB"and  self.service != "DOF":
            return super()._get_supported_currencies()  # pragma: no cover
        
        if self.service == "DOF":
            return [
                "USD",
            ]


        # List of currencies obrained from:
        # https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip
        return [
            "USD",
            "JPY",
            "BGN",
            "CYP",
            "CZK",
            "DKK",
            "EEK",
            "GBP",
            "HUF",
            "LTL",
            "LVL",
            "MTL",
            "PLN",
            "ROL",
            "RON",
            "SEK",
            "SIT",
            "SKK",
            "CHF",
            "ISK",
            "NOK",
            "HRK",
            "RUB",
            "TRL",
            "TRY",
            "AUD",
            "BRL",
            "CAD",
            "CNY",
            "HKD",
            "IDR",
            "ILS",
            "INR",
            "KRW",
            "MXN",
            "MYR",
            "NZD",
            "PHP",
            "SGD",
            "THB",
            "ZAR",
            "EUR",
        ]

    def _obtain_rates(self, base_currency, currencies, date_from, date_to):
        self.ensure_one()
        if self.service != "ECB" and  self.service != "DOF":
            return super()._obtain_rates(
                base_currency, currencies, date_from, date_to
            )  # pragma: no cover
        invert_calculation = False
        if self.service == "DOF" :
            content = self.paridad_dolar_dof(date_from.strftime('%d'),date_from.strftime('%m'),str(date_from.year),date_to.strftime('%d'),date_to.strftime('%m'),str(date_to.year))
            return content
        if base_currency != "EUR":
            invert_calculation = True
            if base_currency not in currencies:
                currencies.append(base_currency)

        # Depending on the date range, different URLs are used
        url = "https://www.ecb.europa.eu/stats/eurofxref"
        if date_from == date_to and date_from == date.today():
            url = url + "/eurofxref-daily.xml"
        elif (date.today() - date_from) / timedelta(days=90) < 1.0:
            url = url + "/eurofxref-hist-90d.xml"
        else:
            url = url + "/eurofxref-hist.xml"

        handler = EcbRatesHandler(currencies, date_from, date_to)
        with urlopen(url) as response:
            xml.sax.parse(response, handler)
        content = handler.content
        if invert_calculation:
            for k in content.keys():
                base_rate = float(content[k][base_currency])
                for rate in content[k].keys():
                    content[k][rate] = str(float(content[k][rate]) / base_rate)
                content[k]["EUR"] = str(1.0 / base_rate)
        return content
    
class EcbRatesHandler(xml.sax.ContentHandler):
    def __init__(self, currencies, date_from, date_to):
        self.currencies = currencies
        self.date_from = date_from
        self.date_to = date_to
        self.date = None
        self.content = defaultdict(dict)

    def startElement(self, name, attrs):
        if name == "Cube" and "time" in attrs:
            self.date = fields.Date.from_string(attrs["time"])
        elif name == "Cube" and all([x in attrs for x in ["currency", "rate"]]):
            currency = attrs["currency"]
            rate = attrs["rate"]
            if (
                (self.date_from is None or self.date >= self.date_from)
                and (self.date_to is None or self.date <= self.date_to)
                and currency in self.currencies
            ):
                self.content[self.date.isoformat()][currency] = rate