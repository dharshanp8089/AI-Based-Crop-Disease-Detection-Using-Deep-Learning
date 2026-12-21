"""
Separate Supabase Authentication Screens & Pure Validation Helpers for AgriScan AI.

Provides three distinct authentication screens inside a split-screen SaaS layout:
    1. Login (`auth_view == "login"`)
    2. Registration (`auth_view == "register"`)
    3. Forgot Password (`auth_view == "forgot_password"`)

Security guarantees:
    - Uses real Supabase Auth only (`sign_in_with_email`, `sign_up_with_email`, `send_password_reset_email`).
    - Never stores plaintext passwords or exposes service-role keys.
    - Respects Supabase email verification when enabled.
    - Protects against duplicate auth submissions cleanly.
"""

from __future__ import annotations

import html
import re

import streamlit as st

from utils.location import load_user_location_profile
from utils.supabase_client import (
    SupabaseConfigError,
    SupabaseOperationError,
    get_supabase_credentials,
    send_password_reset_email,
    sign_in_with_email,
    sign_up_with_email,
)
from utils.translations import get_text
from utils.ui_components import get_svg_icon, render_brand_banner

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_email_format(email: str) -> str | None:
    """Return an error string if the email format is invalid, else None."""
    cleaned = (email or "").strip()
    if not cleaned:
        return "Please enter your email address."
    if not EMAIL_REGEX.match(cleaned):
        return "Please enter a valid email address (for example, farmer@example.com)."
    return None


def validate_password_strength(password: str) -> list[str]:
    """Return a list of unmet password requirements (empty list when valid)."""
    errors: list[str] = []
    if not password or len(password) < 8:
        errors.append("At least 8 characters long.")
    if not re.search(r"[A-Za-z]", password or ""):
        errors.append("At least one letter (A-Z or a-z).")
    if not re.search(r"\d", password or ""):
        errors.append("At least one number (0-9).")
    return errors


def validate_registration_inputs(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    accepted_terms: bool,
) -> list[str]:
    """Validate all registration form fields before calling Supabase Auth."""
    errors: list[str] = []
    if not (full_name or "").strip() or len(full_name.strip()) < 2:
        errors.append("Please enter your full name (at least 2 characters).")

    email_err = validate_email_format(email)
    if email_err:
        errors.append(email_err)

    pw_errors = validate_password_strength(password)
    errors.extend(pw_errors)

    if password != confirm_password:
        errors.append("Password and confirm password do not match.")

    if not accepted_terms:
        errors.append("Please accept the screening disclaimer and privacy terms to create an account.")
    return errors


def _set_auth_view(view: str) -> None:
    st.session_state["auth_view"] = view


def _render_auth_language_bar() -> str:
    """Render top brand strip + English / Tamil language switcher on auth screens."""
    if "pref_lang" not in st.session_state:
        st.session_state["pref_lang"] = "en"
    brand_col, lang_col = st.columns([3.0, 1.2])
    with brand_col:
        render_brand_banner(language=st.session_state["pref_lang"])
    with lang_col:
        lang_choice = st.selectbox(
            get_text("language_label", st.session_state["pref_lang"]),
            options=["English", "தமிழ் (Tamil)"],
            index=1 if st.session_state["pref_lang"] == "ta" else 0,
            key="auth_lang_select",
        )
        lang = "ta" if "Tamil" in lang_choice else "en"
        st.session_state["pref_lang"] = lang
    return lang


def _render_auth_showcase_panel(lang: str) -> None:
    """Render left botanical AgriTech editorial showcase card."""
    tagline = html.escape(get_text("brand_tagline", lang))
    st.markdown(
        f"""
        <div class="auth-hero-panel">
            <div class="dash-hero-kicker">{get_svg_icon('leaf')} Precision Crop Health Platform</div>
            <h2 style="color:#FFFFFF; font-size:1.75rem; font-weight:800; line-height:1.2; margin:0 0 0.55rem 0;">
                {tagline}
            </h2>
            <p style="color:#DCFCE7; font-size:0.91rem; line-height:1.55; margin:0 0 1.35rem 0;">
                AI-powered leaf screening across five major crops paired with verified Indian agricultural guidance
                for sustainable, safer field decisions.
            </p>
            <div class="auth-feature-item">
                <div class="auth-feature-icon">{get_svg_icon('scan')}</div>
                <div>
                    <div style="font-size:0.9rem; font-weight:700; color:#FFFFFF;">Five Dedicated Crop Models</div>
                    <div style="font-size:0.8rem; color:#BBF7D0; line-height:1.4;">
                        Tomato, Potato, Chilli, Rice &amp; Cotton covering 30 verified leaf conditions.
                    </div>
                </div>
            </div>
            <div class="auth-feature-item">
                <div class="auth-feature-icon">{get_svg_icon('shield')}</div>
                <div>
                    <div style="font-size:0.9rem; font-weight:700; color:#FFFFFF;">Verified Regional IPM &amp; CIBRC</div>
                    <div style="font-size:0.8rem; color:#BBF7D0; line-height:1.4;">
                        TNAU, ICAR &amp; statutory PPQS/CIBRC pesticide verification with viral safeguards.
                    </div>
                </div>
            </div>
            <div class="auth-feature-item" style="margin-bottom:0;">
                <div class="auth-feature-icon">{get_svg_icon('layers')}</div>
                <div>
                    <div style="font-size:0.9rem; font-weight:700; color:#FFFFFF;">Bilingual Cloud Logs &amp; Reports</div>
                    <div style="font-size:0.8rem; color:#BBF7D0; line-height:1.4;">
                        Row-Level Security via Supabase PostgreSQL plus downloadable English &amp; Tamil PDFs.
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _supabase_ready_check() -> bool:
    try:
        get_supabase_credentials()
        return True
    except SupabaseConfigError as exc:
        st.error(
            f"Supabase Authentication is not configured yet: {exc} "
            "Add SUPABASE_URL and SUPABASE_KEY (anon/publishable key) in `.streamlit/secrets.toml`."
        )
        return False


def render_login_page(lang: str) -> None:
    """Screen A: Separate Login Page with show/hide password, remember-email, and forgot-password links."""
    with st.container(border=True):
        st.markdown(f"### {get_text('auth_login_heading', lang)}")
        st.caption(get_text("auth_login_sub", lang))

        default_email = st.session_state.get("remembered_email", "")
        email = st.text_input(
            get_text("auth_email_label", lang),
            value=default_email,
            placeholder="name@example.com",
            key="login_email_input",
        )
        show_pw = st.checkbox(get_text("auth_show_pw", lang), value=False, key="login_show_pw")
        password = st.text_input(
            get_text("auth_password_label", lang),
            type="default" if show_pw else "password",
            placeholder="Enter your password",
            key="login_pw_input",
        )

        opt1, opt2 = st.columns([1.65, 1.0])
        with opt1:
            remember_email = st.checkbox(
                get_text("auth_remember_me", lang),
                value=bool(default_email),
                key="login_remember_email",
            )
        with opt2:
            if st.button(get_text("auth_forgot_link", lang), key="nav_to_forgot_btn", use_container_width=True):
                _set_auth_view("forgot_password")
                st.rerun()

        login_disabled = bool(st.session_state.get("auth_busy", False))
        if st.button(
            get_text("auth_login_btn", lang),
            type="primary",
            key="login_submit_btn",
            use_container_width=True,
            disabled=login_disabled,
        ):
            email_err = validate_email_format(email)
            if email_err:
                st.error(email_err)
            elif not password:
                st.error("Please enter your password.")
            elif _supabase_ready_check():
                st.session_state["auth_busy"] = True
                try:
                    with st.spinner("Signing in with Supabase Auth..."):
                        auth_data = sign_in_with_email(email, password)
                    if remember_email:
                        st.session_state["remembered_email"] = auth_data.get("email", email.strip().lower())
                    else:
                        st.session_state.pop("remembered_email", None)
                    st.session_state["sb_user"] = auth_data
                    loaded_profile = load_user_location_profile(
                        user_id=auth_data.get("user_id"),
                        access_token=auth_data.get("access_token"),
                    )
                    st.session_state["user_location"] = loaded_profile
                    st.session_state["pref_lang"] = loaded_profile.get("preferred_language", lang)
                    st.session_state["nav_radio"] = get_text("nav_home", st.session_state["pref_lang"])
                    st.success("Signed in successfully.")
                    st.rerun()
                except (ValueError, SupabaseConfigError, SupabaseOperationError) as exc:
                    st.error(str(exc))
                finally:
                    st.session_state["auth_busy"] = False

        st.markdown("---")
        footer_l, footer_r = st.columns([1.35, 1.0])
        with footer_l:
            st.caption(get_text("auth_no_account", lang))
        with footer_r:
            if st.button(get_text("auth_go_register", lang), key="nav_to_register_btn", use_container_width=True):
                _set_auth_view("register")
                st.rerun()


def render_register_page(lang: str) -> None:
    """Screen B: Separate Account Registration Page with live password checklist & confirmation guidance."""
    with st.container(border=True):
        st.markdown(f"### {get_text('auth_reg_heading', lang)}")
        st.caption(get_text("auth_reg_sub", lang))

        full_name = st.text_input(
            get_text("auth_fullname_label", lang),
            placeholder="Ravi Kumar",
            key="reg_fullname_input",
        )
        email = st.text_input(
            get_text("auth_email_label", lang),
            placeholder="name@example.com",
            key="reg_email_input",
        )
        show_pw = st.checkbox(get_text("auth_show_pw", lang), value=False, key="reg_show_pw")
        pw_type = "default" if show_pw else "password"

        c1, c2 = st.columns(2)
        with c1:
            password = st.text_input(
                get_text("auth_password_label", lang),
                type=pw_type,
                placeholder="Minimum 8 characters",
                key="reg_pw_input",
            )
        with c2:
            confirm_password = st.text_input(
                get_text("auth_confirm_pw_label", lang),
                type=pw_type,
                placeholder="Re-enter password",
                key="reg_confirm_pw_input",
            )

        has_len = len(password or "") >= 8
        has_letter = bool(re.search(r"[A-Za-z]", password or ""))
        has_digit = bool(re.search(r"\d", password or ""))
        matches = bool(password) and password == confirm_password

        def _chip(ok: bool, text: str) -> str:
            cls = "pw-chip-ok" if ok else "pw-chip-pending"
            mark = "✓" if ok else "○"
            return f'<span class="{cls}">{mark} {text}</span>'

        st.markdown(
            '<div class="pw-check-row">'
            + _chip(has_len, "8+ characters")
            + _chip(has_letter, "1 letter")
            + _chip(has_digit, "1 number")
            + _chip(matches, "Passwords match")
            + "</div>",
            unsafe_allow_html=True,
        )

        accepted_terms = st.checkbox(get_text("auth_terms_label", lang), value=False, key="reg_terms_check")

        reg_disabled = bool(st.session_state.get("auth_busy", False))
        if st.button(
            get_text("auth_create_btn", lang),
            type="primary",
            key="reg_submit_btn",
            use_container_width=True,
            disabled=reg_disabled,
        ):
            validation_errors = validate_registration_inputs(
                full_name=full_name,
                email=email,
                password=password,
                confirm_password=confirm_password,
                accepted_terms=accepted_terms,
            )
            if validation_errors:
                for err in validation_errors:
                    st.error(err)
            elif _supabase_ready_check():
                submission_sig = f"register:{email.strip().lower()}"
                if st.session_state.get("last_auth_submission") == submission_sig:
                    st.info("Your registration request was already submitted. Check your inbox or return to Login.")
                else:
                    st.session_state["auth_busy"] = True
                    try:
                        with st.spinner("Creating your Supabase Auth account..."):
                            reg_data = sign_up_with_email(
                                email=email,
                                password=password,
                                full_name=full_name.strip(),
                            )
                        st.session_state["last_auth_submission"] = submission_sig
                        if reg_data.get("requires_email_confirmation"):
                            st.success(
                                "Account created! Please check your email inbox and click the confirmation link before logging in."
                            )
                        else:
                            st.session_state["sb_user"] = reg_data
                            st.session_state["nav_radio"] = get_text("nav_home", lang)
                            st.success("Account created and signed in!")
                            st.rerun()
                    except (ValueError, SupabaseConfigError, SupabaseOperationError) as exc:
                        st.error(str(exc))
                    finally:
                        st.session_state["auth_busy"] = False

        st.markdown("---")
        footer_l, footer_r = st.columns([1.35, 1.0])
        with footer_l:
            st.caption(get_text("auth_have_account", lang))
        with footer_r:
            if st.button(get_text("auth_go_login", lang), key="reg_back_login_btn", use_container_width=True):
                st.session_state.pop("last_auth_submission", None)
                _set_auth_view("login")
                st.rerun()


def render_forgot_password_page(lang: str) -> None:
    """Screen C: Separate Forgot Password / Recovery Page."""
    with st.container(border=True):
        st.markdown(f"### {get_text('auth_forgot_heading', lang)}")
        st.caption(get_text("auth_forgot_sub", lang))

        email = st.text_input(
            get_text("auth_email_label", lang),
            value=st.session_state.get("remembered_email", ""),
            placeholder="name@example.com",
            key="forgot_email_input",
        )

        if st.button(
            get_text("auth_send_reset_btn", lang),
            type="primary",
            key="forgot_submit_btn",
            use_container_width=True,
        ):
            email_err = validate_email_format(email)
            if email_err:
                st.error(email_err)
            elif _supabase_ready_check():
                try:
                    with st.spinner("Sending password recovery link..."):
                        send_password_reset_email(email)
                    st.success(
                        f"If an account exists for {email.strip().lower()}, a password reset link has been sent to your inbox."
                    )
                except (ValueError, SupabaseConfigError, SupabaseOperationError) as exc:
                    st.error(str(exc))

        st.markdown("---")
        if st.button(get_text("auth_return_login", lang), key="forgot_back_login_btn", use_container_width=True):
            _set_auth_view("login")
            st.rerun()


def render_auth_gate() -> None:
    """Render split-screen SaaS showcase + active authentication view."""
    lang = _render_auth_language_bar()
    if "auth_view" not in st.session_state:
        st.session_state["auth_view"] = "login"

    hero_col, form_col = st.columns([1.05, 1.15], gap="large")
    with hero_col:
        _render_auth_showcase_panel(lang)
    with form_col:
        view = st.session_state["auth_view"]
        if view == "register":
            render_register_page(lang)
        elif view == "forgot_password":
            render_forgot_password_page(lang)
        else:
            render_login_page(lang)
