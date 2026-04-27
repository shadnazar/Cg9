"""Iteration 17 backend tests: product CRUD with niche/concerns/brand,
AI content generation, remove-bg, niche_settings, scraper."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://cgkit-builder.preview.emergentagent.com").rstrip("/")
ADMIN_TOKEN = "celestaglow2024"
HEADERS = {"X-Admin-Token": ADMIN_TOKEN, "Content-Type": "application/json"}
TEST_SLUG = "cgkit-builder"


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    # Pre-cleanup in case prior test left product
    requests.delete(f"{BASE_URL}/api/admin/products/{TEST_SLUG}", headers=HEADERS, timeout=20)
    yield
    requests.delete(f"{BASE_URL}/api/admin/products/{TEST_SLUG}", headers=HEADERS, timeout=20)


# ---------- Product CRUD ----------
class TestProductCRUD:
    def test_create_product_skincare_with_concerns_and_brand(self):
        payload = {
            "slug": TEST_SLUG,
            "name": "TEST Celesta Glow Pigmentation Serum",
            "short_name": "TEST Serum",
            "category": "serums",
            "concerns": ["pigmentation", "dullness"],
            "niche": "skincare",
            "brand": "Celesta Glow",
            "tagline": "Test tagline",
            "description": "Test description",
            "key_ingredients": "Niacinamide, Vit C",
            "mrp": 999,
            "prepaid_price": 699,
            "cod_price": 799,
            "is_active": True,
        }
        r = requests.post(f"{BASE_URL}/api/admin/products", json=payload, headers=HEADERS, timeout=20)
        assert r.status_code == 200, r.text
        assert r.json().get("success") is True
        assert r.json().get("slug") == TEST_SLUG

        # Verify persistence via GET by slug
        g = requests.get(f"{BASE_URL}/api/products/{TEST_SLUG}", timeout=20)
        assert g.status_code == 200
        d = g.json()
        assert d["niche"] == "skincare"
        assert d["brand"] == "Celesta Glow"
        assert "pigmentation" in d["concerns"]

    def test_get_products_niche_skincare_includes_new(self):
        r = requests.get(f"{BASE_URL}/api/products", params={"niche": "skincare"}, timeout=20)
        assert r.status_code == 200
        slugs = [p["slug"] for p in r.json()]
        assert TEST_SLUG in slugs

    def test_get_products_concern_pigmentation_includes_new(self):
        r = requests.get(f"{BASE_URL}/api/products", params={"concern": "pigmentation"}, timeout=20)
        assert r.status_code == 200
        slugs = [p["slug"] for p in r.json()]
        assert TEST_SLUG in slugs

    def test_update_product_fill_card_and_brand(self):
        payload = {"fill_card": True, "brand": "Celesta Glow Updated"}
        r = requests.put(f"{BASE_URL}/api/admin/products/{TEST_SLUG}", json=payload, headers=HEADERS, timeout=20)
        assert r.status_code == 200
        g = requests.get(f"{BASE_URL}/api/products/{TEST_SLUG}", timeout=20).json()
        assert g.get("fill_card") is True
        assert g.get("brand") == "Celesta Glow Updated"

    def test_create_product_no_concerns_still_succeeds(self):
        slug2 = "test-no-concerns-iter17"
        requests.delete(f"{BASE_URL}/api/admin/products/{slug2}", headers=HEADERS, timeout=20)
        payload = {
            "slug": slug2,
            "name": "TEST No Concerns",
            "short_name": "TEST NC",
            "category": "serums",
            "niche": "skincare",
            "brand": "Celesta Glow",
            "mrp": 500,
            "prepaid_price": 300,
            "cod_price": 350,
        }
        r = requests.post(f"{BASE_URL}/api/admin/products", json=payload, headers=HEADERS, timeout=20)
        assert r.status_code == 200, r.text
        # cleanup
        requests.delete(f"{BASE_URL}/api/admin/products/{slug2}", headers=HEADERS, timeout=20)


# ---------- Site settings / niche brand ----------
class TestSiteSettings:
    def test_niche_settings_has_brand_names(self):
        r = requests.get(f"{BASE_URL}/api/site-settings", timeout=20)
        assert r.status_code == 200
        data = r.json()
        niche = data.get("niche_settings") or {}
        assert "skincare" in niche, f"niche_settings keys: {list(niche.keys())}"
        assert "cosmetics" in niche
        assert niche["skincare"].get("brand_name"), f"skincare.brand_name missing: {niche['skincare']}"
        assert niche["cosmetics"].get("brand_name"), f"cosmetics.brand_name missing: {niche['cosmetics']}"


# ---------- AI content generation ----------
class TestAIContent:
    def test_generate_product_content(self):
        payload = {
            "name": "TEST Niacinamide Serum",
            "niche": "skincare",
            "category": "serums",
            "concerns": ["pigmentation", "dullness"],
            "brand": "Celesta Glow",
            "key_ingredients": "Niacinamide 10%",
        }
        r = requests.post(
            f"{BASE_URL}/api/admin/ai/generate-product-content",
            json=payload, headers=HEADERS, timeout=120,
        )
        assert r.status_code == 200, r.text
        d = r.json()
        assert d.get("success") is True
        assert d.get("tagline"), "tagline empty"
        assert d.get("description"), "description empty"
        assert isinstance(d.get("benefits"), list) and len(d["benefits"]) >= 1
        assert d.get("how_to_use"), "how_to_use empty"
        assert d.get("key_ingredients"), "key_ingredients empty"
        assert d.get("ingredients_full"), "ingredients_full empty"
        assert isinstance(d.get("faqs"), list) and len(d["faqs"]) >= 1


# ---------- AI Remove BG ----------
class TestAIRemoveBG:
    def test_remove_bg_returns_saved_url(self):
        # Small public image
        payload = {
            "image_url": "https://images.unsplash.com/photo-1556228720-195a672e8a03?w=600",
            "mode": "white",
        }
        r = requests.post(
            f"{BASE_URL}/api/admin/ai/remove-bg",
            json=payload, headers=HEADERS, timeout=180,
        )
        assert r.status_code == 200, r.text
        d = r.json()
        assert d.get("success") is True
        assert d.get("image_url", "").startswith("/api/uploads/ai_bg/")
        assert d.get("data_url", "").startswith("data:image/")


# ---------- Scraper ----------
class TestScraper:
    def test_scrape_beminimalist(self):
        payload = {"url": "https://beminimalist.co/collections/best-sellers/products/niacinamide-10-with-matmarine"}
        r = requests.post(
            f"{BASE_URL}/api/admin/scrape/product",
            json=payload, headers=HEADERS, timeout=60,
        )
        assert r.status_code == 200, r.text
        d = r.json()
        # Scraper should return name at minimum; be lenient on price/images due to remote variability
        assert d.get("name"), f"scrape missing name: {d}"


# ---------- Cleanup via DELETE ----------
class TestCleanup:
    def test_delete_test_product(self):
        r = requests.delete(f"{BASE_URL}/api/admin/products/{TEST_SLUG}", headers=HEADERS, timeout=20)
        assert r.status_code in (200, 404)
        g = requests.get(f"{BASE_URL}/api/products/{TEST_SLUG}", timeout=20)
        assert g.status_code == 404
