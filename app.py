import time
import streamlit as st
from fpdf import FPDF
from google import genai
from google.genai import errors

st.set_page_config(page_title="Instant AI Resume Builder - ₹29 Only", page_icon="📄", layout="centered")

UPI_ID = "vansh0620@fam"
PAYEE_NAME = "Vansh Malhotra"
PRICE = 29

st.title("📄 Instant AI Resume Builder")
st.write(f"2 minute me ATS-Friendly Resume banayein aur sirf ₹{PRICE} me PDF download karein.")

if "api_key" not in st.session_state:
    api_key = ""
    try:
        if "GEMINI_API_KEY" in st.secrets:
            api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        api_key = ""
    st.session_state.api_key = api_key

if not st.session_state.api_key:
    with st.expander("🔑 Gemini API Key Settings (Optional)"):
        entered_key = st.text_input("Gemini API Key", type="password", placeholder="Apni Gemini API key yahan daalein")
        if entered_key:
            st.session_state.api_key = entered_key.strip()

with st.form("resume_form"):
    full_name = st.text_input("Pura Naam*")
    email = st.text_input("Email ID*")
    phone = st.text_input("Mobile Number*")
    skills = st.text_area("Aapki Skills* (jaise: Python, Excel, Tally, Communication)")
    edu_exp = st.text_area("Education & Experience (Short me likhein)")
    target_role = st.text_input("Kis Job ke liye apply kar rahe hain?")
    submitted = st.form_submit_button("Resume Preview Dekhein ✨")


def clean_pdf_text(text: str) -> str:
    replacements = {
        "•": "-",
        "–": "-",
        "—": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "₹": "Rs. ",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")


def generate_pdf_bytes(resume_text: str) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for line in resume_text.splitlines():
        safe_line = clean_pdf_text(line)
        pdf.multi_cell(0, 6, safe_line)
    output = pdf.output(dest="S")
    if isinstance(output, (bytes, bytearray)):
        return bytes(output)
    return output.encode("latin-1")


def generate_resume_with_retry(api_key: str, prompt_text: str) -> str:
    client = genai.Client(
        api_key=api_key,
        http_options={"api_version": "v1beta"},
    )
    models_to_try = ["gemini-3.8-flash", "gemini-3.5-flash"]
    last_error = None

    for model_name in models_to_try:
        for _ in range(2):
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt_text,
                )
                if resp and getattr(resp, "text", None):
                    return resp.text.strip()
            except errors.ServerError as err:
                last_error = err
                time.sleep(2)
            except errors.ClientError as err:
                last_error = err
                break

    if last_error is not None:
        raise last_error
    raise RuntimeError("Empty response received from model.")


if submitted:
    if not full_name.strip() or not email.strip() or not phone.strip() or not skills.strip():
        st.error("Kripya * wale saare required fields (Pura Naam, Email ID, Mobile Number, Aapki Skills) bharein.")
    elif not st.session_state.api_key:
        st.error("Gemini API Key missing hai. Streamlit Secrets me GEMINI_API_KEY set karein.")
    else:
        prompt = f"""
Create a clean, ATS-friendly, professional resume in plain structured text for the candidate below.
Do not use markdown tables or complex symbols. Use clear section headings:
SUMMARY, SKILLS, EDUCATION & EXPERIENCE, PROJECTS / STRENGTHS.

Name: {full_name.strip()}
Email: {email.strip()}
Phone: {phone.strip()}
Target Role: {target_role.strip() if target_role.strip() else "Entry Level / General"}
Skills: {skills.strip()}
Education & Experience: {edu_exp.strip() if edu_exp.strip() else " Fresher / Details provided in skills"}
"""
        with st.spinner("Aapka ATS-friendly resume preview ban raha hai..."):
            try:
                st.session_state.resume_preview = generate_resume_with_retry(st.session_state.api_key, prompt)
                st.session_state.payment_unlocked = False
            except errors.ServerError:
                st.warning("AI servers abhi busy hain. Kripya 20–30 second baad dobara 'Resume Preview Dekhein' par click karein.")
                st.stop()
            except errors.ClientError as e:
                st.error(f"API request error aaya: {e}")
                st.stop()
            except Exception as e:
                st.error(f"Resume generate karte waqt error aaya: {e}")
                st.stop()

if "resume_preview" in st.session_state and st.session_state.resume_preview:
    st.subheader("📋 Resume Preview")
    st.text_area("Generated Resume", value=st.session_state.resume_preview, height=340)

    st.divider()
    st.subheader(f"💳 PDF Download Unlock Karein — Sirf ₹{PRICE}")
    st.write(f"**Payee Name:** {PAYEE_NAME}")
    st.write(f"**UPI ID:** `{UPI_ID}`")
    st.write(f"**Amount:** ₹{PRICE}")

    upi_link = f"upi://pay?pa={UPI_ID}&pn={PAYEE_NAME.replace(' ', '%20')}&am={PRICE}&cu=INR"
    st.markdown(f"[📲 UPI App Se ₹{PRICE} Pay Karein]({upi_link})")

    utr_input = st.text_input("Payment ke baad 12-digit UPI Ref / UTR Number daalein")
    if st.button("Unlock PDF Download"):
        if len(utr_input.strip()) >= 6:
            st.session_state.payment_unlocked = True
            st.success("PDF download unlock ho gaya hai!")
        else:
            st.error("Kripya valid UPI Ref / UTR number daalein.")

    if st.session_state.get("payment_unlocked"):
        pdf_bytes = generate_pdf_bytes(st.session_state.resume_preview)
        safe_filename = f"{full_name.strip().replace(' ', '_')}_Resume.pdf" if full_name.strip() else "Resume.pdf"
        st.download_button(
            label="⬇️ Download Resume PDF",
            data=pdf_bytes,
            file_name=safe_filename,
            mime="application/pdf",
        )
