"""
Iteration 16 - Backend tests for:
  * POST /api/orders stock_qty validation + decrement (single + combo + TBL skip + out-of-stock 400)
  * PUT /api/admin/site-settings -> niche_settings.{skincare,cosmetics} carousel/reviews/faqs/dermatologist persist
  * POST /api/admin/products/reorder
  * POST + DELETE /api/admin/products full payload
  * PUT /api/admin/products/anti-aging-serum (4 fields)
  * POST /api/admin/concerns + /api/admin/categories with niche
  * POST /api/admin/upload-image multipart
  * GET /api/products?niche=... filter (no overlap)
  * Final integrity: hero/bestsellers/cta_section preserved after edits
"""
import os
import io
import copy
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://graphics-builder-2.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN_PASSWORD = "celestaglow2024"

REQUIRED_NICHES = ["anti-aging", "skincare", "cosmetics"]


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
def admin_headers_no_ct(admin_token):
    """For multipart uploads — must NOT set Content-Type manually."""
    return {"X-Admin-Token": admin_token}


@pytest.fixture(scope="module")
def original_settings(session):
    r = session.get(f"{API}/site-settings", timeout=15)
    assert r.status_code == 200
    return copy.deepcopy(r.json())


def _reset_stock(session, admin_headers, slug, qty=100):
    session.put(f"{API}/admin/products/{slug}",
                json={"stock_qty": qty}, headers=admin_headers, timeout=15)


def _get_stock(session, slug):
    r = session.get(f"{API}/products/{slug}", timeout=15)
    if r.status_code != 200:
        return None
    return r.json().get("stock_qty")


def _is_tbl(session, slug):
    r = session.get(f"{API}/products/{slug}", timeout=15)
    return bool(r.json().get("is_to_be_launched")) if r.status_code == 200 else False


VALID_ADDR = {
    "name": "TEST Buyer",
    "phone": "9999999999",
    "house_number": "1",
    "area": "Test Area",
    "pincode": "560001",
    "state": "Karnataka",
    "payment_method": "COD",
    "amount": 499.0,
}


# =========================================================
# 1. ORDER STOCK FLOW
# =========================================================
class TestOrderStockFlow:
    def test_order_decrements_stock_for_live_product(self, session, admin_headers):
        slug = "anti-aging-serum"
        _reset_stock(session, admin_headers, slug, 100)
        before = _get_stock(session, slug)
        assert before == 100, f"reset failed, stock={before}"

        payload = {**VALID_ADDR,
                   "items": [{"slug": slug, "name": "Anti-Aging Serum", "quantity": 1, "price": 499}]}
        r = session.post(f"{API}/orders", json=payload, timeout=20)
        assert r.status_code == 200, f"order create failed: {r.status_code} {r.text}"

        # Slight delay for any async replication safety
        time.sleep(0.3)
        after = _get_stock(session, slug)
        assert after == before - 1, f"stock not decremented. before={before} after={after}"

        # restore
        _reset_stock(session, admin_headers, slug, 100)

    def test_order_out_of_stock_returns_400(self, session, admin_headers):
        slug = "anti-aging-serum"
        # Make sure slug is non-TBL
        if _is_tbl(session, slug):
            pytest.skip("anti-aging-serum is TBL — cannot test out-of-stock branch")
        # Set stock to 0
        r = session.put(f"{API}/admin/products/{slug}",
                        json={"stock_qty": 0}, headers=admin_headers, timeout=15)
        assert r.status_code == 200
        assert _get_stock(session, slug) == 0

        payload = {**VALID_ADDR,
                   "items": [{"slug": slug, "name": "Anti-Aging Serum", "quantity": 1, "price": 499}]}
        r = session.post(f"{API}/orders", json=payload, timeout=20)
        assert r.status_code == 400, f"expected 400, got {r.status_code}: {r.text}"
        body = r.json()
        detail = (body.get("detail") or "").lower()
        assert "out of stock" in detail, f"detail did not mention out of stock: {body}"

        # restore
        _reset_stock(session, admin_headers, slug, 100)

    def test_order_does_not_decrement_tbl_product(self, session, admin_headers):
        # Pick a known TBL product (anti-aging-cream is TBL per seed at time of writing)
        # Discover dynamically:
        prods = session.get(f"{API}/products?active_only=false", timeout=15).json()
        tbl = [p for p in prods if p.get("is_to_be_launched")]
        if not tbl:
            pytest.skip("no TBL products in DB")
        slug = tbl[0]["slug"]
        before = _get_stock(session, slug)

        payload = {**VALID_ADDR,
                   "items": [{"slug": slug, "name": tbl[0].get("name", slug), "quantity": 1, "price": 499}]}
        r = session.post(f"{API}/orders", json=payload, timeout=20)
        assert r.status_code == 200, f"TBL preorder failed: {r.text}"

        time.sleep(0.3)
        after = _get_stock(session, slug)
        assert after == before, f"TBL stock should not change. before={before} after={after}"

    def test_combo_order_decrements_only_live_products(self, session, admin_headers):
        # combo complete-anti-aging-kit -> [cleanser, anti-aging-serum, anti-aging-cream, under-eye-cream, sunscreen]
        # Of these, only non-TBL ones should decrement.
        combo_id = "complete-anti-aging-kit"
        combo = next((c for c in session.get(f"{API}/combos", timeout=15).json()
                      if c.get("combo_id") == combo_id), None)
        if not combo:
            pytest.skip("complete-anti-aging-kit combo not found")
        slugs = combo["product_slugs"]

        # Take snapshot
        prods = session.get(f"{API}/products?active_only=false", timeout=15).json()
        prod_map = {p["slug"]: p for p in prods}
        before_stocks = {s: prod_map.get(s, {}).get("stock_qty") for s in slugs}
        tbl_set = {s for s in slugs if prod_map.get(s, {}).get("is_to_be_launched")}

        # Reset live ones to 100
        for s in slugs:
            if s not in tbl_set:
                _reset_stock(session, admin_headers, s, 100)
                before_stocks[s] = 100

        payload = {**VALID_ADDR, "combo_id": combo_id}
        r = session.post(f"{API}/orders", json=payload, timeout=20)
        assert r.status_code == 200, f"combo order failed: {r.text}"

        time.sleep(0.3)
        prods2 = session.get(f"{API}/products?active_only=false", timeout=15).json()
        after_map = {p["slug"]: p.get("stock_qty") for p in prods2}
        for s in slugs:
            if s in tbl_set:
                # TBL -> unchanged
                assert after_map.get(s) == before_stocks[s], \
                    f"TBL product {s} stock changed: {before_stocks[s]} -> {after_map.get(s)}"
            else:
                assert after_map.get(s) == before_stocks[s] - 1, \
                    f"live product {s} expected {before_stocks[s]-1}, got {after_map.get(s)}"

        # cleanup: reset live ones to 100
        for s in slugs:
            if s not in tbl_set:
                _reset_stock(session, admin_headers, s, 100)


# =========================================================
# 2. NICHE SETTINGS: banner_carousel / reviews / faqs / dermatologist
# =========================================================
class TestNicheSettingsExtras:
    def test_skincare_banner_carousel_persists(self, session, admin_headers, original_settings):
        cur = session.get(f"{API}/site-settings", timeout=15).json()
        ns = copy.deepcopy(cur.get("niche_settings", {}))
        # Ensure all required niches exist
        for n in REQUIRED_NICHES:
            assert n in ns, f"missing niche {n}"
        ns["skincare"]["banner_carousel"] = [
            {"id": "sb1", "image": "https://example.com/img.jpg", "cta_link": "/shop", "sort_order": 1}
        ]
        r = session.put(f"{API}/admin/site-settings",
                        json={"niche_settings": ns}, headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text
        # Verify
        got = session.get(f"{API}/site-settings", timeout=15).json()
        bc = got["niche_settings"]["skincare"].get("banner_carousel")
        assert isinstance(bc, list) and len(bc) == 1
        assert bc[0]["id"] == "sb1"
        assert bc[0]["image"] == "https://example.com/img.jpg"

    def test_cosmetics_reviews_faqs_dermatologist_persist(self, session, admin_headers):
        cur = session.get(f"{API}/site-settings", timeout=15).json()
        ns = copy.deepcopy(cur.get("niche_settings", {}))
        ns["cosmetics"]["reviews"] = [
            {"name": "Test", "body": "great", "rating": 5, "days": 30, "verified": True}
        ]
        ns["cosmetics"]["faqs"] = [{"q": "?", "a": "!"}]
        ns["cosmetics"]["dermatologist"] = {
            "eyebrow": "X", "body": "Y", "cta_label": "Z",
            "stats": [{"num": "1", "label": "a"}],
        }
        r = session.put(f"{API}/admin/site-settings",
                        json={"niche_settings": ns}, headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text

        got = session.get(f"{API}/site-settings", timeout=15).json()
        cos = got["niche_settings"]["cosmetics"]
        assert cos.get("reviews") == ns["cosmetics"]["reviews"]
        assert cos.get("faqs") == ns["cosmetics"]["faqs"]
        assert cos.get("dermatologist") == ns["cosmetics"]["dermatologist"]

    def test_final_integrity_core_keys_preserved(self, session, original_settings, admin_headers):
        """After all edits above, hero/bestsellers/cta_section must still exist for each niche."""
        got = session.get(f"{API}/site-settings", timeout=15).json()
        ns = got.get("niche_settings", {})
        for n in REQUIRED_NICHES:
            assert n in ns, f"missing niche {n} after edits"
            block = ns[n]
            assert "hero" in block and isinstance(block["hero"], dict), f"{n}.hero missing"
            assert "bestsellers" in block and isinstance(block["bestsellers"], dict), f"{n}.bestsellers missing"
            assert "cta_section" in block and isinstance(block["cta_section"], dict), f"{n}.cta_section missing"

        # Restore original niche_settings to leave DB clean for next iterations
        restore = original_settings.get("niche_settings")
        if restore:
            rr = session.put(f"{API}/admin/site-settings",
                             json={"niche_settings": restore},
                             headers=admin_headers, timeout=15)
            assert rr.status_code == 200


# =========================================================
# 3. PRODUCTS reorder + full CRUD + PUT update
# =========================================================
class TestProductAdminCRUD:
    def test_reorder_products(self, session, admin_headers):
        # Snapshot existing sort_order
        before = {p["slug"]: p.get("sort_order")
                  for p in session.get(f"{API}/products?active_only=false", timeout=15).json()}
        targets = [
            {"slug": "anti-aging-serum", "sort_order": 5},
            {"slug": "anti-aging-cream", "sort_order": 6},
        ]
        targets = [t for t in targets if t["slug"] in before]
        if not targets:
            pytest.skip("anti-aging-serum/cream missing")

        r = session.post(f"{API}/admin/products/reorder",
                         json={"items": targets}, headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("success") is True
        assert body.get("updated") == len(targets)

        prods = {p["slug"]: p for p in
                 session.get(f"{API}/products?active_only=false", timeout=15).json()}
        for t in targets:
            assert prods[t["slug"]]["sort_order"] == t["sort_order"]

        # restore
        restore = [{"slug": s, "sort_order": v} for s, v in before.items()
                   if v is not None and s in prods]
        if restore:
            session.post(f"{API}/admin/products/reorder",
                         json={"items": restore}, headers=admin_headers, timeout=15)

    def test_full_product_create_get_delete(self, session, admin_headers):
        slug = "qa-test-prod"
        # cleanup any stale doc
        session.delete(f"{API}/admin/products/{slug}", headers=admin_headers, timeout=15)

        payload = {
            "slug": slug, "name": "QA", "short_name": "QA", "niche": "cosmetics",
            "mrp": 599, "prepaid_price": 499, "cod_price": 529, "cod_advance": 29,
            "discount_percent": 17, "stock_qty": 50, "low_stock_threshold": 5,
            "is_active": True, "badge": "NEW", "images": ["https://example.com/x.jpg"],
        }
        r = session.post(f"{API}/admin/products", json=payload,
                         headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text
        assert r.json().get("success") is True

        # Should appear in cosmetics niche listing
        cos = session.get(f"{API}/products?niche=cosmetics", timeout=15).json()
        slugs = [p["slug"] for p in cos]
        assert slug in slugs, f"{slug} not in cosmetics list: {slugs}"

        # Validate persisted fields
        got = session.get(f"{API}/products/{slug}", timeout=15).json()
        assert got["niche"] == "cosmetics"
        assert got["mrp"] == 599
        assert got["prepaid_price"] == 499
        assert got["cod_price"] == 529
        assert got["stock_qty"] == 50
        assert got["badge"] == "NEW"
        assert got["images"] == ["https://example.com/x.jpg"]

        # DELETE
        d = session.delete(f"{API}/admin/products/{slug}",
                           headers=admin_headers, timeout=15)
        assert d.status_code == 200
        g2 = session.get(f"{API}/products/{slug}", timeout=15)
        assert g2.status_code == 404

    def test_update_anti_aging_serum_fields(self, session, admin_headers):
        slug = "anti-aging-serum"
        before = session.get(f"{API}/products/{slug}", timeout=15).json()
        if not before:
            pytest.skip("anti-aging-serum missing")
        snapshot = {
            "prepaid_price": before.get("prepaid_price"),
            "mrp": before.get("mrp"),
            "badge": before.get("badge", ""),
            "category": before.get("category", "skincare"),
        }

        update = {"prepaid_price": 1499, "mrp": 2499,
                  "badge": "FLASH SALE", "category": "serums-treatments"}
        r = session.put(f"{API}/admin/products/{slug}",
                        json=update, headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text

        got = session.get(f"{API}/products/{slug}", timeout=15).json()
        assert got["prepaid_price"] == 1499
        assert got["mrp"] == 2499
        assert got["badge"] == "FLASH SALE"
        assert got["category"] == "serums-treatments"

        # restore
        session.put(f"{API}/admin/products/{slug}",
                    json=snapshot, headers=admin_headers, timeout=15)


# =========================================================
# 4. CONCERNS / CATEGORIES with niche + admin upload-image
# =========================================================
class TestConcernsCategoriesAndUpload:
    def test_create_concern_with_niche(self, session, admin_headers):
        slug = "test-concern-iter16"
        session.delete(f"{API}/admin/concerns/{slug}",
                       headers=admin_headers, timeout=15)
        payload = {"slug": slug, "name": "TEST Concern 16", "niche": "skincare"}
        r = session.post(f"{API}/admin/concerns", json=payload,
                         headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text

        items = session.get(f"{API}/concerns", timeout=15).json()
        match = [c for c in items if c["slug"] == slug]
        assert match and match[0]["niche"] == "skincare"

        d = session.delete(f"{API}/admin/concerns/{slug}",
                           headers=admin_headers, timeout=15)
        assert d.status_code == 200

    def test_create_category_with_niche(self, session, admin_headers):
        slug = "test-cat-iter16"
        # cleanup if exists
        session.delete(f"{API}/admin/categories/{slug}",
                       headers=admin_headers, timeout=15)
        payload = {"slug": slug, "name": "TEST Cat 16", "niche": "cosmetics"}
        r = session.post(f"{API}/admin/categories", json=payload,
                         headers=admin_headers, timeout=15)
        assert r.status_code == 200, r.text

        items = session.get(f"{API}/categories", timeout=15).json()
        match = [c for c in items if c["slug"] == slug]
        assert match and match[0]["niche"] == "cosmetics"

        d = session.delete(f"{API}/admin/categories/{slug}",
                           headers=admin_headers, timeout=15)
        assert d.status_code == 200

    def test_admin_upload_image_multipart(self, session, admin_headers_no_ct):
        """The actual upload route is /api/admin/upload-image (not /admin/concerns/.../upload-image
        that the request mistakenly references). Verify multipart upload returns a data-URL."""
        # Tiny valid PNG (1x1 transparent)
        png_bytes = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
            b"\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
            b"\x00\x00\x00\rIDATx\x9cc\xf8\xcf\xc0\x00\x00\x00\x03"
            b"\x00\x01\x9d\x88\x82\x99\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        files = {"file": ("test.png", io.BytesIO(png_bytes), "image/png")}
        # Use a fresh requests call (not the module session) so Content-Type:application/json
        # from the session does not break multipart boundary auto-detection.
        r = requests.post(f"{API}/admin/upload-image",
                          headers=admin_headers_no_ct, files=files, timeout=15)
        assert r.status_code == 200, f"upload failed: {r.status_code} {r.text}"
        body = r.json()
        assert body.get("success") is True
        assert body.get("url", "").startswith("data:image/")
        assert body.get("size") == len(png_bytes)


# =========================================================
# 5. NICHE PRODUCT FILTERING — no overlap
# =========================================================
class TestNicheProductFiltering:
    def test_niche_filter_no_overlap(self, session):
        sets = {}
        for n in REQUIRED_NICHES:
            r = session.get(f"{API}/products?niche={n}&active_only=false", timeout=15)
            assert r.status_code == 200
            sets[n] = {p["slug"] for p in r.json()}
            assert all(p.get("niche") == n for p in r.json()), \
                f"niche filter returned wrong niche for {n}"
        # Pairwise disjoint
        a, s, c = sets["anti-aging"], sets["skincare"], sets["cosmetics"]
        assert a.isdisjoint(s), f"overlap anti-aging/skincare: {a & s}"
        assert a.isdisjoint(c), f"overlap anti-aging/cosmetics: {a & c}"
        assert s.isdisjoint(c), f"overlap skincare/cosmetics: {s & c}"


# =========================================================
# 6. AUTO-FLIP migration sanity (just verify GET /api/products works
#    and any product whose launch_date has passed is no longer TBL)
# =========================================================
class TestAutoFlipSanity:
    def test_products_endpoint_ok_after_migration(self, session):
        r = session.get(f"{API}/products?active_only=false", timeout=15)
        assert r.status_code == 200
        prods = r.json()
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        for p in prods:
            ld = p.get("launch_date")
            if p.get("is_to_be_launched") and ld:
                try:
                    parsed = datetime.fromisoformat(str(ld).replace("Z", "+00:00"))
                    assert parsed > now, \
                        f"product {p['slug']} should have auto-flipped (launch_date {ld} <= now)"
                except ValueError:
                    pass  # malformed date — not our concern in this test
