"""
Iteration 15 - Backend test pass for new niche-customization & inventory APIs.
Coverage:
  * GET /api/site-settings -> niche_settings dict shape (anti-aging/skincare/cosmetics)
  * PUT /api/admin/site-settings -> persists niche_settings, restored at end
  * POST /api/admin/products/reorder -> bulk sort_order update + GET verify
  * GET /api/products -> stock_qty + low_stock_threshold present
  * PUT /api/admin/products/<slug> -> stock_qty/low_stock_threshold persists
  * POST + DELETE /api/admin/products -> create/cleanup
  * GET /api/concerns and /api/categories -> niche field populated
  * POST + DELETE /api/admin/concerns -> niche field works
"""
import os
import copy
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://graphics-builder-2.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN_PASSWORD = "celestaglow2024"

REQUIRED_NICHES = ["anti-aging", "skincare", "cosmetics"]
HERO_KEYS = [
    "image_desktop", "image_mobile", "eyebrow", "title_line1", "title_line2",
    "subtitle", "cta1_label", "cta1_link", "cta2_label", "cta2_link",
    "accent", "accent_dark", "accent_bg",
]
BESTSELLER_KEYS = ["enabled", "eyebrow", "title_prefix", "title_highlight", "limit", "sort_by"]
CTA_KEYS = ["enabled", "title", "subtitle", "button_label", "button_link", "bg_from", "bg_via", "bg_to"]


# --------------------- fixtures ---------------------
@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def admin_token(session):
    r = session.post(f"{API}/admin/login", json={"password": ADMIN_PASSWORD}, timeout=15)
    if r.status_code != 200 or not r.json().get("token"):
        pytest.skip(f"admin login failed: {r.status_code} {r.text}")
    return r.json()["token"]


@pytest.fixture(scope="module")
def admin_headers(admin_token):
    return {"X-Admin-Token": admin_token, "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def original_settings(session):
    """Snapshot site settings BEFORE any mutation so we can restore at the end."""
    r = session.get(f"{API}/site-settings", timeout=15)
    assert r.status_code == 200
    return copy.deepcopy(r.json())


# --------------------- site-settings / niche_settings ---------------------
class TestSiteSettingsNiche:
    def test_get_site_settings_has_niche_settings(self, session):
        r = session.get(f"{API}/site-settings", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "niche_settings" in data, f"niche_settings missing. keys={list(data.keys())}"
        ns = data["niche_settings"]
        assert isinstance(ns, dict)
        for k in REQUIRED_NICHES:
            assert k in ns, f"niche_settings missing key: {k}"

    def test_each_niche_has_required_subobjects(self, session):
        ns = session.get(f"{API}/site-settings", timeout=15).json()["niche_settings"]
        for niche in REQUIRED_NICHES:
            block = ns[niche]
            assert "hero" in block and isinstance(block["hero"], dict), f"{niche}.hero missing"
            assert "bestsellers" in block and isinstance(block["bestsellers"], dict), f"{niche}.bestsellers missing"
            assert "cta_section" in block and isinstance(block["cta_section"], dict), f"{niche}.cta_section missing"

    def test_hero_keys_for_all_niches(self, session):
        ns = session.get(f"{API}/site-settings", timeout=15).json()["niche_settings"]
        for niche in REQUIRED_NICHES:
            hero = ns[niche]["hero"]
            missing = [k for k in HERO_KEYS if k not in hero]
            assert not missing, f"{niche}.hero missing keys {missing}"

    def test_bestsellers_keys_for_all_niches(self, session):
        ns = session.get(f"{API}/site-settings", timeout=15).json()["niche_settings"]
        for niche in REQUIRED_NICHES:
            bs = ns[niche]["bestsellers"]
            missing = [k for k in BESTSELLER_KEYS if k not in bs]
            assert not missing, f"{niche}.bestsellers missing keys {missing}"

    def test_cta_keys_for_all_niches(self, session):
        ns = session.get(f"{API}/site-settings", timeout=15).json()["niche_settings"]
        for niche in REQUIRED_NICHES:
            cta = ns[niche]["cta_section"]
            missing = [k for k in CTA_KEYS if k not in cta]
            assert not missing, f"{niche}.cta_section missing keys {missing}"

    def test_put_niche_settings_persists_then_restore(self, session, admin_headers, original_settings):
        # Patch only the title_line1 of anti-aging hero, keep all other niches
        current = session.get(f"{API}/site-settings", timeout=15).json()
        ns = copy.deepcopy(current.get("niche_settings", {}))
        ns["anti-aging"]["hero"]["title_line1"] = "Custom edit TEST"

        r = session.put(f"{API}/admin/site-settings",
                        json={"niche_settings": ns},
                        headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text
        assert r.json().get("success") is True

        # Verify GET reflects the change
        r2 = session.get(f"{API}/site-settings", timeout=15)
        assert r2.status_code == 200
        got = r2.json()["niche_settings"]["anti-aging"]["hero"]["title_line1"]
        assert got == "Custom edit TEST", f"persisted value = {got!r}"

        # Other niches untouched
        sk_h = r2.json()["niche_settings"]["skincare"]["hero"]
        assert "title_line1" in sk_h

        # Restore original niche_settings (defaults)
        restore = original_settings.get("niche_settings")
        if restore:
            rr = session.put(f"{API}/admin/site-settings",
                             json={"niche_settings": restore},
                             headers=admin_headers, timeout=15)
            assert rr.status_code == 200

        # Confirm the 3 niche home pages still render via API consumption
        r3 = session.get(f"{API}/site-settings", timeout=15).json()
        for n in REQUIRED_NICHES:
            assert n in r3["niche_settings"]
            assert "hero" in r3["niche_settings"][n]


# --------------------- products: inventory + reorder + crud ---------------------
class TestProductsInventoryAndReorder:
    def test_products_have_inventory_fields(self, session):
        r = session.get(f"{API}/products", timeout=15)
        assert r.status_code == 200
        prods = r.json()
        assert isinstance(prods, list) and len(prods) > 0
        for p in prods:
            assert "stock_qty" in p, f"product {p.get('slug')} missing stock_qty"
            assert "low_stock_threshold" in p, f"product {p.get('slug')} missing low_stock_threshold"
            assert isinstance(p["stock_qty"], int)
            assert isinstance(p["low_stock_threshold"], int)

    def test_bulk_reorder_then_verify(self, session, admin_headers):
        # Save originals first
        before = {p["slug"]: p.get("sort_order") for p in session.get(f"{API}/products", timeout=15).json()}
        target = [
            {"slug": "anti-aging-serum", "sort_order": 5},
            {"slug": "anti-aging-cream", "sort_order": 6},
        ]
        # Filter out targets that don't exist
        target = [t for t in target if t["slug"] in before]
        if not target:
            pytest.skip("no anti-aging-serum/cream in DB")

        r = session.post(f"{API}/admin/products/reorder",
                         json={"items": target}, headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("success") is True
        assert body.get("updated") == len(target), f"updated={body.get('updated')}"

        # Verify via GET /api/products
        prods = {p["slug"]: p for p in session.get(f"{API}/products", timeout=15).json()}
        for t in target:
            assert prods[t["slug"]]["sort_order"] == t["sort_order"], \
                f"{t['slug']} sort_order = {prods[t['slug']]['sort_order']} expected {t['sort_order']}"

        # Restore originals
        restore = [{"slug": s, "sort_order": v} for s, v in before.items() if v is not None and s in prods]
        if restore:
            rr = session.post(f"{API}/admin/products/reorder",
                              json={"items": restore}, headers=admin_headers, timeout=15)
            assert rr.status_code == 200

    def test_update_product_inventory_persists(self, session, admin_headers):
        slug = "anti-aging-serum"
        before = session.get(f"{API}/products/{slug}", timeout=15).json()
        if "stock_qty" not in before:
            pytest.skip("anti-aging-serum not seeded")
        original_stock = before.get("stock_qty", 100)
        original_thr = before.get("low_stock_threshold", 10)

        r = session.put(f"{API}/admin/products/{slug}",
                        json={"stock_qty": 5, "low_stock_threshold": 3},
                        headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text

        got = session.get(f"{API}/products/{slug}", timeout=15).json()
        assert got["stock_qty"] == 5
        assert got["low_stock_threshold"] == 3

        # Restore
        session.put(f"{API}/admin/products/{slug}",
                    json={"stock_qty": original_stock, "low_stock_threshold": original_thr},
                    headers=admin_headers, timeout=15)

    def test_create_and_delete_product(self, session, admin_headers):
        slug = "test-product-x"
        # cleanup pre-existing
        session.delete(f"{API}/admin/products/{slug}", headers=admin_headers, timeout=15)

        payload = {
            "slug": slug, "name": "Test Product X", "short_name": "T",
            "niche": "cosmetics", "stock_qty": 50,
        }
        r = session.post(f"{API}/admin/products", json=payload, headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text
        assert r.json().get("success") is True

        # Verify GET (active_only=False since stock=50 active default true)
        got = session.get(f"{API}/products/{slug}", timeout=15)
        assert got.status_code == 200, got.text
        prod = got.json()
        assert prod["niche"] == "cosmetics"
        assert prod["stock_qty"] == 50

        # Delete cleanup
        d = session.delete(f"{API}/admin/products/{slug}", headers=admin_headers, timeout=15)
        assert d.status_code == 200
        # 404 after delete
        g2 = session.get(f"{API}/products/{slug}", timeout=15)
        assert g2.status_code == 404


# --------------------- concerns / categories niche ---------------------
class TestConcernsCategoriesNiche:
    def test_concerns_have_niche_field(self, session):
        items = session.get(f"{API}/concerns", timeout=15).json()
        if not items:
            pytest.skip("no concerns seeded")
        for c in items:
            assert "niche" in c, f"concern {c.get('slug')} missing niche"
            assert c["niche"] in REQUIRED_NICHES, f"unexpected niche {c['niche']} on {c.get('slug')}"

    def test_categories_have_niche_field(self, session):
        items = session.get(f"{API}/categories", timeout=15).json()
        if not items:
            pytest.skip("no categories seeded")
        for c in items:
            assert "niche" in c, f"category {c.get('slug')} missing niche"
            assert c["niche"] in REQUIRED_NICHES, f"unexpected niche {c['niche']} on {c.get('slug')}"
            # categories with group=cosmetics should map to cosmetics
            if c.get("group") == "cosmetics":
                assert c["niche"] == "cosmetics"

    def test_create_and_delete_concern_with_niche(self, session, admin_headers):
        slug = "test-concern-niche"
        session.delete(f"{API}/admin/concerns/{slug}", headers=admin_headers, timeout=15)
        payload = {"slug": slug, "name": "TEST Concern", "niche": "anti-aging"}
        r = session.post(f"{API}/admin/concerns", json=payload, headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text

        # public list — should appear with niche
        items = session.get(f"{API}/concerns", timeout=15).json()
        match = [c for c in items if c["slug"] == slug]
        assert match, "newly created concern missing from list"
        assert match[0]["niche"] == "anti-aging"

        d = session.delete(f"{API}/admin/concerns/{slug}", headers=admin_headers, timeout=15)
        assert d.status_code == 200
