import streamlit as st
import pandas as pd
import base64
import random
import os
import io
import re

# Resume parsing
from pyresparser import ResumeParser

# pdfminer
from pdfminer.layout import LAParams
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfinterp import PDFResourceManager, PDFPageInterpreter
from pdfminer.converter import TextConverter

from streamlit_tags import st_tags
from PIL import Image
import pymysql
from Courses import (
    ds_course, web_course, android_course, ios_course,
    uiux_course, resume_videos, interview_videos
)
import plotly.express as px
from fpdf import FPDF

import nltk
try:
    from nltk.corpus import stopwords as _sw
    _ = _sw.words('english')
except:
    try:
        nltk.download('stopwords', quiet=True)
    except:
        pass

from sklearn.feature_extraction.text import TfidfVectorizer
import spacy
try:
    nlp = spacy.load("en_core_web_sm")
except Exception:
    nlp = spacy.blank("en")

# ------------------ HELPERS ------------------

def safe(val, default="N/A"):
    return val if val else default

def mask_email(email):
    if not email: return "N/A"
    parts = email.split("@")
    return parts[0][:3] + "***@" + parts[1]

def mask_phone(phone):
    if not phone: return "N/A"
    return phone[:2] + "*****" + phone[-2:]

def fetch_yt_video(link):
    try:
        if "PAFY_BACKEND" not in os.environ:
            os.environ["PAFY_BACKEND"] = "internal"
        import importlib
        pafy = importlib.import_module("pafy")
        return pafy.new(link).title
    except Exception:
        return "YouTube Video"

def get_table_download_link(df, filename, text):
    csv = df.to_csv(index=False)
    b64 = base64.b64encode(csv.encode()).decode()
    return f'<a href="data:file/csv;base64,{b64}" download="{filename}">{text}</a>'

# ------------------ PDF ------------------

def pdf_reader(file):
    try:
        resource_manager = PDFResourceManager()
        fake_file_handle = io.StringIO()
        converter = TextConverter(resource_manager, fake_file_handle, laparams=LAParams())
        interpreter = PDFPageInterpreter(resource_manager, converter)

        with open(file, 'rb') as fh:
            for page in PDFPage.get_pages(fh, caching=True, check_extractable=True):
                interpreter.process_page(page)

        text = fake_file_handle.getvalue()
        converter.close()
        fake_file_handle.close()
        return text
    except:
        return ""

def show_pdf(file_path):
    with open(file_path, "rb") as f:
        base64_pdf = base64.b64encode(f.read()).decode("utf-8")
    st.markdown(
        f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="700" height="1000"></iframe>',
        unsafe_allow_html=True
    )

# ------------------ Resume Score ------------------

@st.cache_data(show_spinner=False)
def pdf_page_count(file):
    try:
        count = 0
        with open(file, 'rb') as fh:
            for _ in PDFPage.get_pages(fh, caching=True, check_extractable=True):
                count += 1
        return max(1, count)
    except Exception:
        return 1

@st.cache_data(show_spinner=False)
def parse_resume(path):
    try:
        return ResumeParser(path).get_extracted_data()
    except Exception:
        text = pdf_reader(path) or ""
        email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
        phone_match = re.search(r"(?:\+?\d[\d \-\(\)]{7,}\d)", text)
        common_skills = [
            "python","java","javascript","c++","c","sql","mysql","postgresql","mongodb","html","css","react",
            "node","django","flask","tensorflow","pytorch","machine learning","deep learning","nlp","pandas",
            "numpy","scikit-learn","git","aws","azure","gcp","docker","kubernetes","linux","bash","excel",
            "power bi","tableau","android","ios","swift","kotlin","go","typescript","spark","hadoop","rest","graphql"
        ]
        text_l = text.lower()
        skills = sorted({s for s in common_skills if s in text_l})
        name_val = None
        try:
            if "ner" in nlp.pipe_names:
                doc = nlp(text[:1000])
                for ent in doc.ents:
                    if ent.label_ == "PERSON":
                        name_val = ent.text
                        break
        except Exception:
            pass
        return {
            "name": name_val,
            "email": email_match.group(0) if email_match else None,
            "mobile_number": phone_match.group(0) if phone_match else None,
            "skills": skills,
            "no_of_pages": pdf_page_count(path)
        }

def advanced_resume_score(resume_text):
    if not resume_text or not resume_text.strip():
        return 0

    score = 0
    sections = ["objective", "education", "experience", "projects", "achievements", "skills"]

    try:
        vectorizer = TfidfVectorizer(
            stop_words=None,
            token_pattern=r"(?u)\b[\w+#.]+\b"
        )
        vectorizer.fit_transform([resume_text])
    except ValueError:
        pass

    text = resume_text.lower()

    for sec in sections:
        if sec in text:
            score += 15

    if "education" not in text:
        score -= 10
    if "experience" not in text:
        score -= 10

    doc = nlp(resume_text)
    if any(token.text.lower() in {"python", "sql", "machine learning", "java", "javascript"} for token in doc):
        score += 20

    return max(0, min(score, 100))

# ------------------ Extra Features ------------------

def skill_gap_analysis(candidate_skills, job_description):
    job_tokens = [tok.text.lower() for tok in nlp(job_description) if tok.is_alpha]
    missing = [skill for skill in set(job_tokens) if skill not in [s.lower() for s in candidate_skills]]
    return missing

def ats_check(resume_text):
    issues = []
    if "table" in resume_text.lower(): issues.append("Contains tables")
    if "image" in resume_text.lower(): issues.append("Contains images")
    if len(resume_text) < 300: issues.append("Too short, may lack detail")
    return issues or ["ATS-friendly"]

def assign_badges(score, skills):
    badges = []
    if score > 80: badges.append("🏅 Well-Structured Resume")
    if len(skills) > 10: badges.append("💡 Skill-Rich Resume")
    return badges

def export_pdf(name, score, skills, recommendations):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, f"Resume Report for {name}", ln=True)
    pdf.cell(200, 10, f"Score: {score}/100", ln=True)
    pdf.multi_cell(0, 10, f"Skills: {', '.join(skills)}")
    pdf.multi_cell(0, 10, f"Recommendations: {', '.join(recommendations)}")
    pdf.output("resume_report.pdf")

# ------------------ Streamlit ------------------

st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="logo/Screenshot 2026-02-01 224846.png"
)

def run():
    os.makedirs("Uploaded_Resumes", exist_ok=True)

    logo = Image.open("logo/8177-01-resume-word-cloud-picture-1.png")
    st.image(logo)

    st.title("AI Resume Analyser")

    choice = st.sidebar.selectbox("Choose User", ["User", "Admin"])

    if choice == "User":
        st.subheader("Upload your resume")
        pdf_file = st.file_uploader("Choose Resume", type=["pdf"])

        if pdf_file:
            path = os.path.join("Uploaded_Resumes", pdf_file.name)
            with open(path, "wb") as f:
                f.write(pdf_file.getbuffer())

            show_pdf(path)

            resume_data = parse_resume(path)
            if not resume_data:
                st.error("Resume parsing failed")
                return

            resume_text = pdf_reader(path)
            if not resume_text.strip():
                st.error("Unable to extract text from PDF")
                return

            name = safe(resume_data.get("name"), "Candidate")
            email = safe(resume_data.get("email"))
            phone = safe(resume_data.get("mobile_number"))
            pages = resume_data.get("no_of_pages", 1)

            st.success(f"Hello {name}")
            st.write(f"Email: {email}")
            st.write(f"Contact: {phone}")
            st.write(f"Pages: {pages}")

            level = "Fresher" if pages == 1 else "Intermediate" if pages == 2 else "Experienced"

            skills = resume_data.get("skills") or []
            st_tags(label="### Your Skills", value=skills, key="skills")

            score = advanced_resume_score(resume_text)

            st.subheader("Resume Score")
            st.progress(score / 100)
            st.success(f"{score}/100")

            # Skill Gap Analysis
            job_desc = st.text_area("Paste Job Description for Skill Gap Analysis")
            if job_desc:
                gaps = skill_gap_analysis(skills, job_desc)
                st.subheader("Skill Gap Analysis")
                if gaps:
                    st.write("Missing Skills:", gaps)
                    st.write("Suggested Courses:")
                    st.write(ds_course + web_course + android_course + ios_course + uiux_course)
                else:
                    st.success("Your skills match the job description well!")

            # ATS Check
            ats_issues = ats_check(resume_text)
            st.subheader("ATS Compatibility Check")
            for issue in ats_issues:
                st.warning(issue) if issue != "ATS-friendly" else st.success(issue)

            # Visualization
            if skills:
                fig = px.pie(names=skills, values=[1]*len(skills), title="Skill Distribution")
                st.plotly_chart(fig)

            fig = px.bar(x=["Resume Score"], y=[score], title="Resume Score Breakdown")
            st.plotly_chart(fig)

            # Gamification
            badges = assign_badges(score, skills)
            st.subheader("Your Badges")
            for badge in badges:
                st.success(badge)

            # Export Options
            if st.button("Download PDF Report"):
                export_pdf(name, score, skills, [])
                st.success("Report saved as resume_report.pdf")

            st.markdown(get_table_download_link(pd.DataFrame({"Skills": skills}), "skills.csv", "Download Skills CSV"), unsafe_allow_html=True)

            # Resume Tips
            st.header("Resume Tips")
            rv = random.choice(resume_videos)
            st.subheader(fetch_yt_video(rv))
            st.video(rv)

            # Interview Tips
            st.header("Interview Tips")
            iv = random.choice(interview_videos)
            st.subheader(fetch_yt_video(iv))
            st.video(iv)

    else:
        st.success("Admin Panel")
        user = st.text_input("Username")
        pwd = st.text_input("Password", type="password")

        if st.button("Login") and user == "ritul" and pwd == "ritul@123":
            # Example candidate level distribution (replace with DB query if available)
            df_levels = pd.DataFrame({
                "candidate_level": ["Fresher", "Intermediate", "Experienced"],
                "count": [5, 3, 2]
            })
            st.subheader("Candidate Level Distribution")
            fig = px.bar(df_levels, x="candidate_level", y="count", title="Candidate Level Distribution")
            st.plotly_chart(fig)

            # Example user data table (replace with DB query if available)
            df_users = pd.DataFrame({
                "Name": ["Alice", "Bob", "Charlie"],
                "Email": [mask_email("alice@mail.com"), mask_email("bob@mail.com"), mask_email("charlie@mail.com")],
                "Phone": [mask_phone("9876543210"), mask_phone("9123456789"), mask_phone("9988776655")],
                "Resume Score": [85, 70, 90],
                "Level": ["Fresher", "Intermediate", "Experienced"]
            })
            st.subheader("User Data")
            st.dataframe(df_users)

            # CSV Export
            st.markdown(get_table_download_link(df_users, "User_Data.csv", "Download Report"), unsafe_allow_html=True)

# Run the app
run()
