# Treatment Knowledge Base & Regional Database Schema

**Target Database:** Supabase PostgreSQL (`public` schema)  
**Migration Script:** [001_indian_knowledge_base.sql](file:///d:/COLLEGE/Project/AI%20PLANT/supabase/migrations/001_indian_knowledge_base.sql)

---

## 1. Preserved Existing Tables

### `public.predictions` (Verified Live — Preserved Untouched)
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | `uuid` | Primary Key |
| `user_id` | `uuid` | Authenticated user UUID (`auth.users.id`) enforced by RLS |
| `image_name` | `text` | Uploaded filename |
| `plant_name` | `text` | Identified crop (`Tomato`) |
| `disease_name` | `text` | Predicted condition display name |
| `confidence` | `double precision` | Model softmax confidence `[0.0, 1.0]` |
| `created_at` | `timestamptz` | Scan timestamp |

---

## 2. New Tables Added for Indian Knowledge Base & Regions

```
auth.users ──1:1──> user_profiles (state, district, preferred_language, role)
   │
   └─(admin)──> treatment_verification_log (audit trail)
                      ▲
                      │
treatment_sources ──┬─┴─> disease_treatment_knowledge (EN/TA + state/district)
                    └───> pesticide_label_claims (CIBRC active ingredient, dose, PHI)
```

### Table Summary
1. **`public.user_profiles`**: Stores each farmer's Indian `state`, `district`, `preferred_language` (`'en'` | `'ta'`), and `role` (`'farmer'` | `'reviewer'` | `'admin'`). Includes a `BEFORE INSERT OR UPDATE` trigger preventing role self-escalation.
2. **`public.treatment_sources`**: Stores official documents (`source_code`, `source_organization`, `document_title`, `source_url`, `source_type`, `source_version`, `publication_date`, `verification_date`, `expiry_or_review_due_date`, `is_historical_research`, `review_status`). Clearly separates historical agricultural bulletins from current CIBRC statutory label PDFs.
3. **`public.disease_treatment_knowledge`**: Stores regionalized & bilingual (`symptoms` / `symptoms_ta`, `cultural_control` / `cultural_control_ta`, `biological_control` / `biological_control_ta`, `prevention` / `prevention_ta`, `recovery_guidance` / `recovery_guidance_ta`, etc.), linked via `source_id` FK and guarded by `review_status = 'approved'`.
4. **`public.pesticide_label_claims`**: Stores CIBRC label claims (`active_ingredient`, `formulation`, `registered_crop`, `target_pest_or_disease`, `approved_application_method`, `approved_dose`, `water_dilution_volume`, `application_timing`, `max_application_frequency`, `pre_harvest_interval_days`, `safety_precautions`, `is_current_cibrc_label`, `review_status`, `expiry_or_review_due_date`).
5. **`public.treatment_verification_log`**: Immutable human-review audit log capturing `previous_status -> verification_status`, reviewer identity, notes, and timestamp.

---

## 3. Row-Level Security (RLS) Design

- **Read Access (`SELECT`):** Users can read only `review_status = 'approved'` records in `disease_treatment_knowledge` and `treatment_sources`, and only `review_status = 'approved' AND is_current_cibrc_label = TRUE` records in `pesticide_label_claims`.
- **Write Access (`INSERT` / `UPDATE` / `DELETE`):** Strictly restricted to authorized admins (`public.is_kb_admin()` checks `user_profiles.role = 'admin'`). Ordinary farmer accounts cannot create, approve, or modify treatment or pesticide records.
- **Profile Access:** Users can only `SELECT`, `INSERT`, and `UPDATE` their own `user_profiles` row (`auth.uid() = user_id`), and `prevent_role_escalation()` blocks unauthorized promotion to `admin`.

---

## 4. Applying the Migration in Supabase

1. Open your Supabase Dashboard → **SQL Editor**.
2. Paste the contents of [001_indian_knowledge_base.sql](file:///d:/COLLEGE/Project/AI%20PLANT/supabase/migrations/001_indian_knowledge_base.sql) and run it.
3. Verify the tables appear under **Table Editor** with RLS enabled.
4. Until this SQL migration is executed in your Supabase project, AgriScan AI transparently uses the verified local JSON store (`data/knowledge/indian_agricultural_kb.json`) for read-only knowledge retrieval while keeping Supabase `public.predictions` intact.
