{
    "name": "Deftcrest Core",
    "summary": "Shared import permissions, CSV and Excel readers, GTIN checks and batch progress for Deftcrest add-ons",
    "version": "18.0.0.1.5",  # rewritten per Odoo version by tools/build_release.py
    "category": "Warehouse",
    "author": "Deftcrest",
    "website": "https://deftcrest.com",
    "license": "LGPL-3",
    "depends": ["base", "product"],
    "data": [
        "security/dfc_security.xml",
    ],
    "images": ["static/description/banner.gif", "static/description/banner.png"],
}
