-- ============================================================================
-- AgriScan AI: Indian Agricultural Treatment Knowledge Base & Regional Profile
-- Idempotent PostgreSQL Migration with Strict Row-Level Security (RLS)
-- Preserves existing public.predictions table and its existing RLS policies.
-- Run this in Supabase Dashboard -> SQL Editor.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ----------------------------------------------------------------------------
-- 1. User Profiles (Regional State/District + Language + Reviewer Role)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.user_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES auth.users(id) ON DELETE CASCADE,
    state TEXT NOT NULL DEFAULT 'Tamil Nadu',
    district TEXT NOT NULL DEFAULT 'Coimbatore',
    preferred_language TEXT NOT NULL DEFAULT 'en' CHECK (preferred_language IN ('en', 'ta')),
    role TEXT NOT NULL DEFAULT 'farmer' CHECK (role IN ('farmer', 'reviewer', 'admin')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_profiles_user_id ON public.user_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_user_profiles_state_district ON public.user_profiles(state, district);

-- Prevent non-admin API users from escalating their own role via UPDATE/INSERT
-- (Allows Supabase Dashboard SQL Editor postgres/supabase_admin maintenance)
CREATE OR REPLACE FUNCTION public.prevent_role_escalation()
RETURNS TRIGGER AS $$
BEGIN
    IF current_user IN ('postgres', 'supabase_admin') OR auth.role() = 'service_role' THEN
        NEW.updated_at := NOW();
        RETURN NEW;
    END IF;

    IF TG_OP = 'INSERT' THEN
        NEW.role := 'farmer';
    ELSIF TG_OP = 'UPDATE' AND NEW.role IS DISTINCT FROM OLD.role THEN
        IF NOT EXISTS (
            SELECT 1 FROM public.user_profiles up
            WHERE up.user_id = auth.uid() AND up.role = 'admin'
        ) THEN
            RAISE EXCEPTION 'Only an authorized administrator can change user roles.';
        END IF;
    END IF;
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS trg_user_profiles_role_guard ON public.user_profiles;
CREATE TRIGGER trg_user_profiles_role_guard
BEFORE INSERT OR UPDATE ON public.user_profiles
FOR EACH ROW EXECUTE FUNCTION public.prevent_role_escalation();

ALTER TABLE public.user_profiles ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users can read own profile" ON public.user_profiles;
CREATE POLICY "Users can read own profile"
ON public.user_profiles FOR SELECT
USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can insert own profile" ON public.user_profiles;
CREATE POLICY "Users can insert own profile"
ON public.user_profiles FOR INSERT
WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can update own profile" ON public.user_profiles;
CREATE POLICY "Users can update own profile"
ON public.user_profiles FOR UPDATE
USING (auth.uid() = user_id)
WITH CHECK (auth.uid() = user_id);

-- Helper check for administrator access
CREATE OR REPLACE FUNCTION public.is_kb_admin()
RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS (
        SELECT 1 FROM public.user_profiles
        WHERE user_id = auth.uid() AND role = 'admin'
    );
END;
$$ LANGUAGE plpgsql STABLE SECURITY DEFINER;

-- ----------------------------------------------------------------------------
-- 2. Official Treatment Sources (Transparency & Version Tracking)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.treatment_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_code TEXT NOT NULL UNIQUE,
    source_organization TEXT NOT NULL,
    document_title TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK (
        source_type IN (
            'cibrc_registration',
            'state_agricultural_university',
            'icar_research',
            'icar_nriipm_ipm',
            'kvk_advisory',
            'bharat_gap',
            'ipms_portal'
        )
    ),
    source_version TEXT NOT NULL DEFAULT '1.0',
    publication_date DATE,
    verification_date DATE NOT NULL DEFAULT CURRENT_DATE,
    expiry_or_review_due_date DATE,
    is_historical_research BOOLEAN NOT NULL DEFAULT FALSE,
    review_status TEXT NOT NULL DEFAULT 'draft' CHECK (
        review_status IN ('draft', 'approved', 'outdated', 'rejected')
    ),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_treatment_sources_status ON public.treatment_sources(review_status, source_type);

ALTER TABLE public.treatment_sources ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Public read approved treatment sources" ON public.treatment_sources;
CREATE POLICY "Public read approved treatment sources"
ON public.treatment_sources FOR SELECT
USING (review_status = 'approved' OR public.is_kb_admin());

DROP POLICY IF EXISTS "Admin manage treatment sources" ON public.treatment_sources;
CREATE POLICY "Admin manage treatment sources"
ON public.treatment_sources FOR ALL
USING (public.is_kb_admin())
WITH CHECK (public.is_kb_admin());

-- ----------------------------------------------------------------------------
-- 3. Disease Treatment Knowledge Base (Regional + EN/TA Support)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.disease_treatment_knowledge (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raw_class_label TEXT NOT NULL,
    crop_name TEXT NOT NULL,
    disease_name TEXT NOT NULL,
    scientific_name TEXT,
    disease_category TEXT NOT NULL CHECK (
        disease_category IN (
            'healthy',
            'fungal',
            'oomycete',
            'bacterial',
            'viral',
            'mite_pest',
            'insect_pest_damage',
            'nutritional_deficiency',
            'foliar_lesion_condition',
            'abiotic_chemical_injury',
            'physiological_condition',
            'variegation_condition',
            'other'
        )
    ),
    is_viral BOOLEAN NOT NULL DEFAULT FALSE,
    state TEXT NOT NULL DEFAULT 'National',
    district TEXT NOT NULL DEFAULT 'All Districts',
    region_scope TEXT NOT NULL DEFAULT 'state' CHECK (region_scope IN ('district', 'state', 'national')),
    symptoms JSONB NOT NULL DEFAULT '[]'::jsonb,
    symptoms_ta JSONB NOT NULL DEFAULT '[]'::jsonb,
    causes TEXT NOT NULL,
    causes_ta TEXT,
    spread_method TEXT,
    spread_method_ta TEXT,
    environmental_conditions TEXT,
    environmental_conditions_ta TEXT,
    immediate_management JSONB NOT NULL DEFAULT '[]'::jsonb,
    immediate_management_ta JSONB NOT NULL DEFAULT '[]'::jsonb,
    cultural_control JSONB NOT NULL DEFAULT '[]'::jsonb,
    cultural_control_ta JSONB NOT NULL DEFAULT '[]'::jsonb,
    mechanical_control JSONB NOT NULL DEFAULT '[]'::jsonb,
    mechanical_control_ta JSONB NOT NULL DEFAULT '[]'::jsonb,
    biological_control JSONB NOT NULL DEFAULT '[]'::jsonb,
    biological_control_ta JSONB NOT NULL DEFAULT '[]'::jsonb,
    chemical_management_note TEXT,
    chemical_management_note_ta TEXT,
    prevention JSONB NOT NULL DEFAULT '[]'::jsonb,
    prevention_ta JSONB NOT NULL DEFAULT '[]'::jsonb,
    recovery_guidance JSONB NOT NULL DEFAULT '[]'::jsonb,
    recovery_guidance_ta JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_id UUID NOT NULL REFERENCES public.treatment_sources(id) ON DELETE RESTRICT,
    publication_date DATE,
    verification_date DATE NOT NULL DEFAULT CURRENT_DATE,
    review_status TEXT NOT NULL DEFAULT 'draft' CHECK (
        review_status IN ('draft', 'approved', 'outdated', 'rejected')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_knowledge_class_region UNIQUE (raw_class_label, state, district)
);

CREATE INDEX IF NOT EXISTS idx_knowledge_crop_disease ON public.disease_treatment_knowledge(crop_name, disease_name);
CREATE INDEX IF NOT EXISTS idx_knowledge_region_status ON public.disease_treatment_knowledge(state, district, review_status);
CREATE INDEX IF NOT EXISTS idx_knowledge_raw_label ON public.disease_treatment_knowledge(raw_class_label);

ALTER TABLE public.disease_treatment_knowledge ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users read only approved knowledge records" ON public.disease_treatment_knowledge;
CREATE POLICY "Users read only approved knowledge records"
ON public.disease_treatment_knowledge FOR SELECT
USING (review_status = 'approved' OR public.is_kb_admin());

DROP POLICY IF EXISTS "Admin modify knowledge records" ON public.disease_treatment_knowledge;
CREATE POLICY "Admin modify knowledge records"
ON public.disease_treatment_knowledge FOR ALL
USING (public.is_kb_admin())
WITH CHECK (public.is_kb_admin());

-- ----------------------------------------------------------------------------
-- 4. CIBRC Pesticide Label Claims (Strict Safety Verification)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.pesticide_label_claims (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    active_ingredient TEXT NOT NULL,
    formulation TEXT NOT NULL,
    product_category TEXT NOT NULL CHECK (
        product_category IN ('fungicide', 'bio_fungicide', 'insecticide_miticide', 'vector_insecticide', 'bactericide')
    ),
    registered_crop TEXT NOT NULL,
    target_pest_or_disease TEXT NOT NULL,
    mapped_raw_class_labels JSONB NOT NULL DEFAULT '[]'::jsonb,
    is_vector_control_only BOOLEAN NOT NULL DEFAULT FALSE,
    approved_application_method TEXT NOT NULL,
    approved_dose TEXT NOT NULL,
    water_dilution_volume TEXT,
    application_timing TEXT NOT NULL,
    max_application_frequency TEXT,
    pre_harvest_interval_days TEXT NOT NULL,
    safety_precautions JSONB NOT NULL DEFAULT '[]'::jsonb,
    applicable_states JSONB NOT NULL DEFAULT '["All India"]'::jsonb,
    source_id UUID NOT NULL REFERENCES public.treatment_sources(id) ON DELETE RESTRICT,
    is_current_cibrc_label BOOLEAN NOT NULL DEFAULT FALSE,
    verification_date DATE NOT NULL DEFAULT CURRENT_DATE,
    expiry_or_review_due_date DATE,
    review_status TEXT NOT NULL DEFAULT 'draft' CHECK (
        review_status IN ('draft', 'approved', 'outdated', 'rejected')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_pesticide_crop_target ON public.pesticide_label_claims(registered_crop, target_pest_or_disease);
CREATE INDEX IF NOT EXISTS idx_pesticide_status_current ON public.pesticide_label_claims(review_status, is_current_cibrc_label);

ALTER TABLE public.pesticide_label_claims ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users read only approved current pesticide labels" ON public.pesticide_label_claims;
CREATE POLICY "Users read only approved current pesticide labels"
ON public.pesticide_label_claims FOR SELECT
USING (
    (review_status = 'approved' AND is_current_cibrc_label = TRUE)
    OR public.is_kb_admin()
);

DROP POLICY IF EXISTS "Admin modify pesticide labels" ON public.pesticide_label_claims;
CREATE POLICY "Admin modify pesticide labels"
ON public.pesticide_label_claims FOR ALL
USING (public.is_kb_admin())
WITH CHECK (public.is_kb_admin());

-- ----------------------------------------------------------------------------
-- 5. Treatment Verification Audit Log
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.treatment_verification_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type TEXT NOT NULL CHECK (entity_type IN ('knowledge', 'pesticide_label', 'source')),
    knowledge_id UUID REFERENCES public.disease_treatment_knowledge(id) ON DELETE SET NULL,
    pesticide_claim_id UUID REFERENCES public.pesticide_label_claims(id) ON DELETE SET NULL,
    source_id UUID REFERENCES public.treatment_sources(id) ON DELETE SET NULL,
    reviewer_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    reviewer_name TEXT NOT NULL,
    previous_status TEXT,
    verification_status TEXT NOT NULL CHECK (verification_status IN ('draft', 'approved', 'outdated', 'rejected')),
    verification_notes TEXT NOT NULL,
    reviewed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_verification_log_entity ON public.treatment_verification_log(entity_type, reviewed_at DESC);

ALTER TABLE public.treatment_verification_log ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Admin read verification log" ON public.treatment_verification_log;
CREATE POLICY "Admin read verification log"
ON public.treatment_verification_log FOR SELECT
USING (public.is_kb_admin());

DROP POLICY IF EXISTS "Admin insert verification log" ON public.treatment_verification_log;
CREATE POLICY "Admin insert verification log"
ON public.treatment_verification_log FOR INSERT
WITH CHECK (public.is_kb_admin());
