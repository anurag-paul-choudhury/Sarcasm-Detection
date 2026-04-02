# SarcasmSense — Real-Time Sarcasm Detection
**NLP Mini Project | B.Tech / MCA | Subject: Natural Language Processing**

## Topic
Real-Time Sarcasm Detection in English and Hindi with Speech and Text Input

---

## Features
- **Real-time analysis** as you type (debounced)
- **Bilingual** — English and Hindi (transliterated Hinglish)
- **Speech input** via browser microphone (Web Speech API)
- **Multi-signal detection:**
  - Sarcastic phrase matching (50+ English, 40+ Hindi phrases)
  - Punctuation patterns (!!, ..., !?)
  - Positive-negative contradiction detection
  - Sarcasm emoji analysis (🙄😒🤦😏)
  - ALL CAPS emphasis detection
  - Word repetition patterns
  - Short dismissive responses
  - Explicit markers (lol, jk, mazak)
- **Sarcasm Score** (0–100%) with confidence level
- **Analysis history** (last 6 inputs)
- Built-in example phrases to test

---

## Setup & Run

### 1. Install dependencies
```bash
pip install flask
```

### 2. Run the server
```bash
python app.py
```

### 3. Open browser
```
http://127.0.0.1:5000
```

> **Speech recognition** works best in **Google Chrome**.

---

## How It Works

### Detection Algorithm
The system uses a **rule-based NLP pipeline** with weighted scoring:

| Signal | Weight |
|--------|--------|
| Sarcastic phrase match | +25 per phrase (max 40) |
| Sarcasm punctuation | +10 per pattern (max 20) |
| Positive-negative contradiction | +20 |
| Sarcasm emoji | +15 per emoji |
| ALL CAPS words | +15 |
| Word repetition | +10 |
| Dismissive response | +15 |
| Explicit markers (lol, jk) | +10 |

### Score Thresholds
| Score | Verdict |
|-------|---------|
| ≥ 60% | 🙄 Sarcastic |
| 35–59% | 🤔 Possibly Sarcastic |
| < 35% | 😊 Sincere |

### Language Detection
Auto-detection uses Hindi marker words (hai, hain, kya, nahi, aur, etc.) to identify Hindi vs English.

---

## Project Structure
```
sarcasm_detector/
├── app.py           # Flask backend + detection engine + HTML UI
├── requirements.txt # Python dependencies
└── README.md        # This file
```

---

## Tech Stack
- **Backend:** Python 3, Flask
- **NLP:** Rule-based (phrase matching, regex, linguistic heuristics)
- **Frontend:** HTML5, CSS3, JavaScript (Vanilla)
- **Speech:** Web Speech API (browser-native)
- **Fonts:** Syne + JetBrains Mono (Google Fonts)

---

## Sample Test Inputs

### English (Sarcastic)
- "Oh great, the WiFi is down AGAIN!! Just what I needed."
- "Wow thanks SO much for cancelling at the last minute 🙄"
- "Yeah right, because that makes total sense..."

### English (Sincere)
- "Thank you for your help. I really appreciate everything."
- "The presentation went well today!"

### Hindi (Sarcastic)
- "Wah wah! Kya baat hai, genius ho tum bilkul!"
- "Haan bilkul, mera din ban gaya yaar. Shukriya bahut zyada 😒"

### Hindi (Sincere)
- "Bahut acha kaam kiya aapne. Sach mein helpful raha."
- "Dhanyawad aapka, project complete ho gaya."

---

*Mini Project — NLP Subject*
