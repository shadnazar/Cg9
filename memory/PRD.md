# Celesta Glow (CG8) - Skincare & Cosmetics E-Commerce

## Original Problem Statement
"https://github.com/shadnazar/Hrms4.git, build it without asking anything from this git"

(Note: repo is named Hrms4 but contains the Celesta Glow CG8 skincare e-commerce codebase.)

## Overview
Multi-niche skincare/cosmetics e-commerce platform (FastAPI + React 19 + MongoDB) with admin panel, employee portal, AI skin analysis, blog system, consultation booking, multi-banner hero carousel, TBL preorder, AI background removal, and referral system.

## Architecture
- Backend: FastAPI (`/app/backend/server.py` + `routes/` + `services/` + `models/`)
- Frontend: React 19 + CRA + craco + Tailwind + shadcn/ui (`/app/frontend/src`)
- DB: MongoDB (idempotent migrations + concerns_seed run on startup)
- Auth: Admin token (`celestaglow2024`) via `X-Admin-Token` header or `/api/admin/login`
- AI: Gemini Nano Banana (image bg removal), Emergent LLM key for content generation

## Admin Credentials
- Admin token / password: `celestaglow2024`

## Setup This Session (Apr 27, 2026)
- Cloned `shadnazar/Hrms4` (Celesta Glow codebase) → synced into `/app/` (preserved `.env` files)
- `pip install -r requirements.txt` — installed all backend deps incl. razorpay, emergentintegrations
- `yarn install` — React 19 deps installed
- Added to `/app/backend/.env`: `EMERGENT_LLM_KEY`, `ADMIN_PASSWORD`
- `supervisorctl restart backend frontend` — both RUNNING
- Verified: homepage renders, `/api/` returns "Celesta Glow API", `/api/products` HTTP 200
- Migrations + seed ran successfully: 27 products, 3 combos, 3 niches, monthly coupons, WELCOME50

## Pages/Features Available (cloned)
- Home, Shop, Product Detail, Cart, Checkout, Order Success, Track Order, Account, Skin Analysis, Blog, Categories, Concerns, Routine, About, Contact, Policy pages, Search
- Admin panel: Products, Banners, Orders, Customers, Coupons, Site Settings, Niche Customization, Blog, Analytics, Retention, User Journey, WhatsApp, SEO, AI Studio, Landing Pages
- Employee portal: Dashboard, Orders, Customers, Blogs, Consultations, LandingPages, Analytics
- Services: AI content/skin analyzer, blog generator, Delhivery shipping, WhatsApp, referrals, image, customer service
- AI background removal (Gemini Nano Banana) for product images
- Multi-banner hero carousel, multi-product cart, combos, TBL (To-Be-Launched) preorder, badges, offer pricing, URL analyzer scraper
- Referral program (₹100 cashback / ₹50 friend discount)
- Push notifications + in-site broadcasts

## Next Action Items
- Optional: Add Razorpay LIVE keys (RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET) for payments
- Optional: Add SMTP credentials for order email confirmations
- Optional: Add WhatsApp Business API credentials
- Optional: Add Delhivery API token for live shipment creation

## Future / Backlog
- ESLint warnings cleanup on useEffect deps
- Crop/reposition UI after AI bg removal
- Lazy-load admin/employee bundles
- SEO audit + sitemap refresh
