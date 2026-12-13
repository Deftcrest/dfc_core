from odoo.tests import TransactionCase, tagged

from odoo.addons.dfc_core.tools import binary_to_bytes, bytes_to_binary


@tagged("post_install", "-at_install")
class TestCore(TransactionCase):
    def test_binary_roundtrip(self):
        for raw in (b"", b"00123", bytes(range(256))):
            self.assertEqual(binary_to_bytes(bytes_to_binary(raw)), raw)

    def test_import_manager_and_batch(self):
        self.assertTrue(self.env.ref("dfc_core.group_import_manager").exists())
        self.assertIn("dfc.batch.mixin", self.env)
