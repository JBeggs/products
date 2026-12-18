"""Tests for pricing floor, delivery-in-price, and supplier tier coverage."""
import unittest
from pathlib import Path
from unittest.mock import patch

from shared.config import (
    SUPPLIERS_USING_TIERED_MARKUP,
    add_delivery_to_price,
    get_supplier_delivery,
    get_tier_multipliers,
    load_scraper_config,
)
from shared.utils import (
    MINIMUM_MARKUP_MULTIPLIER,
    apply_tiered_markup,
    calculate_full_pricing,
    calculate_supplier_cost,
)


class PricingFloorTests(unittest.TestCase):
    """Test that pricing never goes below cost × minimum multiplier."""

    def test_floor_enforced_on_low_multiplier(self):
        """Even if a tier multiplier is below floor, price stays above cost × 1.05."""
        cost = 100.0
        sale_cents = 10000

        with patch("shared.utils.calculate_supplier_cost", return_value=cost):
            with patch("shared.config.get_tier_multipliers", return_value=[(float("inf"), 0.5)]):
                with patch("shared.config.get_scrape_company_slug", return_value=None):
                    price = apply_tiered_markup(sale_cents, "test_supplier")
                    expected_floor = cost * MINIMUM_MARKUP_MULTIPLIER
                    self.assertGreaterEqual(price, expected_floor)
                    self.assertEqual(price, expected_floor)

    def test_floor_not_applied_when_multiplier_is_adequate(self):
        """When tier multiplier is above floor, it's used directly."""
        cost = 100.0
        sale_cents = 10000

        with patch("shared.utils.calculate_supplier_cost", return_value=cost):
            with patch("shared.config.get_tier_multipliers", return_value=[(float("inf"), 1.5)]):
                with patch("shared.config.get_scrape_company_slug", return_value=None):
                    price = apply_tiered_markup(sale_cents, "test_supplier")
                    self.assertEqual(price, 150.0)

    def test_all_configured_tiers_produce_positive_margin(self):
        """Verify all configured supplier tiers result in price > cost."""
        cfg = load_scraper_config()
        supplier_tiers = cfg.get("supplier_tiers", {})

        for supplier, tiers in supplier_tiers.items():
            for tier in tiers:
                mult = tier.get("multiplier", 1.0)
                self.assertGreaterEqual(
                    mult,
                    1.0,
                    f"Supplier {supplier!r} has below-cost multiplier {mult} at threshold {tier.get('threshold')}",
                )


class SupplierTierCoverageTests(unittest.TestCase):
    """Test that every supplier in SUPPLIERS_USING_TIERED_MARKUP has global tiers."""

    def test_all_tiered_suppliers_have_global_tiers(self):
        """Every supplier in SUPPLIERS_USING_TIERED_MARKUP must have tiers in scraper_config.json."""
        cfg = load_scraper_config()
        supplier_tiers = cfg.get("supplier_tiers", {})

        missing = []
        for supplier in SUPPLIERS_USING_TIERED_MARKUP:
            if supplier not in supplier_tiers:
                missing.append(supplier)

        self.assertEqual(
            missing,
            [],
            f"Missing global tiers for suppliers: {', '.join(sorted(missing))}",
        )

    def test_get_tier_multipliers_returns_tiers_for_all_tiered_suppliers(self):
        """get_tier_multipliers() should return non-empty list for all tiered suppliers."""
        for supplier in SUPPLIERS_USING_TIERED_MARKUP:
            tiers = get_tier_multipliers(supplier)
            self.assertTrue(
                tiers,
                f"get_tier_multipliers({supplier!r}) returned empty; expected tiers",
            )


class ThresholdAwareDeliveryTests(unittest.TestCase):
    """Test delivery-in-price logic with thresholds."""

    def test_below_threshold_adds_delivery(self):
        """When cost < free_delivery_threshold, add delivery_cost."""
        with patch(
            "shared.config.get_supplier_delivery",
            return_value={"delivery_cost": 100.0, "free_delivery_threshold": 500.0},
        ):
            final, delivery = add_delivery_to_price(200.0, "test_supplier", cost_price_zar=300.0)
            self.assertEqual(delivery, 100.0)
            self.assertEqual(final, 300.0)

    def test_at_threshold_no_delivery(self):
        """When cost >= free_delivery_threshold, delivery is free."""
        with patch(
            "shared.config.get_supplier_delivery",
            return_value={"delivery_cost": 100.0, "free_delivery_threshold": 500.0},
        ):
            final, delivery = add_delivery_to_price(600.0, "test_supplier", cost_price_zar=500.0)
            self.assertEqual(delivery, 0.0)
            self.assertEqual(final, 600.0)

    def test_above_threshold_no_delivery(self):
        """When cost > free_delivery_threshold, delivery is free."""
        with patch(
            "shared.config.get_supplier_delivery",
            return_value={"delivery_cost": 100.0, "free_delivery_threshold": 500.0},
        ):
            final, delivery = add_delivery_to_price(800.0, "test_supplier", cost_price_zar=600.0)
            self.assertEqual(delivery, 0.0)
            self.assertEqual(final, 800.0)

    def test_delivery_cost_only_no_threshold(self):
        """When only delivery_cost is set (no threshold), always add delivery."""
        with patch(
            "shared.config.get_supplier_delivery",
            return_value={"delivery_cost": 80.0},
        ):
            final, delivery = add_delivery_to_price(500.0, "test_supplier", cost_price_zar=400.0)
            self.assertEqual(delivery, 80.0)
            self.assertEqual(final, 580.0)

    def test_no_delivery_config_adds_nothing(self):
        """When supplier has no delivery config, no delivery is added."""
        with patch("shared.config.get_supplier_delivery", return_value={}):
            final, delivery = add_delivery_to_price(500.0, "test_supplier", cost_price_zar=400.0)
            self.assertEqual(delivery, 0.0)
            self.assertEqual(final, 500.0)

    def test_threshold_only_no_delivery_cost(self):
        """When only free_delivery_threshold is set without delivery_cost, no delivery added."""
        with patch(
            "shared.config.get_supplier_delivery",
            return_value={"free_delivery_threshold": 500.0},
        ):
            final, delivery = add_delivery_to_price(200.0, "test_supplier", cost_price_zar=100.0)
            self.assertEqual(delivery, 0.0)
            self.assertEqual(final, 200.0)


class CalculateFullPricingTests(unittest.TestCase):
    """Test the full pricing calculation including delivery."""

    def test_full_pricing_includes_delivery(self):
        """calculate_full_pricing should include delivery when enabled."""
        with patch("shared.utils.calculate_supplier_cost", return_value=100.0):
            with patch("shared.utils.apply_tiered_markup", return_value=150.0):
                with patch("shared.config.get_scrape_company_slug", return_value=None):
                    with patch(
                        "shared.config.add_delivery_to_price",
                        return_value=(220.0, 70.0),
                    ):
                        result = calculate_full_pricing(
                            10000, "test_supplier", include_delivery=True
                        )
                        self.assertEqual(result["price"], 220.0)
                        self.assertEqual(result["delivery_amount"], 70.0)
                        self.assertTrue(result["delivery_included_in_price"])

    def test_full_pricing_without_delivery(self):
        """calculate_full_pricing should not include delivery when disabled."""
        with patch("shared.utils.calculate_supplier_cost", return_value=100.0):
            with patch("shared.utils.apply_tiered_markup", return_value=150.0):
                with patch("shared.config.get_scrape_company_slug", return_value=None):
                    result = calculate_full_pricing(
                        10000, "test_supplier", include_delivery=False
                    )
                    self.assertEqual(result["price"], 150.0)
                    self.assertEqual(result["delivery_amount"], 0.0)
                    self.assertFalse(result["delivery_included_in_price"])


class RealSupplierDeliveryTests(unittest.TestCase):
    """Test real supplier delivery configurations from scraper_config.json."""

    def test_suppliers_with_threshold_only(self):
        """Note suppliers that have free_delivery_threshold but no delivery_cost."""
        cfg = load_scraper_config()
        supplier_delivery = cfg.get("supplier_delivery", {})

        threshold_only = []
        for supplier, delivery in supplier_delivery.items():
            has_threshold = delivery.get("free_delivery_threshold") is not None
            has_cost = delivery.get("delivery_cost") is not None
            if has_threshold and not has_cost:
                threshold_only.append(supplier)

        print(f"\nSuppliers with free_delivery_threshold but no delivery_cost: {threshold_only}")
        self.assertIsInstance(threshold_only, list)


class FrozenMeatSupplierTests(unittest.TestCase):
    """Tests for impalavleis and grandchicks supplier configurations."""

    def test_impalavleis_in_tiered_suppliers(self):
        """impalavleis should be in SUPPLIERS_USING_TIERED_MARKUP."""
        self.assertIn("impalavleis", SUPPLIERS_USING_TIERED_MARKUP)

    def test_grandchicks_in_tiered_suppliers(self):
        """grandchicks should be in SUPPLIERS_USING_TIERED_MARKUP."""
        self.assertIn("grandchicks", SUPPLIERS_USING_TIERED_MARKUP)

    def test_impalavleis_has_tiers(self):
        """impalavleis should have configured tiers in scraper_config.json."""
        tiers = get_tier_multipliers("impalavleis")
        self.assertTrue(tiers, "impalavleis should have tiers configured")
        self.assertGreater(len(tiers), 0)

    def test_grandchicks_has_tiers(self):
        """grandchicks should have configured tiers in scraper_config.json."""
        tiers = get_tier_multipliers("grandchicks")
        self.assertTrue(tiers, "grandchicks should have tiers configured")
        self.assertGreater(len(tiers), 0)

    def test_impalavleis_delivery_config(self):
        """impalavleis should have correct delivery configuration."""
        delivery = get_supplier_delivery("impalavleis")
        self.assertEqual(delivery.get("free_delivery_threshold"), 475.0)
        self.assertEqual(delivery.get("delivery_cost"), 79.0)
        self.assertIn("Brits", delivery.get("delivery_time", ""))

    def test_grandchicks_delivery_config(self):
        """grandchicks should have delivery_time configured (cost TBD)."""
        delivery = get_supplier_delivery("grandchicks")
        self.assertIn("Brits", delivery.get("delivery_time", ""))

    def test_impalavleis_in_louisa_company_suppliers(self):
        """impalavleis should be configured for louisa storefront."""
        cfg = load_scraper_config()
        louisa_suppliers = cfg.get("company_suppliers", {}).get("louisa", [])
        self.assertIn("impalavleis", louisa_suppliers)

    def test_grandchicks_in_louisa_company_suppliers(self):
        """grandchicks should be configured for louisa storefront."""
        cfg = load_scraper_config()
        louisa_suppliers = cfg.get("company_suppliers", {}).get("louisa", [])
        self.assertIn("grandchicks", louisa_suppliers)

    def test_impalavleis_category_is_frozen_meat(self):
        """impalavleis should have frozen-meat category."""
        cfg = load_scraper_config()
        categories = cfg.get("supplier_categories", {})
        self.assertEqual(categories.get("impalavleis"), "frozen-meat")

    def test_grandchicks_category_is_frozen_meat(self):
        """grandchicks should have frozen-meat category."""
        cfg = load_scraper_config()
        categories = cfg.get("supplier_categories", {})
        self.assertEqual(categories.get("grandchicks"), "frozen-meat")

    def test_impalavleis_tiers_all_positive_margin(self):
        """All impalavleis tier multipliers should produce positive margin (>= 1.0)."""
        cfg = load_scraper_config()
        tiers = cfg.get("supplier_tiers", {}).get("impalavleis", [])
        for tier in tiers:
            mult = tier.get("multiplier", 1.0)
            self.assertGreaterEqual(mult, 1.0, f"impalavleis tier has bad multiplier: {tier}")

    def test_grandchicks_tiers_all_positive_margin(self):
        """All grandchicks tier multipliers should produce positive margin (>= 1.0)."""
        cfg = load_scraper_config()
        tiers = cfg.get("supplier_tiers", {}).get("grandchicks", [])
        for tier in tiers:
            mult = tier.get("multiplier", 1.0)
            self.assertGreaterEqual(mult, 1.0, f"grandchicks tier has bad multiplier: {tier}")


if __name__ == "__main__":
    unittest.main()
