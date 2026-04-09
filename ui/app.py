import streamlit as st
import requests
import os

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="RTI Deep Agent",
    page_icon="⚖️",
    layout="centered"
)

st.title("⚖️ RTI Deep Agent")
st.caption("Apni problem batao — RTI application ready. Free. 2 minute mein.")
st.divider()

# Session state initialize
if "stage"  not in st.session_state: st.session_state.stage  = "input"
if "result" not in st.session_state: st.session_state.result = {}
if "input"  not in st.session_state: st.session_state.input  = {}

# ========================
# STAGE 1 — Input
# ========================
if st.session_state.stage == "input":

    st.subheader("Apni situation batao")

    user_query = st.text_area(
        "Kya jaanna chahte ho?",
        placeholder="e.g. Shree Industries Pvt Ltd ne August 2024 se salary nahi di, ward 15 ki road nahi bani",
        height=120
    )
    col1, col2 = st.columns(2)
    with col1:
        user_name = st.text_input("Poora naam", placeholder="Umesh Agade")
    with col2:
        st.text_input("Shahar", value="Nagpur", disabled=True)

    user_address = st.text_input(
        "Address",
        placeholder="25, Civil Lines, Nagpur - 440001"
    )

    if st.button("RTI Banao →", type="primary", use_container_width=True):
        if not user_query.strip():
            st.error("Query likhna zaroori hai!")
        elif not user_name.strip():
            st.error("Naam likhna zaroori hai!")
        elif not user_address.strip():
            st.error("Address likhna zaroori hai!")
        else:
            st.session_state.stage = "processing"
            st.session_state.input = {
                "user_query":   user_query,
                "user_name":    user_name,
                "user_address": user_address,
            }
            st.rerun()

# ========================
# STAGE 2 — Processing
# ========================
elif st.session_state.stage == "processing":

    with st.spinner("Agent research kar raha hai... (30-40 seconds)"):
        try:
            inp = st.session_state.input
            response = requests.post(
                f"{API_URL}/chat",
                json={
                    "user_query":   inp["user_query"],
                    "user_name":    inp["user_name"],
                    "user_address": inp["user_address"],
                },
                timeout=120
            )

            if response.status_code == 200:
                st.session_state.result = response.json()
                # Missing info hai toh gaps stage pe jao
                if st.session_state.result.get("missing_info"):
                    st.session_state.stage = "gaps"
                else:
                    st.session_state.stage = "output"
            else:
                detail = response.json().get('detail', 'Unknown error')
                st.error(f"API Error {response.status_code}: {detail}")
                st.session_state.stage = "input"

        except requests.exceptions.ConnectionError:
            st.error("FastAPI server nahi chal raha!")
            st.code("uvicorn api.main:app --port 8000", language="bash")
            st.session_state.stage = "input"
        except Exception as e:
            st.error(f"Error: {e}")
            st.session_state.stage = "input"

    st.rerun()

# ========================
# STAGE 3 — Gaps fill karo
# ========================
elif st.session_state.stage == "gaps":

    result   = st.session_state.result
    missing  = result.get("missing_info", [])
    category = result.get("rti_category", "")

    st.warning(f"Kuch aur information chahiye — {category.replace('_',' ').title()} case ke liye")
    st.info("Inke bina RTI application strong nahi hogi:")

    with st.form("gap_form"):
        answers = {}
        for i, gap in enumerate(missing):
            answers[gap] = st.text_input(
                f"❓ {gap}",
                key=f"gap_{i}",
                placeholder="Yahan likho..."
            )

        submitted = st.form_submit_button(
            "Submit & RTI Generate Karo →",
            type="primary",
            use_container_width=True
        )

    if submitted:
        # Answers validate karo — empty nahi hone chahiye
        empty = [gap for gap, ans in answers.items() if not ans.strip()]
        if empty:
            st.error(f"Yeh fill karna zaroori hai: {', '.join(empty[:2])}")
        else:
            # Answers original query mein add karo
            extra_info = ". ".join([
                f"{ans.strip()}"
                for ans in answers.values()
                if ans.strip()
            ])
            updated_query = (
                st.session_state.input["user_query"]
                + ". "
                + extra_info
            )
            st.session_state.input["user_query"] = updated_query
            st.session_state.stage  = "processing"
            st.session_state.result = {}
            st.rerun()

    st.divider()
    if st.button("← Wapas jao", use_container_width=True):
        st.session_state.stage  = "input"
        st.session_state.result = {}
        st.rerun()

# ========================
# STAGE 4 — Output
# ========================
elif st.session_state.stage == "output":

    result = st.session_state.result
    draft  = result.get("draft_application", "")

    if not draft:
        st.error("Draft generate nahi hua. Dobara try karo.")
        if st.button("← Wapas jao"):
            st.session_state.stage  = "input"
            st.session_state.result = {}
            st.rerun()
    else:
        st.success("✅ RTI Application Ready!")

        # Info pills
        col1, col2, col3 = st.columns(3)
        with col1:
            cat = result.get("rti_category", "").replace("_", " ").title()
            st.info(f"📂 {cat}")
        with col2:
            dept = result.get("target_department", "")
            st.info(f"📍 {dept[:22]}...")
        with col3:
            st.info("💰 Filing: FREE")

        # Hindi summary
        if result.get("draft_hindi_summary"):
            st.markdown(f"> {result['draft_hindi_summary']}")

        st.divider()

        # Draft
        st.subheader("📄 RTI Application")
        st.text_area(
            "Copy karke print karo",
            draft,
            height=500,
            label_visibility="collapsed"
        )

        st.download_button(
            label="⬇️ Download .txt",
            data=draft,
            file_name=f"RTI_{result.get('rti_category','app')}_{result.get('case_id','')}.txt",
            mime="text/plain",
            use_container_width=True
        )

        st.divider()
        st.subheader("📋 Aage kya karein?")
        st.markdown(f"""
        1. **Print karo** ya Speed Post se bhejo
        2. **Fee** — ₹10 postal order / demand draft (BPL card holders ke liye free)
        3. **PIO address:** `{result.get('pio_address', 'Department office')}`
        4. **30 din** wait karo — reply aani chahiye (RTI Act S.7)
        5. **Reply nahi aai?** — First Appeal Section 19(1) file karo
        """)

        st.divider()
        st.subheader("⭐ Helpful laga?")
        rating = st.slider("Rating do", 1, 5, 4)
        feedback_text = st.text_input(
            "Kuch aur bolna hai? (optional)",
            placeholder="e.g. Company ka naam aur poochha hota..."
        )

        col1, col2 = st.columns(2)
        with col1:
            if st.button("Submit Feedback", use_container_width=True):
                try:
                    requests.post(
                        f"{API_URL}/feedback",
                        json={
                            "case_id":       result.get("case_id", ""),
                            "rating":        rating,
                            "feedback_text": feedback_text,
                        },
                        timeout=10
                    )
                    st.success("Shukriya! Feedback save ho gaya.")
                except Exception:
                    st.warning("Feedback save nahi hua — but RTI ready hai!")

        with col2:
            if st.button("🔄 Naya RTI Banao", use_container_width=True):
                st.session_state.stage  = "input"
                st.session_state.result = {}
                st.session_state.input  = {}
                st.rerun()