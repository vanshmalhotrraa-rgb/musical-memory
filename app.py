import urllib.parse
import streamlit as st
from google import genai
from fpdf import FPDF

st.set_page_config(page_title="AI Resume Builder - ₹29 Only", page_icon="📄")

# Gemini API Key (Streamlit Secrets ya direct string)
GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)

# --- AAPKI UPI DETAILS ---
MY_UPI_ID = "vansh0620@fam"
MY_PAYEE_NAME = "Vansh Malhotra"
AMOUNT = "29"

st.title("📄 Instant AI Resume Builder")
st.write(f"2 minute me ATS-Friendly Resume banayein aur sirf ₹{AMOUNT} me PDF download karein.")

with st.form("resume_form"):
    name = st.text_input("Pura Naam*")
    email = st.text_input("Email ID*")
    phone = st.text_input("Mobile Number*")
    skills = st.text_area("Aapki Skills* (jaise: Python, Excel, Tally, Communication)")
    experience = st.text_area("Education & Experience (Short me likhein)")
    job_role = st.text_input("Kis Job ke liye apply kar rahe hain?")

    submit = st.form_submit_button("Resume Preview Dekhein ✨")

if submit:
    if not name or not skills:
        st.error("Kripya apna naam aur skills zaroor bharein.")
    else:
        with st.spinner("AI aapka professional resume likh raha hai..."):
            prompt = f"""
            Create a clean, professional, ATS-friendly resume text for:
            Name: {name} | Email: {email} | Phone: {phone}
            Target Role: {job_role}
            Skills: {skills}
            Education/Experience: {experience}

            Format it clearly with uppercase section headers (SUMMARY, SKILLS, EXPERIENCE, EDUCATION).
            Use simple hyphens (-) for bullet points. Do not use markdown symbols like ** or ##.
            """
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            st.session_state["resume_text"] = response.text
            st.session_state["user_name"] = name.strip().replace(" ", "_")
            st.session_state["is_unlocked"] = False

if "resume_text" in st.session_state:
    st.subheader("👀 Aapke Resume ka Preview:")
    preview_lines = st.session_state["resume_text"][:350] + f"\n\n... [Pura Resume Download karne ke liye neeche ₹{AMOUNT} UPI Pay karein] ..."
    st.text_area("Preview", preview_lines, height=200)

    st.markdown("---")
    st.subheader(f"📲 UPI Se ₹{AMOUNT} Pay Karein")

    upi_params = urllib.parse.urlencode({
        "pa": MY_UPI_ID,
        "pn": MY_PAYEE_NAME,
        "am": AMOUNT,
        "cu": "INR",
        "tn": f"Resume_{st.session_state['user_name']}"
    })
    upi_link = f"upi://pay?{upi_params}"

    st.info(f"**Pay To:** {MY_PAYEE_NAME}  |  **UPI ID:** `{MY_UPI_ID}`  |  **Amount:** `₹{AMOUNT}`")
    st.markdown(f"👉 **[Mobile UPI App Se ₹{AMOUNT} Pay Karein]({upi_link})**")
    st.caption("Agar desktop par hain toh upar di gayi UPI ID par UPI app se ₹29 bhejein.")

    utr_code = st.text_input("Payment ke baad 12-digit UPI UTR / Transaction ID dalein:").strip()

    if st.button("Confirm Payment & Unlock PDF 🔓"):
        if len(utr_code) < 8:
            st.error("Kripya sahi UPI UTR / Transaction ID dalein (kam se kam 8-12 digits).")
        else:
            st.session_state["is_unlocked"] = True
            st.session_state["submitted_utr"] = utr_code
            st.success("Details verify ho gayin! Neeche se apna PDF download karein.")

    if st.session_state.get("is_unlocked"):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", size=11)
        clean_text = st.session_state["resume_text"].encode("latin-1", "replace").decode("latin-1")
        pdf.multi_cell(0, 7, clean_text)
        pdf_bytes = bytes(pdf.output())

        st.download_button(
            label="⬇️ Download Full Resume PDF",
            data=pdf_bytes,
            file_name=f"{st.session_state['user_name']}_Resume.pdf",
            mime="application/pdf"
        )
