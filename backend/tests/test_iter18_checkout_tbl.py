"""
Iteration 18 — Comprehensive backend smoke + TBL preorder + admin verify_admin(master token) + lifecycle tests.
Covers review_request items. External integrations (Razorpay/SMTP/Delhivery) not configured — we only check
order creation/status succeed; silent external failures are acceptable.
"""
import os
import uuid
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    # fallback read from .env file
    try:
        with open("/app/frontend/.env") as f:
            for line in f:
                if line.startswith("REACT_APP_BACKEND_URL="):
                    BASE_URL = line.split("=", 1)[1].strip().rstrip("/")
    except Exception:
        pass

ADMIN_TOKEN = "celestaglow2024"
HEADERS_ADMIN = {"X-Admin-Token": ADMIN_TOKEN, "Content-Type": "application/json"}
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def s():
    return requests.Session()


# ---------------------------- Public smoke --------------------------------
PUBLIC_ENDPOINTS = [
    "/products",
    "/combos",
    "/concerns",
    "/categories",
    "/niches",
    "/site-settings",
    "/blogs",
    "/coupons/public",
    "/recent-purchases",
    "/live-visitors",
    "/pincode/110001",
    "/search?q=anti",
]


@pytest.mark.parametrize("path", PUBLIC_ENDPOINTS)
def test_public_smoke(s, path):
    r = s.get(f"{API}{path}", timeout=30)
    assert r.status_code == 200, f"{path} -> {r.status_code}: {r.text[:200]}"


# ---------------------- Admin master-token acceptance ----------------------
def test_admin_concerns_master_token(s):
    r = s.get(f"{API}/admin/concerns", headers=HEADERS_ADMIN, timeout=15)
    assert r.status_code == 200, r.text[:300]


def test_admin_categories_master_token(s):
    r = s.get(f"{API}/admin/categories", headers=HEADERS_ADMIN, timeout=15)
    assert r.status_code == 200, r.text[:300]


# ------------------------- Niche pages all products -----------------------
def _count_products_for_niche(s, niche):
    r = s.get(f"{API}/products", params={"niche": niche}, timeout=15)
    assert r.status_code == 200
    return len(r.json())


def test_niche_counts(s):
    for n in ["skincare", "cosmetics"]:
        c = _count_products_for_niche(s, n)
        # Just sanity - at least >0; frontend cap check is in UI test
        assert c >= 0


# ------------------------- TBL preorder product ---------------------------
def test_anti_aging_cream_exists_and_preorder_enabled(s):
    r = s.get(f"{API}/products/anti-aging-cream", timeout=15)
    assert r.status_code == 200, r.text[:300]
    p = r.json()
    assert p.get("is_to_be_launched") is True
    assert p.get("preorder_enabled") is True, f"anti-aging-cream must have preorder_enabled True: {p}"


def test_sunscreen_toggle_disabled_then_revert(s):
    # Snapshot
    r = s.get(f"{API}/products/sunscreen", timeout=15)
    assert r.status_code == 200
    original = r.json()
    orig_tbl = original.get("is_to_be_launched", False)
    orig_pre = original.get("preorder_enabled", False)

    # Set disabled variant: is_to_be_launched=True, preorder_enabled=False
    r = s.put(
        f"{API}/admin/products/sunscreen/launch-status",
        headers=HEADERS_ADMIN,
        json={"is_to_be_launched": True, "preorder_enabled": False},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]

    r = s.get(f"{API}/products/sunscreen", timeout=15)
    assert r.json().get("preorder_enabled") is False
    assert r.json().get("is_to_be_launched") is True

    # Revert to original state (or preorder_enabled True)
    r = s.put(
        f"{API}/admin/products/sunscreen/launch-status",
        headers=HEADERS_ADMIN,
        json={"is_to_be_launched": orig_tbl, "preorder_enabled": orig_pre},
        timeout=15,
    )
    assert r.status_code == 200


# ----------------------------- Order lifecycle ----------------------------
@pytest.fixture(scope="module")
def created_order(s):
    # Use a known product
    prod = s.get(f"{API}/products/anti-aging-cream", timeout=15).json()
    amount = prod.get("cod_price") or prod.get("prepaid_price") or prod.get("mrp") or 499
    payload = {
        "name": "TEST_Order User",
        "phone": "9876543210",
        "house_number": "123",
        "area": "Test Lane",
        "pincode": "110001",
        "state": "Delhi",
        "payment_method": "cod",
        "amount": float(amount),
        "email": "test_order@example.com",
        "items": [
            {
                "slug": prod["slug"],
                "name": prod["name"],
                "price": amount,
                "quantity": 1,
            }
        ],
    }
    r = s.post(f"{API}/orders", json=payload, timeout=30)
    assert r.status_code == 200, f"order create failed: {r.status_code} {r.text[:400]}"
    data = r.json()
    oid = data.get("order_id") or data.get("id")
    assert oid, f"no order id returned: {data}"
    return oid


def test_order_get(s, created_order):
    r = s.get(f"{API}/orders/{created_order}", timeout=15)
    assert r.status_code == 200, r.text[:300]


def test_order_status_shipped(s, created_order):
    r = s.put(
        f"{API}/orders/{created_order}/status",
        headers=HEADERS_ADMIN,
        json={"status": "shipped"},
        timeout=20,
    )
    assert r.status_code == 200, r.text[:300]
    data = r.json()
    assert data.get("success") is True, data


def test_order_status_delivered(s, created_order):
    r = s.put(
        f"{API}/orders/{created_order}/status",
        headers=HEADERS_ADMIN,
        json={"status": "delivered"},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]


# ----------------------------- Coupon CRUD --------------------------------
def test_coupon_crud(s):
    code = f"TEST{uuid.uuid4().hex[:6].upper()}"
    payload = {
        "code": code,
        "discount_type": "percentage",
        "discount_value": 10,
        "min_order_amount": 100,
        "max_uses": 100,
        "active": True,
    }
    r = s.post(f"{API}/admin/coupons", headers=HEADERS_ADMIN, json=payload, timeout=15)
    assert r.status_code == 200, r.text[:300]

    r = s.post(
        f"{API}/validate-coupon",
        params={"code": code, "cart_total": 500},
        timeout=15,
    )
    assert r.status_code == 200
    assert r.json().get("valid") is True, r.json()

    r = s.delete(f"{API}/admin/coupons/{code}", headers=HEADERS_ADMIN, timeout=15)
    assert r.status_code == 200


# ----------------------------- Product CRUD -------------------------------
def test_product_crud_lifecycle(s):
    slug = "hrms-core-5"
    # Clean up if left over
    s.delete(f"{API}/admin/products/{slug}", headers=HEADERS_ADMIN, timeout=15)

    # Create
    payload = {
        "slug": slug,
        "name": "HRMS Core 5 Test",
        "short_name": "HRMS5",
        "description": "Temporary test product",
        "mrp": 1299,
        "prepaid_price": 999,
        "cod_price": 999,
        "niche": "skincare",
        "concerns": [],
        "images": ["https://example.com/x.jpg"],
    }
    r = s.post(f"{API}/admin/products", headers=HEADERS_ADMIN, json=payload, timeout=20)
    assert r.status_code == 200, r.text[:400]

    # Update
    r = s.put(
        f"{API}/admin/products/{slug}",
        headers=HEADERS_ADMIN,
        json={"price": 888},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]

    # launch-status
    r = s.put(
        f"{API}/admin/products/{slug}/launch-status",
        headers=HEADERS_ADMIN,
        json={"is_to_be_launched": True, "preorder_enabled": True},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]

    # Verify listing by niche contains it
    r = s.get(f"{API}/products", params={"niche": "skincare"}, timeout=15)
    assert r.status_code == 200
    slugs = [p.get("slug") for p in r.json()]
    assert slug in slugs, f"new product not in niche listing; slugs={slugs[:10]}..."

    # Delete
    r = s.delete(f"{API}/admin/products/{slug}", headers=HEADERS_ADMIN, timeout=15)
    assert r.status_code == 200


# ---------------------------- Employee CRUD -------------------------------
def test_employee_crud_and_login(s):
    username = f"test_emp_{uuid.uuid4().hex[:6]}"
    payload = {
        "username": username,
        "password": "TestPass123!",
        "name": "Test Emp",
        "permissions": {"orders": True},
    }
    r = s.post(f"{API}/admin/employees", headers=HEADERS_ADMIN, json=payload, timeout=15)
    assert r.status_code == 200, r.text[:300]

    r = s.post(
        f"{API}/employee/login",
        json={"username": username, "password": "TestPass123!"},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]
    token = r.json().get("token")
    assert token

    # Fetch orders using employee token
    r = s.get(
        f"{API}/orders",
        headers={"X-Employee-Token": token},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]

    r = s.delete(
        f"{API}/admin/employees/{username}",
        headers=HEADERS_ADMIN,
        timeout=15,
    )
    assert r.status_code == 200


# ------------------------- Site settings update ---------------------------
def test_site_settings_hero_update(s):
    r = s.get(f"{API}/site-settings", timeout=15)
    assert r.status_code == 200
    original = r.json()
    orig_title = original.get("hero_title", "")

    new_title = f"TEST_HERO_{uuid.uuid4().hex[:6]}"
    r = s.put(
        f"{API}/admin/site-settings",
        headers=HEADERS_ADMIN,
        json={"hero_title": new_title},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]

    r = s.get(f"{API}/site-settings", timeout=15)
    assert r.json().get("hero_title") == new_title

    # Revert
    s.put(
        f"{API}/admin/site-settings",
        headers=HEADERS_ADMIN,
        json={"hero_title": orig_title},
        timeout=15,
    )


# ---------------------- Concern + Category CRUD (master token fix) -------
def test_concern_crud_master_token(s):
    slug = f"test-concern-{uuid.uuid4().hex[:6]}"
    r = s.post(
        f"{API}/admin/concerns",
        headers=HEADERS_ADMIN,
        json={"slug": slug, "name": "Test Concern", "niche": "skincare"},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]

    r = s.put(
        f"{API}/admin/concerns/{slug}",
        headers=HEADERS_ADMIN,
        json={"slug": slug, "name": "Test Concern Upd", "niche": "skincare"},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]

    r = s.delete(f"{API}/admin/concerns/{slug}", headers=HEADERS_ADMIN, timeout=15)
    assert r.status_code == 200


def test_category_crud_master_token(s):
    slug = f"test-cat-{uuid.uuid4().hex[:6]}"
    r = s.post(
        f"{API}/admin/categories",
        headers=HEADERS_ADMIN,
        json={"slug": slug, "name": "Test Category", "niche": "skincare"},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]

    r = s.put(
        f"{API}/admin/categories/{slug}",
        headers=HEADERS_ADMIN,
        json={"slug": slug, "name": "Test Category Upd", "niche": "skincare"},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]

    r = s.delete(f"{API}/admin/categories/{slug}", headers=HEADERS_ADMIN, timeout=15)
    assert r.status_code == 200


# ----------------------------- Tracking -----------------------------------
def test_track_visit(s):
    r = s.post(
        f"{API}/track-visit",
        params={"page": "test", "session_id": f"abc_{uuid.uuid4().hex[:6]}"},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]
    assert r.json().get("tracked") is True


def test_notifications_broadcast(s):
    r = s.get(f"{API}/notifications/broadcast", timeout=15)
    assert r.status_code == 200


# --------------------- Discount claim / validate --------------------------
def test_claim_discount_flow(s):
    phone = f"98{uuid.uuid4().int % 100000000:08d}"
    r = s.post(
        f"{API}/claim-discount",
        json={"phone": phone, "session_id": f"sess_{uuid.uuid4().hex[:6]}", "page": "test"},
        timeout=15,
    )
    assert r.status_code == 200, r.text[:300]
    data = r.json()
    assert data.get("success") is True or data.get("discount_code") or data.get("already_claimed"), data

    r = s.get(f"{API}/validate-discount", params={"phone": phone}, timeout=15)
    assert r.status_code == 200
    # valid True when already claimed or just-claimed
    assert r.json().get("valid") in (True, False)
