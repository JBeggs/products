"""Tests for impalavleis and grandchicks supplier registration and scraper modules."""
import unittest
from pathlib import Path

from shared.suppliers import SUPPLIERS, get_supplier, get_suppliers


class FrozenMeatSupplierRegistrationTests(unittest.TestCase):
    """Test that frozen meat suppliers are properly registered."""

    def test_impalavleis_registered(self):
        """impalavleis should be in SUPPLIERS."""
        self.assertIn("impalavleis", SUPPLIERS)

    def test_grandchicks_registered(self):
        """grandchicks should be in SUPPLIERS."""
        self.assertIn("grandchicks", SUPPLIERS)

    def test_impalavleis_info_correct(self):
        """impalavleis SupplierInfo should have correct values."""
        info = get_supplier("impalavleis")
        self.assertIsNotNone(info)
        self.assertEqual(info.slug, "impalavleis")
        self.assertEqual(info.display_name, "Impala Vleis Brits")
        self.assertEqual(info.module_name, "impalavleis.scrape_impalavleis")
        self.assertTrue(info.supports_interactive)

    def test_grandchicks_info_correct(self):
        """grandchicks SupplierInfo should have correct values."""
        info = get_supplier("grandchicks")
        self.assertIsNotNone(info)
        self.assertEqual(info.slug, "grandchicks")
        self.assertEqual(info.display_name, "Grandchicks")
        self.assertEqual(info.module_name, "grandchicks.scrape_grandchicks")
        self.assertTrue(info.supports_interactive)

    def test_impalavleis_in_supplier_list(self):
        """impalavleis should appear in get_suppliers() list."""
        suppliers = get_suppliers()
        slugs = [s["slug"] for s in suppliers]
        self.assertIn("impalavleis", slugs)

    def test_grandchicks_in_supplier_list(self):
        """grandchicks should appear in get_suppliers() list."""
        suppliers = get_suppliers()
        slugs = [s["slug"] for s in suppliers]
        self.assertIn("grandchicks", slugs)

    def test_impalavleis_output_dir_exists(self):
        """impalavleis output directory should exist."""
        info = get_supplier("impalavleis")
        self.assertTrue(info.output_dir.parent.exists(), f"Expected {info.output_dir.parent} to exist")

    def test_grandchicks_output_dir_exists(self):
        """grandchicks output directory should exist."""
        info = get_supplier("grandchicks")
        self.assertTrue(info.output_dir.parent.exists(), f"Expected {info.output_dir.parent} to exist")


class FrozenMeatScraperModuleTests(unittest.TestCase):
    """Test that scraper modules can be imported."""

    def test_impalavleis_module_importable(self):
        """impalavleis scraper module should be importable."""
        try:
            import impalavleis.scrape_impalavleis as mod
            self.assertTrue(hasattr(mod, "SUPPLIER_SLUG"))
            self.assertEqual(mod.SUPPLIER_SLUG, "impalavleis")
            self.assertTrue(hasattr(mod, "run_scrape_session"))
            self.assertTrue(hasattr(mod, "scrape_current_page"))
        except ImportError as e:
            self.fail(f"Failed to import impalavleis.scrape_impalavleis: {e}")

    def test_grandchicks_module_importable(self):
        """grandchicks scraper module should be importable."""
        try:
            import grandchicks.scrape_grandchicks as mod
            self.assertTrue(hasattr(mod, "SUPPLIER_SLUG"))
            self.assertEqual(mod.SUPPLIER_SLUG, "grandchicks")
            self.assertTrue(hasattr(mod, "run_scrape_session"))
            self.assertTrue(hasattr(mod, "scrape_current_page"))
        except ImportError as e:
            self.fail(f"Failed to import grandchicks.scrape_grandchicks: {e}")

    def test_impalavleis_has_correct_host(self):
        """impalavleis should have correct HOST constant."""
        import impalavleis.scrape_impalavleis as mod
        self.assertEqual(mod.HOST, "shop.impalavleis.co.za")

    def test_grandchicks_has_correct_host(self):
        """grandchicks should have correct HOST constant."""
        import grandchicks.scrape_grandchicks as mod
        self.assertEqual(mod.HOST, "grandchicks.com")


if __name__ == "__main__":
    unittest.main()
