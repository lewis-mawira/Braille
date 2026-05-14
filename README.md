# ⠿ BrailleSense Print Converter

A Streamlit-based assistive technology app that translates Braille ↔ English.

## Features

| Feature | Status |
|---|---|
| Image upload → Braille dot detection → English | ✅ Phase 1 |
| Braille Unicode input → English text | ✅ Phase 1 |
| English text → Braille Unicode (reverse mode) | ✅ Phase 1 |
| Export to PDF / TXT | ✅ Phase 1 |
| Audio / text-to-speech output | 🔜 Phase 2 |
| Trained CNN Braille recognition model | 🔜 Phase 2 |
| Kiswahili Braille support | 🔜 Phase 3 |
| Raspberry Pi hardware deployment | 🔜 Phase 3 |

## Setup

```bash
# Clone or download this folder
cd braillesense

# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

The app will open at `http://localhost:8501`

## Project Structure

```
braillesense/
├── app.py              # Main Streamlit UI
├── braille_engine.py   # Core translation engine
├── requirements.txt    # Python dependencies
└── README.md
```

## How It Works

### Image Scanning Pipeline
1. User uploads a photo of a Braille document
2. OpenCV preprocesses the image (grayscale, adaptive thresholding)
3. Blob detection identifies raised dot positions
4. Dots are grouped into 2×3 Braille cells geometrically
5. Cell patterns are decoded to Braille Unicode
6. Unicode characters are translated to English

> **Note:** Phase 1 image scanning works best with digital/printed Braille fonts.
> Phase 2 will add a trained CNN model for real embossed paper.

### Braille Engine
- Custom Grade 1 Braille decoder (Unicode → English)
- `pybraille` library for English → Braille Unicode conversion
- Handles capital indicators, number indicators, and punctuation

## Development Roadmap

- **Phase 1 (Now):** Web prototype — Streamlit + Python
- **Phase 2:** Train CNN model on embossed Braille images (TensorFlow/Keras)
- **Phase 3:** Port to Raspberry Pi 5 with 8MP camera + LED lighting
- **Phase 4:** Pilot testing in Kenyan special schools (KISE partnership)

## Target Users
- Special schools across Kenya
- KCSE/KCPE marking centres
- KISE (Kenya Institute of Special Education)
- Disability support NGOs
- Libraries and universities

---
Built by Special Stars Ventures · Inclusive education for Kenya 🇰🇪
