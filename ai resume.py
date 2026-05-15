import os
import streamlit as st
import PyPDF2
import json
import openai

# =========================
# PAGE CONFIG
# =========================
st.set_page_config(
    page_title="ATS Resume Scanner",
    layout="wide"
)

# =========================
# OPENAI SETUP
# =========================
api_key = None
try:
    api_key = st.secrets.get("OPENAI_API_KEY")
except Exception:
    api_key = None

api_key = api_key or os.getenv("OPENAI_API_KEY")
demo_mode = False
if not api_key:
    demo_mode = True

else:
    openai.api_key = api_key

# =========================
# AI FUNCTION
# =========================
def ask_ai(prompt):
    if demo_mode:
        return json.dumps({
            "ats_score": 72,
            "overall_rating": "Good match",
            "strengths": [
                "Relevant project experience",
                "Strong technical skills",
                "Clear formatting"
            ],
            "weaknesses": [
                "Limited leadership examples",
                "Few domain-specific keywords"
            ],
            "missing_keywords": [
                "machine learning",
                "data pipeline",
                "model deployment"
            ],
            "improvement_tips": [
                "Add more quantifiable achievements",
                "Include specific tools and technologies",
                "Match keywords from the job description"
            ],
            "summary": "This resume is generally strong but would benefit from more role-specific keywords and leadership details."
        })

    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_tokens=1500
    )

    return response.choices[0].message["content"]


# =========================
# PDF TEXT EXTRACTION
# =========================
def extract_pdf(file):
    reader = PyPDF2.PdfReader(file)
    return ''.join(page.extract_text() or '' for page in reader.pages)


# =========================
# TITLE
# =========================
st.title("📄 ATS Resume Scanner")

# =========================
# TWO COLUMN LAYOUT
# =========================
left, right = st.columns([1, 1])

# =========================
# LEFT COLUMN - INPUTS
# =========================
with left:

    st.subheader("Upload Resume")

    resume_file = st.file_uploader(
        "Upload PDF Resume",
        type=["pdf"]
    )

    job_role = st.text_input(
        "Target Job Role",
        placeholder="e.g. Data Scientist"
    )

    job_desc = st.text_area(
        "Paste Job Description (Optional)",
        height=150
    )

    scan_btn = st.button(
        "Scan Resume",
        use_container_width=True
    )

# =========================
# RIGHT COLUMN - RESULTS
# =========================
with right:

    if scan_btn:

        # Validation
        if not resume_file:
            st.error("Please upload a PDF resume!")

        elif not job_role:
            st.error("Please enter target job role!")

        else:

            with st.spinner("Scanning resume..."):

                # Extract resume text
                resume_text = extract_pdf(resume_file)

                # Build prompt
                prompt = f"""
                You are an ATS and HR expert.

                Analyze this resume for the role: {job_role}

                Job Description:
                {job_desc}

                Resume Text:
                {resume_text[:3000]}

                Return ONLY valid JSON in this exact format:

                {{
                    "ats_score": 0,
                    "overall_rating": "",
                    "strengths": [],
                    "weaknesses": [],
                    "missing_keywords": [],
                    "improvement_tips": [],
                    "summary": ""
                }}
                """

                try:
                    # Ask AI
                    raw = ask_ai(prompt).strip()

                    # Remove markdown formatting if AI adds it
                    if "```" in raw:
                        raw = raw.split("```")[1]

                        if raw.startswith("json"):
                            raw = raw[4:]

                    # Convert JSON string to Python dictionary
                    result = json.loads(raw)

                    # =========================
                    # SCORE CARD
                    # =========================
                    score = result["ats_score"]

                    if score >= 75:
                        color = "green"

                    elif score >= 50:
                        color = "orange"

                    else:
                        color = "red"

                    st.markdown(
                        f"""
                        <div style="
                            text-align:center;
                            padding:20px;
                            background:#1a1a2e;
                            border-radius:12px;
                            border:2px solid {color};
                            margin-bottom:20px;
                        ">
                            <h1 style="
                                color:{color};
                                font-size:70px;
                                margin:0;
                            ">
                                {score}
                            </h1>

                            <p style="
                                font-size:22px;
                                color:white;
                                margin:0;
                            ">
                                ATS Score / 100
                            </p>

                            <p style="
                                color:white;
                                margin-top:10px;
                            ">
                                {result['overall_rating']}
                            </p>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    # Summary
                    st.info(result["summary"])

                    # =========================
                    # RESULTS SECTION
                    # =========================
                    c1, c2 = st.columns(2)

                    # LEFT SIDE
                    with c1:

                        st.success("Strengths")

                        for s in result["strengths"]:
                            st.write("• " + s)

                        st.error("Weaknesses")

                        for w in result["weaknesses"]:
                            st.write("• " + w)

                    # RIGHT SIDE
                    with c2:

                        st.warning("Missing Keywords")

                        for k in result["missing_keywords"]:
                            st.write("• " + k)

                        st.info("Improvement Tips")

                        for t in result["improvement_tips"]:
                            st.write("• " + t)

                except Exception as e:
                    st.error("Error processing AI response")
                    st.code(str(e))