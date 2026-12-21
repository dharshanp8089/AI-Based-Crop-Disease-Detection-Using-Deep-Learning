# Indian State and District Agricultural Location Feature

**Modules:**
- Location Dataset: [india_states_districts.json](file:///d:/COLLEGE/Project/AI%20PLANT/utils/data/india_states_districts.json)
- Location & Profile Helper: [location.py](file:///d:/COLLEGE/Project/AI%20PLANT/utils/location.py)
- Recommendation Engine: [recommendations.py](file:///d:/COLLEGE/Project/AI%20PLANT/utils/recommendations.py)
- Supabase Schema Migration: [001_indian_knowledge_base.sql](file:///d:/COLLEGE/Project/AI%20PLANT/supabase/migrations/001_indian_knowledge_base.sql)

---

## 1. How State and District Selection Works

1. **All 28 Indian States + 8 Union Territories (`36` total):** Stored cleanly in [india_states_districts.json](file:///d:/COLLEGE/Project/AI%20PLANT/utils/data/india_states_districts.json) with district lists (all 38 districts for Tamil Nadu plus representative agricultural districts across every state and UT) and regional State Agricultural University mappings.
2. **Dynamic District Updates:** When the farmer selects a state/UT in the sidebar (`📍 Agricultural Location -> Select State`), `get_districts_for_state(chosen_state)` dynamically updates `Select District`.
3. **Validation:** `save_user_location_profile()` rejects unknown states or districts belonging to another state (`ValueError`).
4. **Supabase Profile Persistence + Session Fallback:**
   - When signed into Supabase Auth, clicking **Save Location** upserts `(user_id, state, district, preferred_language)` into `public.user_profiles` using the user's JWT (`auth.uid() = user_id` RLS policy). Upon subsequent logins, `load_user_location_profile()` restores the user's saved region automatically.
   - When unauthenticated or before `001_indian_knowledge_base.sql` is executed in Supabase SQL Editor, the selection saves cleanly in Streamlit session state without breaking scans.

---

## 2. How Regional Agricultural Recommendations Are Selected

1. **Tamil Nadu (`state = "Tamil Nadu"`):** Prioritizes verified **Tamil Nadu Agricultural University (TNAU)** IPM practices combined with national **CIBRC** statutory pesticide/bio-fungicide labels and KVK escalation notes.
2. **All Other 27 States & 8 UTs:** Instead of assuming Tamil Nadu guidance applies nationwide, `_select_regional_record()` in [recommendations.py](file:///d:/COLLEGE/Project/AI%20PLANT/utils/recommendations.py) transparently routes to **National Verified Guidance (ICAR / ICAR-NRIIPM / CIBRC)** and informs the farmer via `Your Agricultural Region` and `Primary University / Local KVK` references.
3. **Zero Fabrication Guarantee:** District-specific treatments are never invented; where district rows do not yet exist in the database, state-level or national-level verified guidance is clearly labeled as such.
