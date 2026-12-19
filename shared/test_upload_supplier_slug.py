"""Tests for upload_product supplier_slug resolution and cost_price handling."""
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from shared.upload import _crm_cost_price, _crm_supplier_flat_delivery_cost


class UploadSupplierSlugTests(unittest.TestCase):
    """Test that supplier_slug is resolved before use in upload_product."""

    def test_crm_cost_price_with_import_supplier_uses_source_key(self):
        """Import suppliers should use {source}_price field for cost_price."""
        data = {
            "shein_price": 734,
            "cost": 880.8,
        }
        result = _crm_cost_price(data, "shein")
        self.assertEqual(result, "734")

    def test_crm_cost_price_with_non_import_supplier_uses_cost(self):
        """Non-import suppliers should use cost field for cost_price."""
        data = {
            "northernbolt_price": 100,
            "cost": 125,
        }
        result = _crm_cost_price(data, "northernbolt")
        self.assertEqual(result, "125")

    def test_crm_cost_price_import_fallback_to_cost(self):
        """Import suppliers fall back to cost when source_price is missing."""
        data = {"cost": 880.8}
        result = _crm_cost_price(data, "shein")
        self.assertEqual(result, "880.8")


class DeliveryIncludedInPriceTests(unittest.TestCase):
    """Test that supplier_delivery_cost is zeroed when delivery is baked in."""

    def test_delivery_included_returns_zero(self):
        """When delivery_included_in_price is True, return '0'."""
        data = {"delivery_included_in_price": True}
        result = _crm_supplier_flat_delivery_cost(data, {"delivery_cost": 100.0})
        self.assertEqual(result, "0")

    def test_delivery_not_included_returns_supplier_cost(self):
        """When delivery_included_in_price is False, return supplier delivery_cost."""
        data = {"delivery_included_in_price": False}
        result = _crm_supplier_flat_delivery_cost(data, {"delivery_cost": 100.0})
        self.assertEqual(result, "100.0")

    def test_no_delivery_flag_returns_supplier_cost(self):
        """When delivery_included_in_price is not set, return supplier delivery_cost."""
        data = {}
        result = _crm_supplier_flat_delivery_cost(data, {"delivery_cost": 100.0})
        self.assertEqual(result, "100.0")

    def test_override_takes_precedence(self):
        """Product-level supplier_delivery_cost override takes precedence."""
        data = {"supplier_delivery_cost": 50.0}
        result = _crm_supplier_flat_delivery_cost(data, {"delivery_cost": 100.0})
        self.assertEqual(result, "50.0")

    def test_delivery_included_overrides_override(self):
        """delivery_included_in_price=True takes precedence over override."""
        data = {"delivery_included_in_price": True, "supplier_delivery_cost": 50.0}
        result = _crm_supplier_flat_delivery_cost(data, {"delivery_cost": 100.0})
        self.assertEqual(result, "0")


if __name__ == "__main__":
    unittest.main()
