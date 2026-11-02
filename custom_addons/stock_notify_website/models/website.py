import base64
from pathlib import Path

from odoo import api, models


class Website(models.Model):
    _inherit = "website"

    @api.model
    def _alyaskin_refresh_site_identity(self):
        """Apply the brand and attach homepage content to the active site page."""
        website = self.env.ref("website.default_website", raise_if_not_found=False)
        if not website:
            return
        if website.name != "Alya Skin":
            website.with_context(no_cow=True).write({"name": "Alya Skin"})
        logo_path = Path(__file__).resolve().parent.parent / "static/img/alyaskin-logo.svg"
        logo_data = base64.b64encode(logo_path.read_bytes())
        if website.logo != logo_data:
            website.with_context(no_cow=True).write({"logo": logo_data})
        company_partner = website.company_id.partner_id
        identity_updates = {}
        if website.company_id.name != "Alya Skin":
            website.company_id.with_context(no_cow=True).write({"name": "Alya Skin"})
        if company_partner.name != "Alya Skin":
            identity_updates["name"] = "Alya Skin"
        if company_partner.street in (
            "Adresse fictive - démonstration universitaire",
            "3575 Fake Buena Vista Avenue",
        ):
            identity_updates["street"] = False
        if company_partner.street2:
            identity_updates["street2"] = False
        if company_partner.email != "alyaskin@gmail.com":
            identity_updates["email"] = "alyaskin@gmail.com"
        if company_partner.country_id.code != "MA":
            morocco = self.env["res.country"].search([("code", "=", "MA")], limit=1)
            if morocco:
                identity_updates["country_id"] = morocco.id
        contact_updates = {}
        if company_partner.city != "El Jadida":
            contact_updates["city"] = "El Jadida"
        if company_partner.phone != "06 56 04 27 32":
            contact_updates["phone"] = "06 56 04 27 32"
        identity_updates.update(contact_updates)
        if identity_updates:
            company_partner.with_context(no_cow=True).write(identity_updates)

        page = self.env["website.page"].search([
            ("url", "=", "/"),
            ("website_id", "=", website.id),
        ], order="id desc", limit=1)
        if page:
            page_updates = {}
            if (not page.website_meta_title or page.website_meta_title == "Home"
                    or "Fès" in page.website_meta_title):
                page_updates["website_meta_title"] = (
                    "Parapharmacie et soins beauté à El Jadida | Alya Skin"
                )
            if (not page.website_meta_description
                    or page.website_meta_description.startswith("This is the homepage")
                    or "Fès" in page.website_meta_description):
                page_updates["website_meta_description"] = (
                    "Découvrez les soins visage, l’hydratation et les essentiels beauté "
                    "de la sélection Alya Skin à El Jadida, Maroc."
                )
            if page_updates:
                page.with_context(no_cow=True).write(page_updates)
        homepage_view = self.env.ref(
            "stock_notify_website.alyaskin_homepage", raise_if_not_found=False
        )
        if page and homepage_view and homepage_view.inherit_id != page.view_id:
            homepage_view.with_context(no_cow=True).write({
                "inherit_id": page.view_id.id,
            })
        for page_url, xmlid in (
            ("/contactus", "stock_notify_website.alya_contact_page"),
        ):
            contact_page = self.env["website.page"].search([
                ("url", "=", page_url),
            ], order="id desc", limit=1)
            contact_view = self.env.ref(xmlid, raise_if_not_found=False)
            if contact_page and contact_view and contact_view.inherit_id != contact_page.view_id:
                contact_view.with_context(no_cow=True).write({
                    "inherit_id": contact_page.view_id.id,
                })
        thanks_page = self.env["website.page"].search([
            ("url", "=", "/contactus-thank-you"),
        ], order="id desc", limit=1)
        if thanks_page:
            thanks_view = self.env["ir.ui.view"].search([
                ("key", "=", "stock_notify_website.alyaskin_contact_thanks_dynamic"),
                ("website_id", "=", website.id),
            ], limit=1)
            if not thanks_view:
                thanks_view = self.env["ir.ui.view"].with_context(no_cow=True).create({
                    "name": "Alya Skin - Coordonnées de confirmation",
                    "type": "qweb",
                    "key": "stock_notify_website.alyaskin_contact_thanks_dynamic",
                    "website_id": website.id,
                    "inherit_id": thanks_page.view_id.id,
                    "arch_db": """<data>
                        <xpath expr=\"//div[hasclass('col-lg-4')][.//h5]\" position=\"replace\">
                            <div class=\"col-lg-4 offset-lg-1 alyaskin-contact-details\">
                                <t t-set=\"alya_company_contact\" t-value=\"website.company_id.partner_id.sudo()\"/>
                                <h5>Contacter Alya Skin</h5>
                                <ul class=\"list-unstyled mb-0 ps-2\">
                                    <li t-if=\"alya_company_contact.city\"><i class=\"fa fa-map-marker fa-fw me-2\"/><span t-out=\"alya_company_contact.city\"/>, Maroc</li>
                                    <li t-if=\"alya_company_contact.phone\"><i class=\"fa fa-phone fa-fw me-2\"/><a t-att-href=\"'tel:' + alya_company_contact.phone.replace(' ', '')\" t-out=\"alya_company_contact.phone\"/></li>
                                    <li t-if=\"alya_company_contact.email\"><i class=\"fa fa-1x fa-fw fa-envelope me-2\"/><a t-att-href=\"'mailto:' + alya_company_contact.email\" t-out=\"alya_company_contact.email\"/></li>
                                </ul>
                            </div>
                        </xpath>
                    </data>""",
                })
