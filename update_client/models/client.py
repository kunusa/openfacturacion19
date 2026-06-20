# -*- coding: utf-8 -*-

import base64

import json
import os
import re
from datetime import datetime
import shutil
import subprocess
import tempfile
import unicodedata
import html as html_lib
import ssl
import urllib.parse
import urllib.request

from odoo import fields, models
from odoo.exceptions import ValidationError


class UpdateClientPartner(models.Model):
    _inherit = "res.partner"

    # PDF adicional del cliente (se guarda como attachment en ir.attachment)
    archivo_pdf_cliente = fields.Binary(string="Archivo PDF", attachment=True)
    archivo_pdf_cliente_filename = fields.Char(string="Nombre del archivo PDF")

    def action_open_update_client_wizard(self):
        """Abre el wizard para cargar el PDF (visible también tras crear/guardar el contacto)."""
        self.ensure_one()

        return {
            "type": "ir.actions.act_window",
            "name": "Actualizar cliente",
            "res_model": "update.client.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_partner_id": self.id},
        }

    def action_validate_archivo_pdf_cliente(self):
        """Valida que el contenido subido corresponde a un PDF real."""
        for rec in self:
            if not rec.archivo_pdf_cliente:
                continue

            if rec.archivo_pdf_cliente_filename and not rec.archivo_pdf_cliente_filename.lower().endswith(".pdf"):
                raise ValidationError(
                    "El archivo '%s' no tiene extensión .pdf." % rec.archivo_pdf_cliente_filename
                )

            try:
                pdf_bytes = base64.b64decode(rec.archivo_pdf_cliente)
            except Exception:
                raise ValidationError("El contenido del archivo no es válido.")

            # Típicamente los PDFs inician con: %PDF-...
            if not pdf_bytes.lstrip().startswith(b"%PDF"):
                raise ValidationError("El archivo no parece ser un PDF válido.")

        return True

    @classmethod
    def _extract_siat_validator_url(cls, payload):
        """
        Convierte un payload “crudo” del QR en la URL de validador QR del SAT.
        Ejemplo: el QR a veces regresa URL + RFC + texto de librería.
        """
        if not payload:
            return None

        # Tomamos la primera URL que coincida con el validador SAT
        m = re.search(
            r"(https://siat\.sat\.gob\.mx/app/qr/faces/pages/mobile/validadorqr\.jsf\?[^\s]+)",
            payload,
            flags=re.IGNORECASE,
        )
        return m.group(1) if m else None

    @classmethod
    def _extract_https_url_from_qr_payload(cls, payload):
        """Primer enlace https del QR (SAT u otro)."""
        if not payload:
            return None
        sat = cls._extract_siat_validator_url(payload)
        if sat:
            return sat
        first = payload.strip().split("\n")[0].strip()
        if first.lower().startswith("https://"):
            m = re.match(r"(https://\S+)", first)
            if m:
                return m.group(1).rstrip(".,);")
        m = re.search(r"(https://[^\s]+)", payload)
        return m.group(1).rstrip(".,);") if m else None

    @classmethod
    def _ssl_context_for_legacy_https(cls):
        """
        SAT (y otros sitios viejos) pueden usar DH pequeño; OpenSSL SECLEVEL=2
        lanza SSL: DH_KEY_TOO_SMALL. Bajar a SECLEVEL=1 solo para esta petición.
        """
        ctx = ssl.create_default_context()
        try:
            ctx.set_ciphers("DEFAULT:@SECLEVEL=1")
        except (ssl.SSLError, ValueError):
            pass
        return ctx

    @classmethod
    def _fetch_siat_validator_page_text(cls, url, timeout=15):
        """Descarga la página apuntada por el link del QR (HTML -> texto plano)."""
        if not url:
            return ""

        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Odoo-QR-Validator/1.0",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            },
        )
        kw = {"timeout": timeout}
        if url.lower().startswith("https://"):
            kw["context"] = cls._ssl_context_for_legacy_https()
        with urllib.request.urlopen(req, **kw) as resp:
            raw = resp.read()

        # JSF normalmente usa UTF-8, pero hacemos decode seguro
        try:
            html = raw.decode("utf-8", errors="ignore")
        except Exception:
            html = str(raw)

        # Tags -> espacio, entidades -> unicode
        text = re.sub(r"<[^>]+>", " ", html)
        text = html_lib.unescape(text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    @classmethod
    def _regimen_mas_reciente_por_fecha_alta(cls, norm):
        """
        En la sección fiscal del validador SAT pueden aparecer varios bloques:
        Regimen: ... Fecha de alta: DD-MM-YYYY
        Se elige el régimen cuya fecha de alta sea la más reciente.
        """
        if not norm:
            return None
        # Pares (descripción del régimen, fecha DD-MM-YYYY)
        pairs = re.findall(
            r"Regimen\s*:\s*(.+?)\s*Fecha\s*de\s*alta\s*:\s*(\d{1,2}-\d{1,2}-\d{4})",
            norm,
            flags=re.IGNORECASE,
        )
        best_desc = None
        best_dt = None
        for desc, fecha_str in pairs:
            desc = (desc or "").strip()
            if not desc:
                continue
            try:
                dt = datetime.strptime(fecha_str.strip(), "%d-%m-%Y")
            except ValueError:
                continue
            if best_dt is None or dt > best_dt:
                best_dt = dt
                best_desc = desc
        if best_desc:
            return best_desc
        # Fallback: primer régimen sin poder comparar fechas
        m = re.search(
            r"Regimen\s*:\s*(.*?)\s*Fecha\s*de\s*alta\s*:",
            norm,
            flags=re.IGNORECASE,
        )
        return m.group(1).strip() if m else None

    @classmethod
    def _extract_rfc_from_siat_validator_url(cls, url):
        """Ej. ...validadorqr.jsf?D1=10&D2=1&D3=17030108319_REMC840505784 -> REMC840505784"""
        if not url or "validadorqr" not in url.lower():
            return None
        try:
            q = urllib.parse.urlparse(url)
            params = urllib.parse.parse_qs(q.query)
            d3 = (params.get("D3") or [""])[0]
            if "_" in d3:
                rfc = d3.rsplit("_", 1)[-1].strip().upper()
                if re.match(r"^[A-Z&0-9]{12,13}$", rfc):
                    return rfc
        except Exception:
            pass
        return None

    @classmethod
    def _parse_siat_validator_page_text(cls, page_text):
        """
        Interpreta el texto del validador del SAT y extrae:
        RFC, Nombre, Apellido Paterno, Apellido Materno, CP, Número exterior, Régimen.
        """
        if not page_text:
            return {}

        norm = cls._normalize_qr_text(page_text)

        def pick_regex(patterns):
            for pat in patterns:
                m = re.search(pat, norm, flags=re.IGNORECASE)
                if m:
                    val = m.group(1).strip()
                    if val:
                        return val
            return None

        nombre = pick_regex([r"Nombre\s*:\s*(.*?)\s*Apellido\s*Paterno\s*:"])
        apellido_paterno = pick_regex([r"Apellido\s*Paterno\s*:\s*(.*?)\s*Apellido\s*Materno\s*:"])
        apellido_materno = pick_regex([r"Apellido\s*Materno\s*:\s*(.*?)\s*Fecha\s*Nacimiento\s*:"])

        cp = pick_regex([r"\bCP\s*:\s*([0-9]{4,10})\b"])
        numero_exterior = pick_regex(
            [
                r"Numero\s*exterior\s*:\s*([0-9]+)",
                r"Numero\s*exterior\s*:\s*([0-9]+)\s*Numero\s*interior",
            ]
        )

        numero_interior = pick_regex(
            [
                r"Numero\s*interior\s*:\s*([0-9]+)",
                r"Numero\s*exterior\s*:\s*[0-9]+\s*Numero\s*interior\s*:\s*([0-9]+)",
            ]
        )

        entidad_federativa = pick_regex(
            [
                r"Entidad\s*Federativa\s*:\s*(.*?)\s*Municipio\s*o\s*delegacion",
                r"Entidad\s*Federativa\s*:\s*([^\n\r]+)",
            ]
        )

        municipio = pick_regex(
            [
                r"Municipio\s*o\s*delegacion\s*:\s*(.*?)\s*Colonia",
                r"Municipio\s*o\s*delegacion\s*:\s*([^\n\r]+)",
            ]
        )

        colonia = pick_regex(
            [
                r"Colonia\s*:\s*(.*?)\s*Tipo\s*de\s*vialidad",
                r"Colonia\s*:\s*([^\n\r]+)",
            ]
        )

        correo_electronico = pick_regex(
            [
                r"Correo\s*electronico\s*:\s*(.*?)\s*AL\s*:\s*",
                r"Correo\s*electronico\s*:\s*(.*?)(?:\s*AL\s*:|\s*$)",
            ]
        )

        # RFC en encabezado: "El RFC: REMC840505784, tiene asociada..."
        rfc = None
        for src in (page_text, norm):
            m_rfc = re.search(
                r"El\s+RFC\s*:\s*([A-Z0-9&]{12,13})(?:\s*,|\s+tiene|\b)",
                src,
                flags=re.IGNORECASE,
            )
            if m_rfc:
                rfc = m_rfc.group(1).strip().upper()
                break

        # Varios regímenes en "Características fiscales": quedarse con el de Fecha de alta más reciente
        regimen = cls._regimen_mas_reciente_por_fecha_alta(norm)

        return {
            "rfc": rfc,
            "nombre": nombre,
            "apellido_paterno": apellido_paterno,
            "apellido_materno": apellido_materno,
            "cp": cp,
            "numero_exterior": numero_exterior,
            "regimen": regimen,
            "entidad_federativa": entidad_federativa,
            "municipio": municipio,
            "colonia": colonia,
            "numero_interior": numero_interior,
            "correo_electronico": correo_electronico,
        }

    @staticmethod
    def _normalize_qr_text(value):
        """Normaliza para poder buscar sin problemas de tildes."""
        if not value:
            return ""
        # Quita acentos: "Régimen" -> "Regimen"
        value = unicodedata.normalize("NFKD", value)
        return "".join(ch for ch in value if not unicodedata.combining(ch))

    @classmethod
    def _parse_qr_payload(cls, payload):
        """
        Intenta parsear distintos formatos comunes:
        - JSON
        - querystring: key=value&key2=value2
        - texto con "Nombre: x; Apellido Paterno: y; ..."
        """
        if not payload:
            return {}

        # 1) JSON
        payload_stripped = payload.strip()
        if payload_stripped[:1] in ("{", "["):
            try:
                data = json.loads(payload_stripped)
                if isinstance(data, list) and data:
                    # Si el QR manda una lista de objetos, tomamos el primero
                    data = data[0]
                if isinstance(data, dict):
                    lower_map = {str(k).strip().lower(): v for k, v in data.items()}

                    def pick(*keys):
                        for k in keys:
                            v = lower_map.get(k.lower())
                            if v not in (None, ""):
                                return str(v)
                        return None

                    return {
                        "nombre": pick("nombre", "nombres"),
                        "apellido_paterno": pick("apellido_paterno", "apellidopaterno", "paterno", "apellido paterno"),
                        "apellido_materno": pick("apellido_materno", "apellidomaterno", "materno", "apellido materno"),
                        "cp": pick("cp", "codigo_postal", "codigo postal", "codigo_postal_receptor"),
                        "numero_exterior": pick(
                            "numero_exterior",
                            "numexterior",
                            "numero exterior",
                            "noexterior",
                            "no_exterior",
                        ),
                        "regimen": pick("regimen", "regimenfiscal", "regimen fiscal"),
                    }
            except Exception:
                pass

        # 2) querystring
        if "=" in payload and ("&" in payload or ";" in payload):
            try:
                # Soporta separador ; y &
                normalized = payload.replace(";", "&")
                qs = urllib.parse.parse_qs(normalized, keep_blank_values=True)
                # parse_qs regresa listas de valores
                lower_map = {str(k).strip().lower(): v[0] for k, v in qs.items() if v}

                def pick(*keys):
                    for k in keys:
                        v = lower_map.get(k.lower())
                        if v not in (None, ""):
                            return str(v)
                    return None

                return {
                    "nombre": pick("nombre", "nombres"),
                    "apellido_paterno": pick("apellido_paterno", "apellidopaterno", "paterno"),
                    "apellido_materno": pick("apellido_materno", "apellidomaterno", "materno"),
                    "cp": pick("cp", "codigo_postal", "codigo_postal_receptor"),
                    "numero_exterior": pick("numero_exterior", "numexterior", "no_exterior", "noexterior"),
                    "regimen": pick("regimen", "regimenfiscal", "regimen_fiscal"),
                }
            except Exception:
                pass

        # 3) Texto "Campo: valor; Campo2: valor2"
        s_norm = cls._normalize_qr_text(payload)

        def re_pick(patterns):
            for pat in patterns:
                m = re.search(pat, s_norm, flags=re.IGNORECASE)
                if m and m.group(1).strip():
                    return m.group(1).strip()
            return None

        return {
            "nombre": re_pick([r"nombre\s*[:=]\s*([^\n;|,]+)"]),
            "apellido_paterno": re_pick(
                [
                    r"apellido\s*paterno\s*[:=]\s*([^\n;|,]+)",
                    r"apellidopaterno\s*[:=]\s*([^\n;|,]+)",
                    r"paterno\s*[:=]\s*([^\n;|,]+)",
                ]
            ),
            "apellido_materno": re_pick(
                [
                    r"apellido\s*materno\s*[:=]\s*([^\n;|,]+)",
                    r"apellidomaterno\s*[:=]\s*([^\n;|,]+)",
                    r"materno\s*[:=]\s*([^\n;|,]+)",
                ]
            ),
            "cp": re_pick([r"\bcp\b\s*[:=]\s*([0-9]{4,10})", r"c\.?p\.?\s*[:=]\s*([0-9]{4,10})"]),
            "numero_exterior": re_pick(
                [
                    r"numero\s*exterior\s*[:=]\s*([^\n;|,]+)",
                    r"numexterior\s*[:=]\s*([^\n;|,]+)",
                    r"no\.?\s*exterior\s*[:=]\s*([^\n;|,]+)",
                    r"noexterior\s*[:=]\s*([^\n;|,]+)",
                ]
            ),
            "regimen": re_pick(
                [
                    r"regimen\s*[:=]\s*([^\n;|,]+)",
                    r"regimen\s*fiscal\s*[:=]\s*([^\n;|,]+)",
                    r"regimenfiscal\s*[:=]\s*([^\n;|,]+)",
                ]
            ),
        }

    @classmethod
    def _extract_qr_payload_from_pdf_first_page(cls, pdf_b64):
        """
        Extrae el contenido del QR desde la PRIMERA página del PDF.
        Requiere herramientas del sistema:
        - `pdftoppm` (ya parece existir en el contenedor)
        - `zbarimg` (normalmente viene con paquete `zbar-tools`)
        """
        if not shutil.which("pdftoppm"):
            raise ValidationError("No se encontró `pdftoppm` en el sistema. No se puede leer el QR.")
        if not shutil.which("zbarimg"):
            raise ValidationError(
                "No se encontró `zbarimg` en el sistema. Instala `zbar-tools` para poder leer el QR."
            )

        if not pdf_b64:
            raise ValidationError("No hay archivo PDF para procesar.")

        try:
            pdf_bytes = base64.b64decode(pdf_b64)
        except Exception:
            raise ValidationError("El contenido del PDF no es válido.")

        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_path = os.path.join(tmpdir, "constancia.pdf")
            with open(pdf_path, "wb") as f:
                f.write(pdf_bytes)

            out_prefix = os.path.join(tmpdir, "page")
            # Renderiza SOLO la primera página
            subprocess.run(
                ["pdftoppm", "-f", "1", "-l", "1", "-png", "-r", "300", pdf_path, out_prefix],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            # pdftoppm suele generar: out_prefix-1.png
            img_path = f"{out_prefix}-1.png"
            if not os.path.exists(img_path):
                # Fallback: buscar cualquier png generado
                pngs = [p for p in os.listdir(tmpdir) if p.lower().endswith(".png")]
                if not pngs:
                    raise ValidationError("No se pudo renderizar la primera página del PDF para leer el QR.")
                img_path = os.path.join(tmpdir, pngs[0])

            # --raw intenta imprimir el payload sin prefijos, pero lo limpiamos igual.
            res = subprocess.run(
                ["zbarimg", "--raw", img_path],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )

            out = (res.stdout or "").strip()
            if not out:
                raise ValidationError("No se detectó ningún QR en la primera página del PDF.")

            # Limpieza extra por si zbarimg regresa "QR-Code:..."
            m = re.search(r"QR-Code\s*:\s*(.*)", out, flags=re.IGNORECASE)
            if m:
                out = m.group(1).strip()

            url = cls._extract_https_url_from_qr_payload(out)
            if url:
                return url
            return out

    def action_actualizar_cliente(self):
        """Acción usada desde el engranaje para validar el PDF."""
        for rec in self:
            rec.action_validate_archivo_pdf_cliente()

            # Extraer QR de la primera página del PDF
            qr_payload = self._extract_qr_payload_from_pdf_first_page(rec.archivo_pdf_cliente)

            page_url = self._extract_https_url_from_qr_payload(qr_payload)
            rfc_from_url = (
                self._extract_rfc_from_siat_validator_url(page_url) if page_url else None
            )
            if page_url:
                try:
                    page_text = self._fetch_siat_validator_page_text(page_url)
                    parsed = self._parse_siat_validator_page_text(page_text)
                    if not parsed.get("rfc") and rfc_from_url:
                        parsed["rfc"] = rfc_from_url
                    if not any(
                        [
                            parsed.get("nombre"),
                            parsed.get("apellido_paterno"),
                            parsed.get("apellido_materno"),
                            parsed.get("cp"),
                            parsed.get("numero_exterior"),
                        ]
                    ):
                        rfc_pagina = parsed.get("rfc")
                        parsed = self._parse_qr_payload(qr_payload)
                        parsed["rfc"] = rfc_pagina or rfc_from_url or parsed.get("rfc")
                except Exception as e:
                    raise ValidationError(
                        "No se pudo abrir el enlace del QR para leer la página. "
                        "URL: %s Error: %s" % (page_url, str(e))
                    )
            else:
                parsed = self._parse_qr_payload(qr_payload)

            full_name = None
            if parsed.get("nombre") or parsed.get("apellido_paterno") or parsed.get("apellido_materno"):
                full_name = " ".join(
                    filter(
                        None,
                        [
                            parsed.get("nombre"),
                            parsed.get("apellido_paterno"),
                            parsed.get("apellido_materno"),
                        ],
                    )
                ).strip()

            rfc = parsed.get("rfc") or rfc_from_url
            if rfc:
                rec.vat = rfc
            if full_name:
                rec.name = full_name
            if parsed.get("cp"):
                rec.zip = parsed.get("cp")
            if parsed.get("numero_exterior"):
                rec.numero_ext = parsed.get("numero_exterior")
            if parsed.get("numero_interior"):
                rec.numero_int = parsed.get("numero_interior")
            if parsed.get("correo_electronico"):
                rec.email = parsed.get("correo_electronico")

            # Si el RFC es genérico (XAXX... / XEXX...), forzamos el país a México.
            if rfc in ("XAXX010101000", "XEXX010101000"):
                pass
            else:
                rec.country_id = self.env['res.country'].search([('code','=','MX')], limit=1).id
            # Datos de ubicación (validador SAT)
            if parsed.get("municipio"):
                rec.municipio = parsed.get("municipio")
            if parsed.get("colonia"):
                rec.colonia = parsed.get("colonia")
            if parsed.get("entidad_federativa"):
                entidad = (parsed.get("entidad_federativa") or "").strip()
                if len(entidad) >= 2:
                    state = self.env['res.country.state'].search(
                        [('name', 'ilike', entidad[:-2])],
                        limit=1,
                    )
                    if state:
                        rec.state_id = state.id

            if parsed.get("correo_electronico"):
                rec.email = parsed.get("correo_electronico")

            # Guardar Régimen en property_account_position_id por descripción aproximada
            if parsed.get("regimen"):
                regimen = (parsed.get("regimen") or "").strip()
                if len(regimen) >= 10:
                    fiscal_position = self.env['account.fiscal.position'].search(
                        [('name', 'ilike', regimen[-10:])],
                        limit=1,
                    )
                    if fiscal_position:
                        rec.property_account_position_id = fiscal_position.id


        return None
