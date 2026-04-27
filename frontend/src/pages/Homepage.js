import React, { useEffect, useState, useMemo } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import { ArrowRight, ChevronRight, Flame, Sparkles, ShoppingCart, Star, Truck, Shield, Check } from 'lucide-react';
import { useTracking } from '../providers/TrackingProvider';
import SearchBar from '../components/SearchBar';
import TrustStrip from '../components/TrustStrip';
import NicheHero from '../components/NicheHero';
import HeroCarousel from '../components/HeroCarousel'; // eslint-disable-line no-unused-vars
import { ProductCard } from './ConcernCategoryPage';
import { playCartSound } from '../utils/cartSound';

const API = process.env.REACT_APP_BACKEND_URL;
const ACCENT = '#0f766e';
const ACCENT_DARK = '#115e59';
const ACCENT_BG = '#d1fae5';

const BANNER_IMG = 'https://customer-assets.emergentagent.com/job_cg3-render/artifacts/uscaqcsg_217BA6A6-1F87-44A3-AD2C-F750B48A11EF.png';
/* Mobile-only tighter crop (clean wide cream/serum shot) */
const BANNER_IMG_MOBILE = 'https://images.unsplash.com/photo-1620916566398-39f1143ab7be?auto=format&fit=crop&w=1200&q=80';

/* ---- Cart helpers (preserved API for the rest of the app) ---- */
const getCart = () => JSON.parse(sessionStorage.getItem('cart') || '{"items":[]}');
const saveCart = (cart) => { sessionStorage.setItem('cart', JSON.stringify(cart)); window.dispatchEvent(new Event('cartUpdated')); };
const addToCart = (slug, quantity = 1) => {
  const cart = getCart();
  const existing = cart.items.find(i => i.product_slug === slug);
  if (existing) existing.quantity += quantity;
  else cart.items.push({ product_slug: slug, quantity });
  saveCart(cart);
  playCartSound();
};
const addComboToCart = (comboId, quantity = 1) => {
  const cart = getCart();
  const existing = cart.items.find(i => i.combo_id === comboId);
  if (existing) existing.quantity += quantity;
  else cart.items.push({ combo_id: comboId, quantity });
  saveCart(cart);
  playCartSound();
};
const setProductQty = (slug, quantity) => {
  const cart = getCart();
  const idx = cart.items.findIndex(i => i.product_slug === slug);
  if (quantity <= 0) {
    if (idx > -1) cart.items.splice(idx, 1);
  } else if (idx > -1) {
    cart.items[idx].quantity = quantity;
  } else {
    cart.items.push({ product_slug: slug, quantity });
    playCartSound();
  }
  saveCart(cart);
};
const getProductQty = (slug) => {
  const cart = getCart();
  const item = cart.items.find(i => i.product_slug === slug);
  return item ? item.quantity : 0;
};
export { getCart, saveCart, addToCart, addComboToCart, setProductQty, getProductQty };

/**
 * Homepage (Anti-Aging niche home for `/`).
 * Simplified to match Skincare/Cosmetics niche pages:
 *  1. Search bar
 *  2. Hero banner (image-as-background, text overlay left)
 *  3. Trust strip
 *  4. Anti-Aging bestsellers grid
 *  5. Complete Kit (flagship offer)
 *  6. CTA card
 */
function Homepage() {
  const { trackAction } = useTracking();
  const [products, setProducts] = useState([]);
  const [combos, setCombos] = useState([]);
  const [settings, setSettings] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      axios.get(`${API}/api/products?niche=anti-aging`),
      axios.get(`${API}/api/combos`),
      axios.get(`${API}/api/site-settings`),
    ])
      .then(([p, c, s]) => { setProducts(p.data || []); setCombos(c.data || []); setSettings(s.data || {}); })
      .finally(() => setLoading(false));
  }, []);

  // Per-niche customization (admin-editable). Falls back to hardcoded defaults if missing.
  const niche = (settings?.niche_settings && settings.niche_settings['anti-aging']) || {};
  const hero = niche.hero || {};
  const bs = niche.bestsellers || {};
  const ctaCfg = niche.cta_section || {};
  const accent = hero.accent || ACCENT;
  const accentDark = hero.accent_dark || ACCENT_DARK;
  const accentBg = hero.accent_bg || ACCENT_BG;

  const sortedProducts = useMemo(() => {
    const arr = [...products];
    const by = bs.sort_by || 'reviews_count';
    if (by === 'reviews_count') arr.sort((a, b) => (b.reviews_count || 0) - (a.reviews_count || 0));
    else if (by === 'rating') arr.sort((a, b) => (b.rating || 0) - (a.rating || 0));
    else if (by === 'price_asc') arr.sort((a, b) => (a.prepaid_price || 0) - (b.prepaid_price || 0));
    else if (by === 'price_desc') arr.sort((a, b) => (b.prepaid_price || 0) - (a.prepaid_price || 0));
    else arr.sort((a, b) => (a.sort_order || 99) - (b.sort_order || 99));
    // Default to showing ALL products in the niche so newly added products from admin always appear.
    // Admin can still set a custom limit via niche_settings.bestsellers.limit if they want.
    // Always show every product in the niche so newly added admin products are immediately visible.
    return arr;
  }, [products, bs.sort_by]);

  const kit = combos.find(c => c.combo_id === 'complete-anti-aging-kit');

  const handleAddCombo = (id) => { addComboToCart(id); trackAction('add_combo', { combo_id: id }); };

  return (
    <div className="bg-stone-50/40" data-testid="homepage">
      <SearchBar accent={accent} niche="anti-aging" testId="anti-aging-search-bar" />

      <NicheHero
        bgImage={hero.image_desktop || BANNER_IMG}
        mobileBgImage={hero.image_mobile || BANNER_IMG_MOBILE}
        eyebrow={hero.eyebrow || 'Anti-Aging'}
        eyebrowDot={accent}
        eyebrowText={accentDark}
        title={<>{hero.title_line1 || 'Visible firming'}<br/><span className="italic font-light" style={{ color: accentDark }}>{hero.title_line2 || '\u0026 youthful glow.'}</span></>}
        subtitle={hero.subtitle || 'Clinical-grade Retinol, Vitamin C and Peptides — formulated for Indian skin to reduce fine lines and brighten in 4 weeks.'}
        cta1={{ label: hero.cta1_label || 'Shop the routine', to: hero.cta1_link || '/categories' }}
        cta2={{ label: hero.cta2_label || 'Free Skin Analysis', to: hero.cta2_link || '/skin-analysis' }}
        accent={accent}
        accentDark={accentDark}
        testId="anti-aging-hero"
      />

      <div className="pt-5 sm:pt-7">
        <TrustStrip accent={accent} accentBg={accentBg} />
      </div>

      {/* Banner carousel removed per user request on Anti-Aging niche home. */}

      {/* Complete Kit — flagship single-card offer (admin-toggleable) — premium brand-aligned design */}
      {niche.show_complete_kit !== false && kit && (
        <section className="max-w-7xl mx-auto px-3 sm:px-6 pt-6 sm:pt-12" data-testid="complete-kit-section">
          {/* Eyebrow strip */}
          <div className="flex items-center justify-center gap-3 mb-4 sm:mb-6">
            <span className="hidden sm:block h-px w-16 bg-gradient-to-r from-transparent to-emerald-300/70" />
            <span className="inline-flex items-center gap-2 bg-gradient-to-r from-emerald-50 to-amber-50 ring-1 ring-emerald-200/60 px-3.5 py-1.5 rounded-full">
              <Sparkles size={11} className="text-amber-600" />
              <span className="text-[10px] sm:text-[11px] font-black tracking-[0.32em] text-emerald-900 uppercase">Flagship · Best Value</span>
              <Sparkles size={11} className="text-amber-600" />
            </span>
            <span className="hidden sm:block h-px w-16 bg-gradient-to-l from-transparent to-emerald-300/70" />
          </div>

          <div className="relative group/kit">
            {/* Outer glow ring */}
            <div className="absolute -inset-px bg-gradient-to-br from-emerald-300/40 via-amber-200/30 to-emerald-300/40 rounded-[28px] blur-[2px] opacity-70 group-hover/kit:opacity-100 transition-opacity duration-700" />

            <div className="relative bg-gradient-to-br from-emerald-950 via-emerald-900 to-emerald-950 rounded-[26px] overflow-hidden shadow-[0_30px_80px_-20px_rgba(6,78,59,0.55)]">
              {/* Decorative pattern */}
              <div className="absolute inset-0 opacity-[0.06] pointer-events-none" style={{ backgroundImage: 'radial-gradient(circle at 1px 1px, #fff 1px, transparent 0)', backgroundSize: '24px 24px' }} />
              {/* Soft corner glows */}
              <div className="absolute -top-24 -right-24 w-72 h-72 rounded-full bg-amber-400/15 blur-3xl pointer-events-none" />
              <div className="absolute -bottom-24 -left-24 w-72 h-72 rounded-full bg-emerald-400/20 blur-3xl pointer-events-none" />
              {/* Animated shimmer line */}
              <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-amber-300/70 to-transparent" />

              <div className="relative grid grid-cols-1 lg:grid-cols-12 gap-0">
                {/* LEFT — Product visual + decorations */}
                <div className="relative lg:col-span-5 aspect-[4/3] lg:aspect-auto bg-gradient-to-br from-emerald-50 via-amber-50/40 to-emerald-50 flex items-center justify-center p-6 sm:p-8 overflow-hidden">
                  {/* Premium savings ribbon */}
                  <div className="absolute top-4 left-4 z-10">
                    <div className="relative bg-gradient-to-r from-amber-400 via-amber-500 to-orange-400 text-emerald-950 font-black text-[10px] sm:text-[11px] px-3 py-1.5 rounded-full shadow-lg shadow-amber-700/30 tracking-[0.16em] uppercase ring-1 ring-amber-300/60">
                      <span className="absolute inset-0 bg-[radial-gradient(circle_at_30%_30%,rgba(255,255,255,0.5),transparent_60%)] rounded-full pointer-events-none" />
                      <span className="relative">Save ₹{(kit.mrp_total - kit.combo_prepaid_price)?.toLocaleString()}</span>
                    </div>
                  </div>

                  {/* "5 in 1" floating badge — top-right */}
                  <div className="absolute top-4 right-4 z-10 hidden sm:flex flex-col items-center justify-center w-16 h-16 rounded-full bg-white shadow-xl ring-2 ring-amber-300/60 rotate-[8deg]">
                    <span className="text-[9px] font-black text-emerald-700 tracking-[0.2em] uppercase leading-none">In</span>
                    <span className="text-2xl font-black text-emerald-900 leading-none -mt-0.5">{(kit.product_slugs || []).length || 5}</span>
                    <span className="text-[8px] font-black text-emerald-700 tracking-[0.2em] uppercase mt-0.5">step kit</span>
                  </div>

                  {/* Product image OR rich placeholder */}
                  {kit.image ? (
                    <img src={kit.image} alt={kit.name} className="relative z-[2] max-w-[88%] max-h-[88%] object-contain drop-shadow-[0_24px_40px_rgba(6,78,59,0.18)] group-hover/kit:scale-[1.04] group-hover/kit:-translate-y-1 transition-transform duration-700" />
                  ) : (
                    <div className="relative z-[2] flex flex-col items-center justify-center text-center">
                      {/* Stacked product circles representing 5 items */}
                      <div className="flex items-center justify-center -space-x-3 mb-4">
                        {[
                          { bg: 'from-emerald-200 to-emerald-300', icon: '🧴' },
                          { bg: 'from-amber-200 to-amber-300', icon: '🌿' },
                          { bg: 'from-rose-200 to-rose-300', icon: '✨' },
                          { bg: 'from-emerald-300 to-emerald-400', icon: '💧' },
                          { bg: 'from-amber-300 to-orange-300', icon: '☀️' },
                        ].map((c, i) => (
                          <div key={i} className={`w-12 h-12 sm:w-14 sm:h-14 rounded-full bg-gradient-to-br ${c.bg} ring-4 ring-white shadow-md flex items-center justify-center text-xl sm:text-2xl`} style={{ zIndex: 5 - i }}>
                            {c.icon}
                          </div>
                        ))}
                      </div>
                      <p className="text-[10px] sm:text-[11px] font-black tracking-[0.28em] text-emerald-700 uppercase">Complete Routine</p>
                      <p className="text-[10px] sm:text-[11px] mt-0.5 text-emerald-600/70 font-medium">Cleanse · Treat · Hydrate · Protect</p>
                    </div>
                  )}

                  {/* Grounding shadow */}
                  <div className="absolute bottom-[10%] left-1/2 -translate-x-1/2 w-[60%] h-3 bg-emerald-950/15 blur-2xl rounded-full" />
                </div>

                {/* RIGHT — Content */}
                <div className="relative lg:col-span-7 p-6 sm:p-8 lg:p-10 flex flex-col justify-center text-white">
                  {/* Badge row */}
                  <div className="flex items-center gap-2 mb-3 sm:mb-4">
                    <span className="inline-flex items-center gap-1.5 bg-white/10 backdrop-blur-sm ring-1 ring-emerald-300/30 px-2.5 py-1 rounded-full">
                      <span className="w-1.5 h-1.5 bg-amber-300 rounded-full animate-pulse" />
                      <span className="text-[9px] sm:text-[10px] font-black tracking-[0.3em] text-amber-200 uppercase">Signature Bundle</span>
                    </span>
                    <span className="hidden sm:inline-flex items-center gap-1 text-[10px] font-bold text-emerald-200/80 tracking-wide">
                      <Check size={11} className="text-amber-300" /> Dermatologically tested
                    </span>
                  </div>

                  {/* Title */}
                  <h3 className="font-heading text-2xl sm:text-3xl lg:text-4xl font-black leading-[1.1] mb-2 sm:mb-3 tracking-tight">
                    {kit.name}
                    <span className="block text-amber-300 italic font-light text-base sm:text-lg lg:text-xl mt-1.5 tracking-normal">— a complete 4-week glow-up</span>
                  </h3>

                  <p className="text-xs sm:text-sm text-emerald-100/80 mb-4 sm:mb-5 leading-relaxed line-clamp-2 max-w-xl">{kit.description}</p>

                  {/* Rating + reviews row */}
                  <div className="flex items-center gap-2 mb-4 sm:mb-5">
                    <div className="flex">
                      {[1,2,3,4,5].map(i => <Star key={i} size={13} className="fill-amber-300 text-amber-300" />)}
                    </div>
                    <span className="text-[11px] sm:text-xs text-emerald-100/90 font-bold">4.9</span>
                    <span className="w-px h-3 bg-emerald-300/40" />
                    <span className="text-[11px] sm:text-xs text-emerald-100/70 font-medium">12,000+ reviews</span>
                    <span className="hidden sm:inline w-px h-3 bg-emerald-300/40" />
                    <span className="hidden sm:inline-flex items-center gap-1 text-[10px] text-amber-200 font-bold tracking-wide">
                      <Sparkles size={10} /> 96% saw visible results
                    </span>
                  </div>

                  {/* What's inside — pills */}
                  <div className="mb-4 sm:mb-5">
                    <p className="text-[9px] sm:text-[10px] font-black tracking-[0.3em] text-emerald-300/80 uppercase mb-2">What&rsquo;s inside</p>
                    <div className="flex flex-wrap gap-1.5">
                      {['Cleanser', 'Serum', 'Eye Cream', 'Night Cream', 'Sunscreen'].map((step) => (
                        <span key={step} className="inline-flex items-center gap-1 bg-white/8 ring-1 ring-emerald-300/25 backdrop-blur-sm px-2.5 py-1 rounded-full text-[10px] sm:text-[11px] font-bold text-emerald-50">
                          <Check size={9} className="text-amber-300" /> {step}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Price + CTA row */}
                  <div className="flex flex-col sm:flex-row sm:items-end gap-3 sm:gap-5">
                    <div className="flex flex-col">
                      <div className="flex items-baseline gap-2">
                        <span className="text-[10px] sm:text-[11px] font-bold text-emerald-300/70 line-through">₹{kit.mrp_total?.toLocaleString()}</span>
                        <span className="text-[10px] font-black tracking-wider bg-amber-400 text-emerald-950 px-2 py-0.5 rounded-full">−{kit.discount_percent}% OFF</span>
                      </div>
                      <div className="flex items-baseline gap-2 mt-0.5">
                        <span className="text-3xl sm:text-4xl lg:text-5xl font-black tracking-tight bg-gradient-to-r from-white via-amber-100 to-amber-200 bg-clip-text text-transparent leading-none">₹{kit.combo_prepaid_price?.toLocaleString()}</span>
                        <span className="text-[10px] sm:text-[11px] text-emerald-200/70 font-medium">all-inclusive</span>
                      </div>
                    </div>

                    <button
                      onClick={() => handleAddCombo(kit.combo_id)}
                      data-testid="add-complete-kit"
                      className="group/btn relative overflow-hidden flex-1 sm:flex-none bg-gradient-to-r from-amber-400 via-amber-500 to-orange-400 hover:from-amber-300 hover:via-amber-400 hover:to-orange-300 text-emerald-950 font-black py-3.5 px-6 sm:px-7 rounded-full text-sm tracking-wide shadow-[0_14px_36px_-8px_rgba(245,158,11,0.55)] transition-all hover:-translate-y-0.5 active:scale-[0.99] flex items-center justify-center gap-2 ring-1 ring-amber-200/50"
                    >
                      <span className="absolute inset-0 bg-[radial-gradient(circle_at_30%_30%,rgba(255,255,255,0.45),transparent_55%)] pointer-events-none" />
                      <span className="relative flex items-center gap-2">
                        <ShoppingCart size={16} /> Add Complete Kit <ArrowRight size={14} className="transition-transform group-hover/btn:translate-x-1" />
                      </span>
                    </button>
                  </div>

                  {/* Trust footer */}
                  <div className="mt-4 sm:mt-5 pt-4 border-t border-emerald-300/15 flex flex-wrap items-center gap-x-4 gap-y-2 text-[10px] sm:text-[11px] text-emerald-100/80">
                    <span className="flex items-center gap-1.5"><Truck size={11} className="text-amber-300" /> Free shipping</span>
                    <span className="flex items-center gap-1.5"><Shield size={11} className="text-amber-300" /> 30-day return</span>
                    <span className="flex items-center gap-1.5"><Check size={11} className="text-amber-300" /> COD available</span>
                    <span className="flex items-center gap-1.5"><Sparkles size={11} className="text-amber-300" /> Free skin analysis</span>
                  </div>
                </div>
              </div>

              {/* Bottom shimmer line */}
              <div className="absolute bottom-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-amber-300/70 to-transparent" />
            </div>
          </div>
        </section>
      )}

      {/* Bestsellers — admin-toggleable */}
      {bs.enabled !== false && (
      <section className="max-w-7xl mx-auto px-3 sm:px-6 py-6 sm:py-10">
        <div className="flex items-end justify-between mb-4 sm:mb-6 px-1 sm:px-0">
          <div>
            <p className="text-[10px] sm:text-[11px] font-bold tracking-[0.4em] uppercase mb-1 sm:mb-1.5 flex items-center gap-2" style={{ color: accent }}>
              <Flame size={11} style={{ fill: accent, color: accent }} /> {bs.eyebrow || 'Trending now'}
            </p>
            <h2 className="font-heading text-lg sm:text-2xl lg:text-3xl font-black text-gray-900 leading-tight">
              {bs.title_prefix || 'Anti-Aging'} <span className="italic" style={{ color: accent }}>{bs.title_highlight || 'Bestsellers'}</span>
            </h2>
          </div>
          <Link to="/shop" className="text-[11px] sm:text-xs font-bold flex items-center gap-1 hover:underline" style={{ color: accent }}>
            View all <ArrowRight size={12} />
          </Link>
        </div>
        {loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-3 sm:gap-5 animate-pulse">
            {[...Array(5)].map((_, i) => <div key={i} className="aspect-[3/5] bg-gradient-to-br from-stone-100 to-stone-200 rounded-3xl" />)}
          </div>
        ) : sortedProducts.length === 0 ? (
          <div className="bg-white rounded-2xl p-8 text-center text-sm text-gray-500 ring-1 ring-emerald-100">No bestsellers yet — check back soon.</div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-3 sm:gap-5">
            {sortedProducts.map(p => <ProductCard key={p.slug} product={p} />)}
          </div>
        )}
      </section>
      )}

      {/* Customer reviews — admin-toggleable + admin-editable list */}
      {niche.show_reviews !== false && <ReviewsSection accent={accent} accentDark={accentDark} reviews={niche.reviews} title={niche.reviews_title} eyebrow={niche.reviews_eyebrow} />}

      {/* Dermatologist section — admin-toggleable + editable copy */}
      {niche.show_dermatologist !== false && <DermatologistSection accent={accent} accentDark={accentDark} cfg={niche.dermatologist} />}

      {/* FAQ — admin-toggleable + admin-editable list */}
      {niche.show_faq !== false && <FaqSection accent={accent} accentDark={accentDark} faqs={niche.faqs} title={niche.faq_title} eyebrow={niche.faq_eyebrow} />}

      {/* Routine CTA — admin-editable */}
      {ctaCfg.enabled !== false && (
      <section className="relative overflow-hidden" style={{ background: `linear-gradient(to right, ${ctaCfg.bg_from || '#047857'}, ${ctaCfg.bg_via || '#065f46'}, ${ctaCfg.bg_to || '#115e59'})` }}>
        <div className="absolute inset-0 opacity-15 pointer-events-none" style={{ backgroundImage: 'radial-gradient(circle at 85% 15%, white 0%, transparent 50%), radial-gradient(circle at 15% 85%, white 0%, transparent 50%)' }} />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 py-8 sm:py-12 text-center">
          <p className="text-[10px] sm:text-[11px] font-black tracking-[0.4em] text-emerald-200 uppercase mb-2">{ctaCfg.eyebrow || 'Build your routine'}</p>
          <h2 className="font-heading text-lg sm:text-2xl lg:text-3xl font-black text-white leading-tight mb-2">{ctaCfg.title || 'Not sure where to start?'}</h2>
          <p className="text-xs sm:text-sm text-emerald-100 max-w-xl mx-auto mb-4 sm:mb-5">{ctaCfg.subtitle || "Tell us your skin type — we'll build a personalized AM & PM ritual in 2 seconds."}</p>
          <Link to={ctaCfg.button_link || '/routine'} className="inline-flex items-center gap-2 bg-white hover:bg-emerald-50 text-emerald-900 px-5 py-2.5 rounded-full font-black text-xs sm:text-sm shadow-2xl hover:-translate-y-0.5 transition-all">
            <Sparkles size={13} className="text-emerald-700" /> {ctaCfg.button_label || 'Start Routine Builder'} <ChevronRight size={13} />
          </Link>
        </div>
      </section>
      )}
    </div>
  );
}

export default Homepage;

/* ===================== Anti-Aging-only sections ===================== */

import { Quote, ChevronDown, BadgeCheck } from 'lucide-react';

function ReviewsSection({ accent, accentDark, reviews: customReviews, title, eyebrow }) {
  const defaults = [
    { name: 'Priya S.', age: '32', city: 'Bengaluru', rating: 5, days: 28, body: 'I noticed a real change in my fine lines around the eyes after 4 weeks. Skin feels firmer and looks visibly brighter every morning.', verified: true, image: 'https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=200&q=80' },
    { name: 'Riya M.',   age: '38', city: 'Mumbai',    rating: 5, days: 42, body: 'My dermat recommended retinol and Celesta Glow was the only one my sensitive skin tolerated. No purging, just glow.', verified: true, image: 'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?auto=format&fit=crop&w=200&q=80' },
    { name: 'Anjali K.', age: '45', city: 'Delhi',     rating: 5, days: 60, body: 'At 45, I had stopped expecting visible changes. Six weeks in, my husband actually noticed. That says everything.', verified: true, image: 'https://images.unsplash.com/photo-1544005313-94ddf0286df2?auto=format&fit=crop&w=200&q=80' },
    { name: 'Sneha R.',  age: '29', city: 'Hyderabad', rating: 5, days: 21, body: 'The Vitamin C serum is hands down the best I have used. Pigmentation around my mouth has faded so much.', verified: true, image: 'https://images.unsplash.com/photo-1531746020798-e6953c6e8e04?auto=format&fit=crop&w=200&q=80' },
  ];
  const reviews = (Array.isArray(customReviews) && customReviews.length > 0) ? customReviews : defaults;
  return (
    <section className="bg-white py-8 sm:py-12" data-testid="anti-aging-reviews">
      <div className="max-w-7xl mx-auto px-3 sm:px-6">
        <div className="flex items-end justify-between mb-5 sm:mb-7">
          <div>
            <p className="text-[10px] sm:text-[11px] font-bold tracking-[0.4em] uppercase mb-1 sm:mb-1.5" style={{ color: accent }}>{eyebrow || 'Real customers · Real results'}</p>
            <h2 className="font-heading text-lg sm:text-2xl lg:text-3xl font-black text-gray-900 leading-tight">
              {title ? (
                <>{title.split(' ').slice(0, -1).join(' ')} <span className="italic" style={{ color: accent }}>{title.split(' ').slice(-1)[0]}</span></>
              ) : (
                <>What our <span className="italic" style={{ color: accent }}>community</span> says</>
              )}
            </h2>
          </div>
          <div className="hidden sm:flex items-center gap-1.5">
            {[1,2,3,4,5].map(i => <Star key={i} size={14} className="fill-amber-400 text-amber-400" />)}
            <span className="text-xs text-stone-600 font-bold ml-1">4.9 / 5 · 12,400+</span>
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
          {reviews.map(r => (
            <div key={r.name} className="relative bg-gradient-to-br from-stone-50 to-white rounded-2xl ring-1 ring-stone-200 p-4 sm:p-5 hover:shadow-md transition-all" data-testid={`review-${r.name}`}>
              <Quote size={26} className="absolute top-3 right-3 text-stone-200" />
              <div className="mb-3">
                <p className="text-sm font-black text-stone-900 flex items-center gap-1 truncate">{r.name} {r.age && <span className="text-stone-400 font-medium">· {r.age}</span>}</p>
                {r.city && <p className="text-[11px] text-stone-500">{r.city}</p>}
              </div>
              <div className="flex items-center gap-0.5 mb-2">
                {[...Array(r.rating || 5)].map((_, i) => <Star key={i} size={11} className="fill-amber-400 text-amber-400" />)}
              </div>
              <p className="text-[13px] leading-relaxed text-stone-700">"{r.body}"</p>
              <div className="mt-3 flex items-center gap-2 text-[10px] font-bold tracking-wider uppercase" style={{ color: accentDark }}>
                {r.verified !== false && <span className="inline-flex items-center gap-1"><BadgeCheck size={11} /> Verified</span>}
                {r.days && <><span className="text-stone-400">·</span><span className="text-stone-500">{r.days}-day result</span></>}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function DermatologistSection({ accent, accentDark, cfg = {} }) {
  const eyebrow = cfg.eyebrow || 'Dermatologically formulated';
  const titlePart1 = cfg.title_part1 || 'Built with';
  const titleHighlight = cfg.title_highlight || 'board-certified dermatologists';
  const titleSuffix = cfg.title_suffix || ' for Indian skin.';
  const body = cfg.body || 'Every formulation goes through a 3-stage review with dermatology experts who specialize in tropical-climate skin — so the actives that *should* irritate Indian skin (retinol, Vit-C, AHAs) actually work without flushing, peeling or post-inflammatory pigmentation.';
  const stats = (Array.isArray(cfg.stats) && cfg.stats.length > 0) ? cfg.stats : [
    { num: '4', label: 'Weeks to visible firming' },
    { num: '0', label: 'Parabens · Sulfates · Mineral oil' },
    { num: '98%', label: 'Reported softer skin in 30 days' },
  ];
  const cta_label = cfg.cta_label || 'Book free dermat consult';
  const cta_link = cfg.cta_link || '/consultation';
  const image = cfg.image || 'https://images.unsplash.com/photo-1559839734-2b71ea197ec2?auto=format&fit=crop&w=900&q=80';
  return (
    <section className="bg-gradient-to-br from-emerald-50 via-white to-teal-50/40 py-8 sm:py-12" data-testid="anti-aging-dermat">
      <div className="max-w-7xl mx-auto px-3 sm:px-6">
        <div className="bg-white rounded-2xl sm:rounded-3xl ring-1 ring-emerald-100 p-5 sm:p-8 lg:p-10 grid grid-cols-1 lg:grid-cols-12 gap-5 lg:gap-8 items-center">
          <div className="lg:col-span-5">
            <div className="aspect-[4/5] sm:aspect-[4/3] rounded-2xl overflow-hidden ring-1 ring-emerald-100 bg-gradient-to-br from-emerald-50 to-teal-50">
              <img src={image} alt="Board-certified dermatologist" className="w-full h-full object-cover object-top" />
            </div>
          </div>
          <div className="lg:col-span-7">
            <p className="text-[10px] sm:text-[11px] font-bold tracking-[0.4em] uppercase mb-1.5 flex items-center gap-2" style={{ color: accentDark }}>
              <BadgeCheck size={12} style={{ color: accentDark }} /> {eyebrow}
            </p>
            <h2 className="font-heading text-xl sm:text-2xl lg:text-3xl font-black leading-tight text-stone-900 mb-3">
              {titlePart1} <span className="italic" style={{ color: accent }}>{titleHighlight}</span>{titleSuffix}
            </h2>
            <p className="text-sm sm:text-base text-stone-600 leading-relaxed mb-5">{body}</p>
            <div className="grid grid-cols-3 gap-3 mb-5">
              {stats.map(s => (
                <div key={s.label} className="text-center p-3 rounded-xl bg-emerald-50/60 ring-1 ring-emerald-100">
                  <div className="font-heading text-2xl sm:text-3xl font-black leading-none" style={{ color: accentDark }}>{s.num}</div>
                  <p className="text-[10px] mt-1.5 leading-tight" style={{ color: accentDark }}>{s.label}</p>
                </div>
              ))}
            </div>
            <Link to={cta_link} className="inline-flex items-center gap-2 text-white font-black py-2.5 px-5 rounded-full text-xs sm:text-sm tracking-wide shadow-lg shadow-emerald-900/15 transition-all hover:-translate-y-0.5" style={{ background: accent }}>
              {cta_label} <ArrowRight size={13} />
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}

function FaqItem({ q, a, defaultOpen, accent }) {
  const [open, setOpen] = useState(!!defaultOpen);
  return (
    <div className="bg-white rounded-2xl ring-1 ring-stone-200 overflow-hidden" data-testid={`faq-item-${q.slice(0,16).toLowerCase().replace(/\s+/g,'-')}`}>
      <button onClick={() => setOpen(!open)} className="w-full flex items-center justify-between gap-3 px-4 sm:px-5 py-4 text-left hover:bg-stone-50/60 transition-colors">
        <span className="text-sm sm:text-base font-bold text-stone-900 leading-snug">{q}</span>
        <ChevronDown size={18} className={`flex-shrink-0 text-stone-500 transition-transform ${open ? 'rotate-180' : ''}`} style={open ? { color: accent } : undefined} />
      </button>
      {open && (
        <div className="px-4 sm:px-5 pb-4 text-[13px] sm:text-sm text-stone-600 leading-relaxed">{a}</div>
      )}
    </div>
  );
}

function FaqSection({ accent, accentDark, faqs: customFaqs, title, eyebrow }) {
  const defaults = [
    { q: 'How quickly will I see results from the Anti-Aging Kit?', a: 'Most users notice softer skin and a brighter complexion within 7–10 days. Visible firming and reduction in fine lines typically appear at 4 weeks of consistent AM + PM use.' },
    { q: 'Is retinol safe for Indian skin? Will it cause irritation?', a: 'Our retinol is encapsulated in a slow-release matrix specifically tested on melanin-rich, tropical skin types. It releases over 8 hours which dramatically reduces flushing, peeling and post-inflammatory pigmentation common with conventional retinols.' },
    { q: 'Can I use the Vitamin C serum and retinol together?', a: 'Yes — but apply Vitamin C in the AM (it pairs beautifully with sunscreen) and retinol at PM. Stacking both at the same time can over-exfoliate sensitive skin.' },
    { q: 'Are the products dermatologically tested?', a: 'Every formula passes a 3-stage review with board-certified dermatologists, plus independent lab testing for safety, efficacy and shelf stability under Indian climate conditions.' },
    { q: 'What if it doesn\'t work for me?', a: 'We offer a 30-day no-questions-asked money-back guarantee. If you don\'t see results, message us on WhatsApp and we\'ll process a full refund.' },
    { q: 'How is shipping & delivery?', a: 'Free shipping on orders over ₹499. Most metros receive their order within 2–3 business days. We also offer Cash on Delivery and 24-hour dispatch.' },
  ];
  const faqs = (Array.isArray(customFaqs) && customFaqs.length > 0) ? customFaqs : defaults;
  return (
    <section className="bg-white py-8 sm:py-12" data-testid="anti-aging-faq">
      <div className="max-w-3xl mx-auto px-3 sm:px-6">
        <div className="text-center mb-6 sm:mb-8">
          <p className="text-[10px] sm:text-[11px] font-bold tracking-[0.4em] uppercase mb-1.5" style={{ color: accent }}>{eyebrow || 'Frequently asked'}</p>
          <h2 className="font-heading text-xl sm:text-2xl lg:text-3xl font-black text-stone-900 leading-tight">
            {title ? (
              <>{title.split(' ').slice(0, -1).join(' ')} <span className="italic" style={{ color: accent }}>{title.split(' ').slice(-1)[0]}</span></>
            ) : (
              <>Got <span className="italic" style={{ color: accent }}>questions?</span></>
            )}
          </h2>
        </div>
        <div className="space-y-3">
          {faqs.map((f, i) => <FaqItem key={f.q} q={f.q} a={f.a} defaultOpen={i === 0} accent={accent} />)}
        </div>
      </div>
    </section>
  );
}
