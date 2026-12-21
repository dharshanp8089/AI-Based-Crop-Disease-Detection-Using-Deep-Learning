"""
Production AgriTech SaaS design system and reusable UI components for AgriScan AI.

Visual System:
    - Primary: Deep Botanical Green (#14532D / #0F3D22)
    - Accent: Fresh Leaf Emerald (#22C55E / #16A34A)
    - Canvas: Soft Botanical Off-White (#F6F9F6)
    - Surface Cards: Crisp White (#FFFFFF) with hairline borders (#E2EBE4) & soft elevation
    - Typography: Plus Jakarta Sans with tabular numerals for clinical confidence & counts
"""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from utils.translations import get_text

# Clean inline Lucide-style SVG icons (stroke=currentColor for crisp scaling)
_SVG_ICONS: dict[str, str] = {
    "leaf": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/></svg>',
    "scan": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><circle cx="12" cy="12" r="3"/></svg>',
    "layers": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
    "shield": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>',
    "activity": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>',
    "alert": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    "upload": '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>',
    "pin": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>',
    "clock": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "check": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
}

CROP_DISPLAY_META: dict[str, dict[str, str]] = {
    "Tomato": {
        "tag": "Vegetable",
        "subtitle": "Solanum lycopersicum",
        "highlight": "Early & Late Blight, Bacterial Spot, Mold, Mites & Viral",
        "accent": "#DC2626",
        "tint": "#FEF2F2",
    },
    "Potato": {
        "tag": "Tuber Crop",
        "subtitle": "Solanum tuberosum",
        "highlight": "Early Blight, Late Blight & Healthy Foliage",
        "accent": "#D97706",
        "tint": "#FFFBEB",
    },
    "Chilli": {
        "tag": "Hot Spice",
        "subtitle": "Capsicum annuum",
        "highlight": "Curl Virus, Bacterial Spot, Cercospora & Deficiency",
        "accent": "#E11D48",
        "tint": "#FFF1F2",
    },
    "Rice": {
        "tag": "Cereal Crop",
        "subtitle": "Oryza sativa",
        "highlight": "Bacterial Leaf Blight, Brown Spot, Tungro & Healthy",
        "accent": "#059669",
        "tint": "#ECFDF5",
    },
    "Cotton": {
        "tag": "Fibre Crop",
        "subtitle": "Gossypium spp.",
        "highlight": "Bacterial Blight, Curl Virus, Jassids & Abiotic",
        "accent": "#0284C7",
        "tint": "#F0F9FF",
    },
}

AGRISCAN_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    :root {
        --agri-primary: #14532D;
        --agri-primary-deep: #0D3B20;
        --agri-secondary: #22C55E;
        --agri-bg: #F6F9F6;
        --agri-surface: #FFFFFF;
        --agri-border: #E2EBE4;
        --agri-text: #0F172A;
        --agri-muted: #475569;
    }

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        font-feature-settings: "cv02", "cv03", "cv04", "cv11";
    }

    .stApp {
        background-color: var(--agri-bg);
        background-image: radial-gradient(circle at 92% 4%, rgba(34, 197, 94, 0.08) 0%, transparent 42%);
        color: var(--agri-text);
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
        height: 2.2rem;
    }
    [data-testid="stAppDeployButton"],
    footer {
        display: none !important;
    }

    .block-container {
        padding-top: 1.05rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 1300px;
    }

    /* ---------------- Sidebar Navigation ---------------- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0B351D 0%, #14532D 100%) !important;
        border-right: 1px solid #166534;
    }
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] div {
        color: #ECFDF5;
    }
    section[data-testid="stSidebar"] hr {
        border-color: rgba(255, 255, 255, 0.14) !important;
        margin: 0.85rem 0 !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 0.3rem;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        background-color: transparent;
        border-radius: 10px;
        padding: 0.62rem 0.9rem !important;
        margin: 0 !important;
        width: 100%;
        cursor: pointer;
        border: 1px solid transparent;
        transition: background-color 0.15s ease, transform 0.12s ease;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background-color: rgba(255, 255, 255, 0.10);
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child {
        display: none !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label p {
        color: #D1FAE5 !important;
        font-weight: 500 !important;
        font-size: 0.92rem !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
        background-color: #22C55E !important;
        box-shadow: 0 6px 16px rgba(5, 46, 22, 0.35);
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
        color: #052E16 !important;
        font-weight: 700 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        background-color: rgba(255, 255, 255, 0.97) !important;
        color: #0F172A !important;
        border-radius: 9px !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] span {
        color: #0F172A !important;
    }
    section[data-testid="stSidebar"] [data-testid="stExpander"] {
        background-color: rgba(255, 255, 255, 0.06) !important;
        border: 1px solid rgba(255, 255, 255, 0.16) !important;
    }
    section[data-testid="stSidebar"] [data-testid="stExpander"] summary p {
        color: #ECFDF5 !important;
    }

    .sb-brand {
        display: flex;
        align-items: center;
        gap: 0.78rem;
        padding: 0.1rem 0 0.8rem 0;
    }
    .sb-logo {
        width: 42px;
        height: 42px;
        border-radius: 12px;
        background: linear-gradient(135deg, #4ADE80 0%, #22C55E 100%);
        color: #052E16 !important;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 12px rgba(34, 197, 94, 0.35);
        flex-shrink: 0;
    }
    .sb-title {
        font-size: 1.08rem;
        font-weight: 800;
        color: #FFFFFF !important;
        margin: 0;
        line-height: 1.15;
        letter-spacing: -0.01em;
    }
    .sb-sub {
        font-size: 0.71rem;
        color: #A7F3D0 !important;
        margin: 0.1rem 0 0 0;
    }

    /* ---------------- Top Status Bar ---------------- */
    .topbar {
        background-color: #FFFFFF;
        border: 1px solid var(--agri-border);
        border-radius: 14px;
        padding: 0.68rem 1.15rem;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.65rem;
        margin-bottom: 1.3rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    }
    .topbar-left {
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }
    .topbar-brand-pill {
        background-color: #14532D;
        color: #FFFFFF !important;
        border-radius: 999px;
        padding: 0.28rem 0.8rem;
        font-size: 0.76rem;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
    }
    .topbar-right {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.5rem;
    }
    .topbar-badge {
        background-color: #F8FAF7;
        color: #1E293B !important;
        border: 1px solid #DCE7DE;
        border-radius: 999px;
        padding: 0.26rem 0.72rem;
        font-size: 0.76rem;
        font-weight: 600;
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
    }
    .status-dot-on {
        width: 8px;
        height: 8px;
        border-radius: 999px;
        background-color: #22C55E;
        display: inline-block;
    }
    .status-dot-off {
        width: 8px;
        height: 8px;
        border-radius: 999px;
        background-color: #F59E0B;
        display: inline-block;
    }
    .user-avatar-chip {
        background-color: #ECFDF5;
        color: #14532D !important;
        border: 1px solid #BBF7D0;
        border-radius: 999px;
        padding: 0.2rem 0.72rem 0.2rem 0.28rem;
        font-size: 0.77rem;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        gap: 0.42rem;
    }
    .avatar-circle {
        width: 22px;
        height: 22px;
        border-radius: 999px;
        background-color: #14532D;
        color: #FFFFFF !important;
        font-size: 0.68rem;
        font-weight: 800;
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }

    /* ---------------- Page Headings & Hero Banner ---------------- */
    .page-hero-title {
        font-size: 1.85rem;
        font-weight: 800;
        color: #0F3D22 !important;
        margin-bottom: 0.2rem;
        letter-spacing: -0.025em;
    }
    .page-hero-subtitle {
        font-size: 0.95rem;
        color: var(--agri-muted) !important;
        margin: 0 0 1.25rem 0;
        line-height: 1.5;
    }
    .dash-hero {
        background: linear-gradient(125deg, #0E3A20 0%, #14532D 55%, #166534 100%);
        border: 1px solid #15803D;
        border-radius: 18px;
        padding: 1.55rem 1.75rem;
        color: #FFFFFF !important;
        box-shadow: 0 14px 32px rgba(20, 83, 45, 0.16);
        margin-bottom: 1.2rem;
    }
    .dash-hero-kicker {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        background-color: rgba(34, 197, 94, 0.18);
        border: 1px solid rgba(134, 239, 172, 0.35);
        color: #BBF7D0 !important;
        border-radius: 999px;
        padding: 0.2rem 0.7rem;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.65rem;
    }
    .dash-hero-title {
        font-size: 1.65rem;
        font-weight: 800;
        color: #FFFFFF !important;
        margin: 0 0 0.35rem 0;
        letter-spacing: -0.02em;
    }
    .dash-hero-sub {
        font-size: 0.92rem;
        color: #DCFCE7 !important;
        max-width: 700px;
        margin: 0;
        line-height: 1.5;
    }

    /* ---------------- Surface & Stat Cards ---------------- */
    .agri-card {
        background-color: #FFFFFF;
        border: 1px solid var(--agri-border);
        border-radius: 16px;
        padding: 1.25rem 1.4rem;
        box-shadow: 0 2px 12px rgba(15, 23, 42, 0.04);
        margin-bottom: 0.9rem;
    }
    .agri-stat-card {
        background-color: #FFFFFF;
        border: 1px solid var(--agri-border);
        border-radius: 15px;
        padding: 1.05rem 1.15rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 0.7rem;
    }
    .agri-stat-label {
        font-size: 0.73rem;
        font-weight: 700;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .agri-stat-value {
        font-size: 1.55rem;
        font-weight: 800;
        color: #0F3D22;
        margin-top: 0.18rem;
        font-variant-numeric: tabular-nums;
        line-height: 1.15;
    }
    .agri-stat-note {
        font-size: 0.76rem;
        color: #64748B;
        margin-top: 0.25rem;
    }
    .icon-badge {
        width: 38px;
        height: 38px;
        border-radius: 11px;
        background-color: #ECFDF5;
        color: #14532D;
        border: 1px solid #D1FAE5;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    /* ---------------- Interactive 5-Crop Cards ---------------- */
    .crop-card {
        background-color: #FFFFFF;
        border: 1px solid var(--agri-border);
        border-radius: 15px;
        padding: 1rem 1rem 0.92rem 1rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
        margin-bottom: 0.45rem;
        min-height: 138px;
    }
    .crop-card-selected {
        background: linear-gradient(180deg, #F0FDF4 0%, #FFFFFF 100%);
        border: 2px solid #14532D;
        border-radius: 15px;
        padding: 0.94rem 0.94rem 0.86rem 0.94rem;
        box-shadow: 0 8px 20px rgba(20, 83, 45, 0.12);
        margin-bottom: 0.45rem;
        min-height: 138px;
    }
    .crop-card-title {
        font-size: 1.04rem;
        font-weight: 800;
        color: #0F172A;
        margin: 0.45rem 0 0.08rem 0;
    }
    .crop-card-sci {
        font-size: 0.74rem;
        font-style: italic;
        color: #64748B;
        margin-bottom: 0.35rem;
    }
    .crop-pill {
        display: inline-block;
        background-color: #DCFCE7;
        color: #14532D;
        border-radius: 999px;
        padding: 0.16rem 0.56rem;
        font-size: 0.71rem;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
    }

    /* ---------------- Split-Screen Auth Experience ---------------- */
    .auth-hero-panel {
        background: linear-gradient(145deg, #0A2E19 0%, #14532D 58%, #166534 100%);
        border: 1px solid #15803D;
        border-radius: 20px;
        padding: 2rem 1.85rem;
        color: #FFFFFF !important;
        box-shadow: 0 20px 44px rgba(10, 46, 25, 0.18);
    }
    .auth-feature-item {
        background-color: rgba(255, 255, 255, 0.08);
        border: 1px solid rgba(187, 247, 208, 0.18);
        border-radius: 12px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.65rem;
        display: flex;
        align-items: flex-start;
        gap: 0.75rem;
    }
    .auth-feature-icon {
        width: 32px;
        height: 32px;
        border-radius: 9px;
        background-color: rgba(34, 197, 94, 0.22);
        color: #86EFAC;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .auth-shell {
        background-color: #FFFFFF;
        border: 1px solid var(--agri-border);
        border-radius: 20px;
        padding: 1.75rem 1.85rem;
        box-shadow: 0 18px 40px rgba(15, 23, 42, 0.06);
        margin-bottom: 1rem;
    }
    .auth-brand-row {
        display: flex;
        align-items: center;
        gap: 0.78rem;
        margin-bottom: 0.9rem;
    }
    .auth-logo-mark {
        width: 44px;
        height: 44px;
        border-radius: 12px;
        background: linear-gradient(135deg, #14532D 0%, #22C55E 100%);
        color: #FFFFFF !important;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 6px 14px rgba(20, 83, 45, 0.22);
    }
    .pw-check-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.55rem;
        margin: 0.35rem 0 0.75rem 0;
    }
    .pw-chip-ok {
        background-color: #DCFCE7;
        color: #14532D;
        border: 1px solid #86EFAC;
        border-radius: 999px;
        padding: 0.18rem 0.65rem;
        font-size: 0.73rem;
        font-weight: 600;
    }
    .pw-chip-pending {
        background-color: #F8FAFC;
        color: #64748B;
        border: 1px solid #E2E8F0;
        border-radius: 999px;
        padding: 0.18rem 0.65rem;
        font-size: 0.73rem;
        font-weight: 500;
    }

    /* ---------------- Scanner Dropzone & Result Workspace ---------------- */
    .mint-dropzone {
        background-color: #FFFFFF;
        border: 1px solid var(--agri-border);
        border-radius: 16px;
        padding: 0.95rem;
        text-align: center;
        margin-bottom: 0.85rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    }
    .mint-dropzone-empty {
        background: linear-gradient(180deg, #F0FDF4 0%, #F8FAF7 100%);
        border: 2px dashed #86EFAC;
        border-radius: 16px;
        padding: 2.35rem 1.35rem;
        text-align: center;
        margin-bottom: 0.85rem;
    }
    .mint-dropzone-title {
        font-size: 1rem;
        font-weight: 700;
        color: #14532D !important;
        margin: 0.55rem 0 0.2rem 0;
    }
    .mint-dropzone-sub {
        font-size: 0.84rem;
        color: var(--agri-muted) !important;
        margin: 0;
    }

    .dark-result-card {
        background: linear-gradient(145deg, #0D3B20 0%, #14532D 100%);
        border: 1px solid #166534;
        border-radius: 16px;
        padding: 1.4rem 1.5rem;
        color: #F8FAF7 !important;
        box-shadow: 0 12px 28px rgba(13, 59, 32, 0.16);
        margin-bottom: 0.9rem;
    }
    .dark-result-card h2,
    .dark-result-card h3,
    .dark-result-card h4,
    .dark-result-card p,
    .dark-result-card span,
    .dark-result-card div {
        color: #F8FAF7;
    }
    .dark-sub {
        color: #BBF7D0 !important;
        font-size: 0.85rem;
    }
    .dark-inner-box {
        background-color: rgba(255, 255, 255, 0.08);
        border: 1px solid rgba(187, 247, 208, 0.22);
        border-radius: 12px;
        padding: 0.95rem 1.1rem;
        margin-top: 0.95rem;
    }
    .step-list-card {
        background-color: #FFFFFF;
        border: 1px solid var(--agri-border);
        border-radius: 14px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.85rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    }
    .dark-step-row {
        background-color: #F8FAF7;
        border: 1px solid #E5ECE7;
        border-radius: 10px;
        padding: 0.72rem 0.92rem;
        margin-bottom: 0.5rem;
        display: flex;
        align-items: flex-start;
        gap: 0.72rem;
    }
    .dark-step-row:last-child {
        margin-bottom: 0;
    }
    .dark-step-num {
        width: 24px;
        height: 24px;
        border-radius: 999px;
        background-color: #14532D;
        color: #FFFFFF !important;
        font-size: 0.75rem;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        margin-top: 1px;
    }
    .dark-step-text {
        color: #1E293B !important;
        font-size: 0.89rem;
        line-height: 1.5;
    }
    .badge-healthy {
        display: inline-block;
        background-color: #22C55E;
        color: #052E16 !important;
        border-radius: 999px;
        padding: 0.24rem 0.76rem;
        font-size: 0.76rem;
        font-weight: 700;
    }
    .badge-moderate {
        display: inline-block;
        background-color: #FEF3C7;
        color: #92400E !important;
        border: 1px solid #F59E0B;
        border-radius: 999px;
        padding: 0.24rem 0.76rem;
        font-size: 0.76rem;
        font-weight: 700;
    }
    .conf-track {
        width: 100%;
        height: 9px;
        background-color: rgba(255, 255, 255, 0.20);
        border-radius: 999px;
        overflow: hidden;
        margin-top: 0.38rem;
    }
    .conf-fill {
        height: 100%;
        background: linear-gradient(90deg, #4ADE80, #22C55E);
        border-radius: 999px;
    }

    /* ---------------- Polish Native Streamlit Controls ---------------- */
    .stButton > button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        transition: all 0.15s ease !important;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #14532D 0%, #166534 100%) !important;
        border: 1px solid #14532D !important;
        color: #FFFFFF !important;
        box-shadow: 0 4px 12px rgba(20, 83, 45, 0.18) !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #166534 0%, #15803D 100%) !important;
        transform: translateY(-1px);
    }
    .stButton > button[kind="secondary"] {
        background-color: #FFFFFF !important;
        border: 1px solid #D5E0D7 !important;
        color: #14532D !important;
    }
    .stButton > button[kind="secondary"]:hover {
        border-color: #22C55E !important;
        background-color: #F0FDF4 !important;
    }

    [data-baseweb="tab-list"] {
        background-color: #EEF4EE;
        padding: 0.28rem;
        border-radius: 12px;
        gap: 0.25rem;
    }
    [data-baseweb="tab"] {
        border-radius: 9px !important;
        padding: 0.45rem 0.85rem !important;
        font-weight: 600 !important;
        color: #475569 !important;
    }
    [data-baseweb="tab"][aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: #14532D !important;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
    }
    [data-baseweb="tab-highlight"] {
        display: none !important;
    }

    [data-testid="stExpander"] {
        background-color: #FFFFFF !important;
        border: 1px solid var(--agri-border) !important;
        border-radius: 12px !important;
        box-shadow: 0 1px 6px rgba(15, 23, 42, 0.03);
    }
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] p,
    [data-testid="stExpander"] li {
        color: #1E293B !important;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1px solid var(--agri-border) !important;
        border-radius: 18px !important;
        box-shadow: 0 12px 32px rgba(15, 23, 42, 0.05) !important;
        padding: 0.45rem 0.65rem !important;
    }
    section[data-testid="stMain"] h1,
    section[data-testid="stMain"] h2,
    section[data-testid="stMain"] h3,
    section[data-testid="stMain"] h4,
    section[data-testid="stMain"] [data-testid="stWidgetLabel"] p,
    section[data-testid="stMain"] [data-testid="stCheckbox"] label p {
        color: #0F172A !important;
    }
    section[data-testid="stMain"] [data-testid="stCaptionContainer"] p {
        color: #475569 !important;
    }
    section[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #CFDCD1 !important;
        border-radius: 10px !important;
    }
    [data-testid="stTextInput"] input {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #CFDCD1 !important;
        border-radius: 10px !important;
    }
    [data-testid="stTextInput"] input:focus {
        border-color: #22C55E !important;
        box-shadow: 0 0 0 2px rgba(34, 197, 94, 0.20) !important;
    }
    [data-testid="stFileUploader"] section {
        background-color: #FFFFFF !important;
        border: 2px dashed #22C55E !important;
        border-radius: 14px !important;
    }
</style>
"""


def get_svg_icon(name: str) -> str:
    """Return a clean inline SVG icon by name."""
    return _SVG_ICONS.get(name, _SVG_ICONS["leaf"])


def inject_theme_css() -> None:
    """Inject the unified AgriScan AI SaaS stylesheet."""
    st.markdown(AGRISCAN_CSS, unsafe_allow_html=True)


def render_brand_banner(language: str = "en", centered: bool = False) -> None:
    """Render the crisp AgriScan AI SVG emblem, wordmark, and tagline."""
    tagline = html.escape(get_text("brand_tagline", language))
    align = "justify-content:center; text-align:center;" if centered else ""
    st.markdown(
        f"""
        <div class="auth-brand-row" style="{align}">
            <div class="auth-logo-mark">{get_svg_icon('leaf')}</div>
            <div style="text-align:left;">
                <div style="font-size:1.28rem; font-weight:800; color:#14532D; line-height:1.15; letter-spacing:-0.02em;">AgriScan AI</div>
                <div style="font-size:0.81rem; color:#475569; font-weight:500;">{tagline}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_topbar(
    *,
    is_ready: bool,
    district: str,
    state: str,
    active_crop_count: int,
    user_label: str = "",
) -> None:
    """Render the clean SaaS workspace status bar across authenticated views."""
    dot_cls = "status-dot-on" if is_ready else "status-dot-off"
    status_label = "AI Engine Ready" if is_ready else "Setup Needed"
    initials = "".join(part[0].upper() for part in (user_label or "U").split()[:2]) or "U"
    user_chip = (
        f'<span class="user-avatar-chip"><span class="avatar-circle">{html.escape(initials)}</span>{html.escape(user_label)}</span>'
        if user_label
        else ""
    )
    st.markdown(
        f"""
        <div class="topbar">
            <div class="topbar-left">
                <span class="topbar-brand-pill">{get_svg_icon('leaf')} AgriScan AI</span>
                <span style="font-size:0.82rem; color:#475569; font-weight:600;">Smart Crop Diagnosis. Healthier Harvests.</span>
            </div>
            <div class="topbar-right">
                <span class="topbar-badge"><span class="{dot_cls}"></span>{status_label}</span>
                <span class="topbar-badge">{get_svg_icon('pin')} {html.escape(district)}, {html.escape(state)}</span>
                <span class="topbar-badge">{active_crop_count} Active Crops</span>
                {user_chip}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str) -> None:
    """Render consistent editorial page heading and subtitle."""
    st.markdown(
        f'<div class="page-hero-title">{html.escape(title)}</div>'
        f'<p class="page-hero-subtitle">{html.escape(subtitle)}</p>',
        unsafe_allow_html=True,
    )


def render_dashboard_hero(display_name: str, active_crop_count: int, total_classes: int) -> None:
    """Render the executive welcome hero card on the authenticated dashboard."""
    st.markdown(
        f"""
        <div class="dash-hero">
            <div class="dash-hero-kicker">{get_svg_icon('shield')} Verified Indian IPM Advisory • {active_crop_count} Crops • {total_classes} Classes</div>
            <div class="dash-hero-title">Welcome back, {html.escape(display_name)}</div>
            <p class="dash-hero-sub">
                Diagnose leaf conditions in seconds with MobileNetV2 crop models, paired with regional TNAU &amp; ICAR
                recommendations and verified CIBRC pesticide safety checks.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stat_card(label: str, value: str, note: str = "", icon: str = "layers") -> None:
    """Render a crisp KPI metric card with an SVG icon badge and tabular numbers."""
    note_html = f'<div class="agri-stat-note">{html.escape(note)}</div>' if note else ""
    st.markdown(
        f"""
        <div class="agri-stat-card">
            <div>
                <div class="agri-stat-label">{html.escape(label)}</div>
                <div class="agri-stat-value">{html.escape(value)}</div>
                {note_html}
            </div>
            <div class="icon-badge">{get_svg_icon(icon)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_crop_card(
    *,
    crop_name: str,
    class_count: int,
    selected: bool = False,
) -> None:
    """Render a clean SaaS crop tile with category tag, scientific name, and class count badge."""
    meta = CROP_DISPLAY_META.get(
        crop_name,
        {"tag": "Crop", "subtitle": crop_name, "highlight": "", "accent": "#14532D", "tint": "#ECFDF5"},
    )
    cls = "crop-card-selected" if selected else "crop-card"
    st.markdown(
        f"""
        <div class="{cls}">
            <div style="display:flex; align-items:center; justify-content:space-between; gap:0.4rem;">
                <span style="background:{meta['tint']}; color:{meta['accent']}; border-radius:999px; padding:0.15rem 0.55rem; font-size:0.70rem; font-weight:700;">
                    {html.escape(meta['tag'])}
                </span>
                <span class="crop-pill">{class_count} classes</span>
            </div>
            <div class="crop-card-title">{html.escape(crop_name)}</div>
            <div class="crop-card-sci">{html.escape(meta['subtitle'])}</div>
            <div style="font-size:0.76rem; color:#475569; line-height:1.38;">{html.escape(meta['highlight'])}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(icon: str, title: str, message: str) -> None:
    """Render a clean centered empty state card with SVG icon."""
    svg = get_svg_icon(icon) if icon in _SVG_ICONS else html.escape(icon)
    st.markdown(
        f"""
        <div class="agri-card" style="text-align:center; padding:2.2rem 1.5rem;">
            <div class="icon-badge" style="width:48px; height:48px; margin-bottom:0.55rem;">{svg}</div>
            <div style="font-size:1.05rem; font-weight:700; color:#14532D; margin-bottom:0.25rem;">{html.escape(title)}</div>
            <p style="font-size:0.87rem; color:#475569; margin:0; max-width:440px; margin-left:auto; margin-right:auto;">{html.escape(message)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_step_rows(items: list[str]) -> None:
    """Render numbered management or guidance items in crisp white/off-white rows."""
    if not items:
        return
    rows_html = "".join(
        f'<div class="dark-step-row"><span class="dark-step-num">{idx}</span>'
        f'<span class="dark-step-text">{text}</span></div>'
        for idx, text in enumerate(items, start=1)
    )
    st.markdown(
        f'<div class="step-list-card">{rows_html}</div>',
        unsafe_allow_html=True,
    )
