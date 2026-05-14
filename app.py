"""
BrailleSense Print Converter
Streamlit App — Braille ↔ English translation with image scanning
"""

import streamlit as st
import pybraille
from PIL import Image
import io
import time

from braille_engine import (
    braille_unicode_to_english,
    english_to_braille,
    image_to_braille_text,
    text_to_pdf_bytes,
    image_to_bytes,
)

# ─── Page Config ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="BrailleSense Print Converter",
    page_icon="⠿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ──────────────────────────────────────────────────────────────

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Space Grotesk', sans-serif;
}

/* Background */
.stApp {
    background: linear-gradient(135deg, #0d1117 0%, #161b22 50%, #0d1117 100%);
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0d1117;
    border-right: 1px solid #21262d;
}

/* Header banner */
.bs-header {
    background: linear-gradient(90deg, #1f6feb 0%, #388bfd 100%);
    border-radius: 12px;
    padding: 28px 32px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 16px;
}
.bs-header-title {
    font-size: 2rem;
    font-weight: 700;
    color: #ffffff;
    margin: 0;
    line-height: 1.1;
}
.bs-header-sub {
    color: #cae8ff;
    font-size: 0.95rem;
    margin: 4px 0 0 0;
}
.bs-braille-logo {
    font-size: 3rem;
    opacity: 0.9;
}

/* Metric cards */
.bs-metric {
    background: #161b22;
    border: 1px solid #21262d;
    border-radius: 10px;
    padding: 16px 20px;
    text-align: center;
}
.bs-metric-val {
    font-size: 2rem;
    font-weight: 700;
    color: #388bfd;
    font-family: 'JetBrains Mono', monospace;
}
.bs-metric-label {
    color: #8b949e;
    font-size: 0.8rem;
    margin-top: 4px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

/* Output box */
.bs-output {
    background: #161b22;
    border: 1px solid #30363d;
    border-left: 4px solid #388bfd;
    border-radius: 8px;
    padding: 20px 24px;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.05rem;
    color: #e6edf3;
    min-height: 80px;
    line-height: 1.7;
    white-space: pre-wrap;
    word-break: break-word;
}

/* Braille display */
.bs-braille {
    background: #0d1117;
    border: 1px solid #30363d;
    border-left: 4px solid #3fb950;
    border-radius: 8px;
    padding: 20px 24px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.8rem;
    color: #3fb950;
    letter-spacing: 0.15em;
    min-height: 60px;
    word-break: break-all;
}

/* Status badge */
.bs-badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
.bs-badge-blue  { background: #1f6feb33; color: #58a6ff; border: 1px solid #1f6feb; }
.bs-badge-green { background: #23863633; color: #3fb950; border: 1px solid #238636; }
.bs-badge-gold  { background: #bb800933; color: #d29922; border: 1px solid #bb8009; }

/* Section headers */
.bs-section {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #8b949e;
    margin: 20px 0 8px 0;
    display: flex;
    align-items: center;
    gap: 8px;
}

/* Info panel */
.bs-info {
    background: #161b22;
    border: 1px solid #21262d;
    border-radius: 8px;
    padding: 12px 16px;
    color: #8b949e;
    font-size: 0.85rem;
    line-height: 1.5;
}

/* Tabs override */
.stTabs [data-baseweb="tab-list"] {
    gap: 0;
    background: #161b22;
    border-radius: 8px;
    padding: 4px;
    border: 1px solid #21262d;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 6px;
    color: #8b949e;
    font-weight: 500;
    padding: 8px 20px;
}
.stTabs [aria-selected="true"] {
    background: #1f6feb !important;
    color: #ffffff !important;
}

/* Buttons */
.stButton > button {
    background: #1f6feb;
    color: white;
    border: none;
    border-radius: 8px;
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 600;
    padding: 10px 24px;
    transition: all 0.2s;
}
.stButton > button:hover {
    background: #388bfd;
    transform: translateY(-1px);
    box-shadow: 0 4px 12px #1f6feb44;
}

/* Text inputs */
.stTextArea textarea, .stTextInput input {
    background: #0d1117 !important;
    border: 1px solid #30363d !important;
    border-radius: 8px !important;
    color: #e6edf3 !important;
    font-family: 'Space Grotesk', sans-serif !important;
}
.stTextArea textarea:focus, .stTextInput input:focus {
    border-color: #1f6feb !important;
    box-shadow: 0 0 0 3px #1f6feb22 !important;
}

/* File uploader */
.stFileUploader > div {
    background: #161b22 !important;
    border: 2px dashed #30363d !important;
    border-radius: 12px !important;
}
.stFileUploader > div:hover {
    border-color: #1f6feb !important;
}

/* Divider */
hr { border-color: #21262d; }

/* Success/info/warning */
.stAlert {
    border-radius: 8px !important;
}

/* Hide Streamlit branding */
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ─── Session State ────────────────────────────────────────────────────────────

if "scan_history" not in st.session_state:
    st.session_state.scan_history = []
if "total_chars" not in st.session_state:
    st.session_state.total_chars = 0
if "total_scans" not in st.session_state:
    st.session_state.total_scans = 0


# ─── Sidebar ─────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("""
    <div style='padding: 16px 0 8px 0;'>
        <div style='font-size:1.4rem; font-weight:700; color:#e6edf3;'>⠿ BrailleSense</div>
        <div style='color:#8b949e; font-size:0.8rem; margin-top:2px;'>Print Converter v0.1</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("""
    <div class='bs-section'>📊 Session Stats</div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"""
        <div class='bs-metric'>
            <div class='bs-metric-val'>{st.session_state.total_scans}</div>
            <div class='bs-metric-label'>Scans</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class='bs-metric'>
            <div class='bs-metric-val'>{st.session_state.total_chars}</div>
            <div class='bs-metric-label'>Chars</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("""
    <div class='bs-section'>⚙️ Settings</div>
    """, unsafe_allow_html=True)

    language = st.selectbox(
        "Braille Standard",
        ["English Grade 1 (Basic)", "English Grade 2 (Contracted)", "Kiswahili (coming soon)"],
        index=0,
    )
    voice_output = st.toggle("🔊 Audio Output", value=False, disabled=True,
                              help="Text-to-speech coming in next phase")
    export_format = st.selectbox("Export Format", ["PDF", "TXT", "Both"])

    st.markdown("---")

    st.markdown("""
    <div class='bs-section'>📋 Recent Translations</div>
    """, unsafe_allow_html=True)

    if st.session_state.scan_history:
        for i, entry in enumerate(reversed(st.session_state.scan_history[-5:])):
            st.markdown(f"""
            <div class='bs-info' style='margin-bottom:6px;'>
                <span class='bs-badge bs-badge-blue'>{entry['mode']}</span>
                <div style='margin-top:6px; color:#e6edf3; font-size:0.85rem;'>
                    {entry['preview']}
                </div>
            </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class='bs-info'>No translations yet. Start scanning above.</div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("""
    <div class='bs-info'>
        <strong style='color:#e6edf3;'>BrailleSense Print Converter</strong><br>
        Built for Kenya's special schools, KISE, and disability support organizations.<br><br>
        <span class='bs-badge bs-badge-gold'>Prototype</span>
        &nbsp;
        <span class='bs-badge bs-badge-blue'>Phase 1</span>
    </div>
    """, unsafe_allow_html=True)


# ─── Header ──────────────────────────────────────────────────────────────────

st.markdown("""
<div class='bs-header'>
    <div class='bs-braille-logo'>⠿</div>
    <div>
        <p class='bs-header-title'>BrailleSense Print Converter</p>
        <p class='bs-header-sub'>
            Scan Braille documents &nbsp;·&nbsp; Translate to English &nbsp;·&nbsp; Export or listen
        </p>
    </div>
</div>
""", unsafe_allow_html=True)


# ─── Main Tabs ────────────────────────────────────────────────────────────────

tab1, tab2, tab3, tab4 = st.tabs([
    "📸  Image → English",
    "⠿  Braille → English",
    "🔤  English → Braille",
    "ℹ️  About",
])


# ════════════════════════════════════════════════════════════════════════════
# TAB 1: IMAGE → ENGLISH
# ════════════════════════════════════════════════════════════════════════════

with tab1:
    st.markdown("""
    <div class='bs-info' style='margin-bottom:16px;'>
        📷 <strong>Image Scanning</strong> — Upload a photo of a Braille document. 
        The device camera, a smartphone, or a flatbed scanner all work well. 
        Good lighting and a flat surface give the best results.
    </div>
    """, unsafe_allow_html=True)

    uploaded = st.file_uploader(
        "Upload Braille document image",
        type=["png", "jpg", "jpeg", "bmp", "tiff"],
        label_visibility="collapsed",
    )

    if uploaded:
        col_img, col_result = st.columns([1, 1], gap="large")

        with col_img:
            st.markdown("<div class='bs-section'>📄 Original Image</div>", unsafe_allow_html=True)
            pil_img = Image.open(uploaded)
            st.image(pil_img, use_container_width=True, caption="Uploaded Braille document")

            st.markdown(f"""
            <div class='bs-info' style='margin-top:8px;'>
                Resolution: <strong style='color:#e6edf3;'>{pil_img.width} × {pil_img.height}px</strong><br>
                Mode: <strong style='color:#e6edf3;'>{pil_img.mode}</strong><br>
                File: <strong style='color:#e6edf3;'>{uploaded.name}</strong>
            </div>""", unsafe_allow_html=True)

        with col_result:
            st.markdown("<div class='bs-section'>🔍 Detection & Translation</div>", unsafe_allow_html=True)

            with st.spinner("Scanning Braille dots..."):
                time.sleep(0.4)  # brief visual pause for UX
                translated, annotated_img, dot_count = image_to_braille_text(pil_img)

            st.image(annotated_img, use_container_width=True, caption="Detected dot positions")

            st.markdown(f"""
            <div style='display:flex; gap:8px; margin:12px 0 8px;'>
                <span class='bs-badge bs-badge-green'>✓ Scan complete</span>
                <span class='bs-badge bs-badge-blue'>{dot_count} dots detected</span>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<div class='bs-section'>📝 Translated Text</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='bs-output'>{translated}</div>", unsafe_allow_html=True)

        if translated and not translated.startswith("[No"):
            # Update stats
            st.session_state.total_scans += 1
            st.session_state.total_chars += len(translated)
            preview = translated[:60] + "..." if len(translated) > 60 else translated
            st.session_state.scan_history.append({"mode": "Image", "preview": preview})

            # Export
            st.markdown("<div class='bs-section'>⬇️ Export</div>", unsafe_allow_html=True)
            ec1, ec2, ec3 = st.columns(3)

            with ec1:
                pdf_bytes = text_to_pdf_bytes(translated, "BrailleSense Translation")
                st.download_button(
                    "📄 Download PDF",
                    data=pdf_bytes,
                    file_name="braillesense_translation.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            with ec2:
                st.download_button(
                    "📃 Download TXT",
                    data=translated,
                    file_name="braillesense_translation.txt",
                    mime="text/plain",
                    use_container_width=True,
                )
            with ec3:
                ann_bytes = image_to_bytes(annotated_img)
                st.download_button(
                    "🖼️ Annotated Image",
                    data=ann_bytes,
                    file_name="braillesense_annotated.png",
                    mime="image/png",
                    use_container_width=True,
                )
        else:
            st.info("💡 **Tips for better results:** Use good lighting, keep the paper flat, ensure dots are in focus. For best results, use a printed Braille font image to test the pipeline.")

    else:
        # Demo placeholder
        st.markdown("""
        <div style='text-align:center; padding:60px 20px; border:2px dashed #30363d; border-radius:12px; margin-top:12px;'>
            <div style='font-size:3rem; margin-bottom:12px;'>📸</div>
            <div style='color:#e6edf3; font-size:1.1rem; font-weight:600; margin-bottom:8px;'>
                Upload a Braille document image to begin
            </div>
            <div style='color:#8b949e; font-size:0.9rem;'>
                Supports PNG, JPG, BMP, TIFF &nbsp;·&nbsp; Camera photos & scans work great
            </div>
        </div>
        """, unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 2: BRAILLE UNICODE → ENGLISH
# ════════════════════════════════════════════════════════════════════════════

with tab2:
    st.markdown("""
    <div class='bs-info' style='margin-bottom:16px;'>
        ⠿ <strong>Braille Unicode Input</strong> — Paste Braille Unicode characters directly 
        (from a Braille keyboard, phone app, or digital document). The engine decodes the dot 
        patterns and returns the English equivalent.
    </div>
    """, unsafe_allow_html=True)

    col_in, col_out = st.columns(2, gap="large")

    with col_in:
        st.markdown("<div class='bs-section'>⠿ Braille Unicode Input</div>", unsafe_allow_html=True)

        # Sample inputs
        samples = {
            "Hello World": "⠠⠓⠑⠇⠇⠕ ⠠⠺⠕⠗⠇⠙",
            "Kenya": "⠠⠅⠑⠝⠽⠁",
            "Education for all": "⠠⠑⠙⠥⠉⠁⠞⠊⠕⠝ ⠋⠕⠗ ⠁⠇⠇",
        }

        selected_sample = st.selectbox(
            "Quick samples",
            ["— choose a sample —"] + list(samples.keys()),
            label_visibility="visible",
        )

        default_val = samples.get(selected_sample, "")
        braille_input = st.text_area(
            "Paste Braille Unicode here",
            value=default_val,
            height=140,
            placeholder="⠠⠓⠑⠇⠇⠕ ⠠⠺⠕⠗⠇⠙",
            label_visibility="collapsed",
        )

        translate_btn = st.button("🔄 Translate to English", use_container_width=True, key="bt2")

    with col_out:
        st.markdown("<div class='bs-section'>📝 English Translation</div>", unsafe_allow_html=True)

        if translate_btn and braille_input.strip():
            with st.spinner("Translating..."):
                time.sleep(0.2)
                result = braille_unicode_to_english(braille_input.strip())

            st.markdown(f"<div class='bs-output'>{result}</div>", unsafe_allow_html=True)

            if result:
                st.session_state.total_scans += 1
                st.session_state.total_chars += len(result)
                preview = result[:60] + "..." if len(result) > 60 else result
                st.session_state.scan_history.append({"mode": "Braille→EN", "preview": preview})

                st.markdown("<div class='bs-section'>⬇️ Export</div>", unsafe_allow_html=True)
                col_e1, col_e2 = st.columns(2)
                with col_e1:
                    pdf_b = text_to_pdf_bytes(result)
                    st.download_button("📄 PDF", pdf_b, "translation.pdf", "application/pdf",
                                       use_container_width=True)
                with col_e2:
                    st.download_button("📃 TXT", result, "translation.txt", "text/plain",
                                       use_container_width=True)
        elif translate_btn:
            st.warning("Please enter some Braille text first.")
        else:
            st.markdown("""
            <div style='text-align:center; padding:40px; color:#8b949e;'>
                <div style='font-size:2rem;'>⠿</div>
                <div style='margin-top:8px;'>Translation will appear here</div>
            </div>
            """, unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 3: ENGLISH → BRAILLE
# ════════════════════════════════════════════════════════════════════════════

with tab3:
    st.markdown("""
    <div class='bs-info' style='margin-bottom:16px;'>
        🔤 <strong>Reverse Mode</strong> — Type or paste English text and get the Braille 
        Unicode representation instantly. Useful for teachers preparing materials, 
        or for verifying translations.
    </div>
    """, unsafe_allow_html=True)

    col_en, col_br = st.columns(2, gap="large")

    with col_en:
        st.markdown("<div class='bs-section'>🔤 English Input</div>", unsafe_allow_html=True)

        english_input = st.text_area(
            "Type English text",
            height=180,
            placeholder="Type anything here...\ne.g. Kenya's special schools serve thousands of students.",
            label_visibility="collapsed",
        )

        c1, c2 = st.columns(2)
        with c1:
            reverse_btn = st.button("⠿ Convert to Braille", use_container_width=True, key="br3")
        with c2:
            if st.button("🗑 Clear", use_container_width=True, key="cl3"):
                english_input = ""

    with col_br:
        st.markdown("<div class='bs-section'>⠿ Braille Output</div>", unsafe_allow_html=True)

        if reverse_btn and english_input.strip():
            with st.spinner("Converting..."):
                time.sleep(0.2)
                braille_out = english_to_braille(english_input.strip())

            st.markdown(f"<div class='bs-braille'>{braille_out}</div>", unsafe_allow_html=True)

            char_count = len(english_input.strip())
            braille_count = len(braille_out)
            st.markdown(f"""
            <div style='display:flex; gap:8px; margin-top:10px;'>
                <span class='bs-badge bs-badge-green'>✓ Converted</span>
                <span class='bs-badge bs-badge-blue'>{char_count} chars → {braille_count} Braille symbols</span>
            </div>""", unsafe_allow_html=True)

            st.session_state.total_scans += 1
            st.session_state.total_chars += char_count
            preview = english_input[:60] + "..." if len(english_input) > 60 else english_input
            st.session_state.scan_history.append({"mode": "EN→Braille", "preview": preview})

            st.markdown("<div class='bs-section'>⬇️ Export</div>", unsafe_allow_html=True)
            col_e1, col_e2 = st.columns(2)
            with col_e1:
                pdf_b = text_to_pdf_bytes(braille_out, "Braille Output — BrailleSense")
                st.download_button("📄 PDF", pdf_b, "braille_output.pdf", "application/pdf",
                                   use_container_width=True)
            with col_e2:
                st.download_button("📃 TXT", braille_out, "braille_output.txt", "text/plain",
                                   use_container_width=True)

        elif reverse_btn:
            st.warning("Please enter some text first.")
        else:
            st.markdown("""
            <div style='text-align:center; padding:40px; color:#8b949e;'>
                <div style='font-size:2rem;'>🔤</div>
                <div style='margin-top:8px;'>Braille output will appear here</div>
            </div>""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 4: ABOUT
# ════════════════════════════════════════════════════════════════════════════

with tab4:
    c1, c2 = st.columns([3, 2], gap="large")

    with c1:
        st.markdown("""
        <div style='color:#e6edf3;'>

        <h3 style='color:#388bfd; margin-top:0;'>About BrailleSense</h3>
        
        <p>BrailleSense Print Converter is an assistive technology prototype 
        built to bridge the communication gap between Braille readers and sighted 
        individuals across Kenya and the wider African region.</p>

        <h4 style='color:#3fb950;'>🎯 Target Impact</h4>
        <ul>
            <li>Special schools (KISE-registered institutions)</li>
            <li>KCSE/KCPE marking centres</li>
            <li>Universities and inclusive education programmes</li>
            <li>Libraries and disability support NGOs</li>
        </ul>

        <h4 style='color:#3fb950;'>🛠 Technology Stack</h4>
        <ul>
            <li><strong>Image Processing:</strong> OpenCV (dot detection, thresholding)</li>
            <li><strong>Braille Engine:</strong> pybraille + custom Grade 1 decoder</li>
            <li><strong>UI:</strong> Streamlit (Python)</li>
            <li><strong>Export:</strong> FPDF2 (PDF generation)</li>
            <li><strong>Hardware target:</strong> Raspberry Pi 5 + 8MP camera</li>
        </ul>

        <h4 style='color:#3fb950;'>📅 Development Phases</h4>
        <ol>
            <li><span class='bs-badge bs-badge-green'>Current</span> &nbsp;Mobile/web prototype — Python + Streamlit</li>
            <li><span class='bs-badge bs-badge-blue'>Next</span> &nbsp;Train Braille recognition AI (TensorFlow/CNN)</li>
            <li><span class='bs-badge bs-badge-gold'>Planned</span> &nbsp;Portable hardware device (RPi 5)</li>
            <li><span class='bs-badge bs-badge-gold'>Planned</span> &nbsp;Pilot in Kenyan special schools</li>
        </ol>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class='bs-info' style='margin-bottom:12px;'>
            <strong style='color:#388bfd; font-size:1rem;'>⠿ Braille Quick Reference</strong><br><br>
            <span style='font-family:monospace; font-size:1.1rem; color:#3fb950;'>⠁⠃⠉⠙⠑</span>
            &nbsp;= a b c d e<br>
            <span style='font-family:monospace; font-size:1.1rem; color:#3fb950;'>⠋⠛⠓⠊⠚</span>
            &nbsp;= f g h i j<br>
            <span style='font-family:monospace; font-size:1.1rem; color:#3fb950;'>⠅⠇⠍⠝⠕</span>
            &nbsp;= k l m n o<br>
            <span style='font-family:monospace; font-size:1.1rem; color:#3fb950;'>⠏⠟⠗⠎⠞</span>
            &nbsp;= p q r s t<br>
            <span style='font-family:monospace; font-size:1.1rem; color:#3fb950;'>⠥⠧⠺⠭⠽⠵</span>
            &nbsp;= u v w x y z<br><br>
            <span style='color:#8b949e; font-size:0.8rem;'>
                ⠠ = Capital indicator<br>
                ⠼ = Number indicator<br>
                ⠀ = Space
            </span>
        </div>

        <div class='bs-info'>
            <strong style='color:#d29922;'>⚠️ Current Limitations</strong><br><br>
            <ul style='color:#8b949e; padding-left:16px; margin:0;'>
                <li>Image scan works best on digital/printed Braille fonts</li>
                <li>Physical embossed paper needs better lighting and dot spacing</li>
                <li>Grade 2 contracted Braille not yet supported</li>
                <li>Audio output coming in Phase 2</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class='bs-info' style='margin-top:12px;'>
            <strong style='color:#e6edf3;'>Special Stars Ventures</strong><br>
            <span style='color:#8b949e; font-size:0.85rem;'>
                Aligned with Kenya's assistive technology goals.<br>
                Built with ❤️ for inclusive education.
            </span>
        </div>
        """, unsafe_allow_html=True)
