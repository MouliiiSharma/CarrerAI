"""
Streamlit Dashboard — Resume Upload + Role Selection
-------------------------------------------------------
Flow: student uploads their resume -> we parse skills/experience from it ->
student picks a job role from a dropdown -> instantly see fit score,
Yes/No recommendation, and missing skills for that specific role.

Run: streamlit run dashboard/app.py  (from project root)
"""

import sys
import os
import pandas as pd
import streamlit as st

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))
from matcher import match_student_to_role, match_student_to_all_roles
from resume_parser import parse_resume_to_student_profile

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

st.set_page_config(page_title="Skill-Gap Recommendation System", layout="wide")

st.title("🎯 AI Skill-Gap Recommendation System")
st.caption("Upload your resume, pick a job role, see exactly what's missing.")


@st.cache_data
def load_roles():
    return pd.read_csv(os.path.join(DATA_DIR, "industry_roles.csv"))


roles_df = load_roles()

# ---- Step 1: Upload resume ----
st.subheader("Step 1: Upload your resume")
uploaded_file = st.file_uploader("Upload resume (PDF)", type="pdf")

if uploaded_file is not None:
    with st.spinner("Reading your resume..."):
        student_profile = parse_resume_to_student_profile(
            uploaded_file, student_id="UPLOADED", roles_df=roles_df
        )

    st.success(f"Resume parsed for: **{student_profile['student_name']}**")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Extracted Skills**")
        st.write(student_profile["skills"] if student_profile["skills"] else "None detected")
    with col_b:
        st.markdown("**Estimated Experience**")
        st.write(f"{student_profile['experience_years']} years")

    st.divider()

    # ---- Step 2: Pick a job role ----
    st.subheader("Step 2: Select a job role")
    job_role = st.selectbox("Job Role", roles_df["job_role"])
    role = roles_df[roles_df["job_role"] == job_role].iloc[0].to_dict()

    result = match_student_to_role(student_profile, role)

    st.divider()

    # ---- Step 3: Show the result ----
    st.subheader("Result")
    m1, m2 = st.columns(2)
    m1.metric("Fit Score", f"{result['fit_score']}%")
    m2.metric("Recommendation", "✅ Yes" if result["recommendation"] == "Yes" else "❌ No")

    st.markdown("**Missing Required Skills**")
    st.write(result["missing_required_skills"])

    st.markdown("**Missing Preferred Skills**")
    st.write(result["missing_preferred_skills"])

    with st.expander("See all 22 roles ranked for you"):
        all_matches = match_student_to_all_roles(student_profile, roles_df)
        st.dataframe(
            all_matches[["job_role", "fit_score", "recommendation", "missing_required_skills"]],
            use_container_width=True,
        )
else:
    st.info("👆 Upload a resume PDF to get started.")