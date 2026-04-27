# Celesta Glow (CG8) - Skincare & Cosmetics E-Commerce

## Original Problem Statement
"https://github.com/shadnazar/Hrms4.git, build it without asking anything from this git"

(Repo named Hrms4 contains the Celesta Glow CG8 skincare/cosmetics e-commerce code.)

## Overview
Multi-niche skincare/cosmetics e-commerce (FastAPI + React 19 + MongoDB) — admin panel, employee portal, AI skin analysis, blog system, consultation booking, multi-banner hero carousel, TBL preorder, AI BG removal, referral program.

## Architecture
- Backend: FastAPI (`/app/backend/server.py` + `routes/` + `services/` + `models/`)
- Frontend: React 19 + CRA + craco + Tailwind + shadcn/ui (`/app/frontend/src`)
- DB: MongoDB (idempotent migrations on startup)
- Auth: Admin token (`celestaglow2024`) via `X-Admin-Token` header
- AI: Gemini Nano Banana for image bg removal, Emergent LLM key for content gen

## Admin Credentials
- Token / password: `celestaglow2024`

## Setup (Apr 27, 2026)
- Cloned repo into `/app/`, preserved `.env` files
- Installed Python deps + `yarn install`
- Added `EMERGENT_LLM_KEY`, `ADMIN_PASSWORD` to backend `.env`
- Both supervisor services RUNNING

## What's Implemented This Session (Apr 27, 2026)

### Iter 1 — Bootstrap
- Cloned + ran the existing CG8 stack; 27 products + 3 combos + 3 niches + monthly coupons seeded.

### Iter 2 — Admin product visibility + TBL UI + Premium Kit
- **Bug fix**: Niche home pages (`Homepage` / `SkincareHome` / `CosmeticsHome`) capped at top-10 by reviews_count → new admin products with 0 reviews never showed. Removed slice; all niche products now render.
- **TBL UX**: Replaced grey "Coming Soon" disabled cart with a brand-aligned amber/orange `TBL · Pre-order` pill (animated clock, gradient sheen). Applied to ConcernCategoryPage + ShopPage.
- **Complete Anti-Aging Kit**: Redesigned with deep emerald gradient background, "FLAGSHIP · BEST VALUE" eyebrow, gold "SAVE ₹X" pill, "5 IN STEP KIT" rotated badge, "SIGNATURE BUNDLE" + dermatologically-tested chips, italic gold subtitle, "What's inside" pills, gold-gradient ₹ price, premium gold CTA, 4 trust footer items. Looks valuable.

### Iter 3 — Mobile keyboard, TBL preorder, full-app scan
- **Bug fix (keyboard)**: `CheckoutPage` defined `Field` *inside* the component → every keystroke remounted the input → mobile keyboard dismissed. Fixed by moving `Field` to module scope as `React.memo`, with `handleFieldChange` wrapped in `useCallback`. Verified 8-char typing keeps focus on mobile 390x844.
- **Bug fix (TBL preorder orderable)**: Was rendering `<Link to=/product/...>` for TBL items — preorder-enabled products couldn't be added to cart. Now: `preorder_enabled !== false` → clickable button calls `addToCart` + increments preorder_count. `preorder_enabled === false` → muted gold disabled "TBL · Coming soon" pill. Same upgrade applied to `ProductDetailPage` (main + sticky mobile CTA + image badge).
- **Bug fix (admin auth)**: `/api/admin/concerns` and `/api/admin/categories` rejected the master token (only checked `admin_sessions`). `verify_admin()` in `routes/concerns.py` now accepts master token (env or default).
- **Full regression sweep** by testing agent: 29/29 backend pytest cases pass; product CRUD, order lifecycle (place/track/ship/deliver), coupon CRUD, employee CRUD+login, site-settings update, concern/category CRUD, tracking, discount/visitor leads — all ✅. Frontend: checkout keyboard, TBL preorder click, TBL disabled variant, niche home product counts — all ✅.

## Files Touched (Apr 27, 2026 — iter 2 + 3)
- `/app/frontend/src/pages/Homepage.js` — remove slice cap; rich Complete Kit redesign
- `/app/frontend/src/pages/SkincareHome.js` — remove slice cap
- `/app/frontend/src/pages/CosmeticsHome.js` — remove slice cap
- `/app/frontend/src/pages/ConcernCategoryPage.js` — TBL pill (preorder + disabled variants)
- `/app/frontend/src/pages/ShopPage.js` — TBL pill (preorder + disabled variants)
- `/app/frontend/src/pages/ProductDetailPage.js` — TBL pills brand-aligned (main + sticky CTA + image badge)
- `/app/frontend/src/pages/CheckoutPage.js` — Field hoisted to module scope as React.memo + useCallback
- `/app/backend/routes/concerns.py` — verify_admin accepts master token

## Pages/Features Available (cloned)
Home, Shop, Product Detail, Cart, Checkout, Order Success, Track Order, Account, Skin Analysis, Blog, Categories, Concerns, Routine, About, Contact, Policy pages, Search, Admin Panel (Products/Banners/Orders/Customers/Coupons/SiteSettings/Niche/Blog/Analytics/Retention/UserJourney/WhatsApp/SEO/AIStudio/LandingPages), Employee Portal (Dashboard/Orders/Customers/Blogs/Consultations/LandingPages/Analytics).

## Next Action Items
- Optional: Configure Razorpay LIVE keys, SMTP, WhatsApp Business API, Delhivery API token (those external integrations are not in `.env`).
- Consider: Split `server.py` (2826 lines) into per-resource routers; same for `routes/products.py` (1171 lines).
- Consider: Make `slug` optional in ConcernUpsert/CategoryUpsert PUT body (currently required even when in URL path).

## Future / Backlog
- Newly-added auto-pulse badge for products created in last 7 days
- ESLint warning cleanup on `useEffect` deps across admin pages
- Lazy-load admin/employee bundles
- SEO audit + sitemap refresh
- Crop/reposition UI after AI bg removal
