from flask import Flask, request, jsonify, render_template_string
import re
from collections import defaultdict

app = Flask(__name__)

# ══════════════════════════════════════════════════════════════════
#  SARCASM KNOWLEDGE BASE  (v2 — Contextual NLP)
# ══════════════════════════════════════════════════════════════════

# ── 1. EXPLICIT SARCASM PHRASES (EN) ─────────────────────────────
ENGLISH_SARCASM_PHRASES = [
    "oh great", "yeah right", "sure thing", "oh really", "wow thanks",
    "oh wow", "how wonderful", "how lovely", "how nice", "how great",
    "how amazing", "oh perfect", "just perfect", "just great",
    "just wonderful", "because that makes sense", "that makes total sense",
    "as if", "dream on", "oh sure", "what a surprise", "what a shock",
    "what a shocker", "brilliant idea", "genius idea", "wonderful idea",
    "thanks a lot", "thanks so much", "really helpful", "best day ever",
    "love my life", "so much fun", "wow really", "must be nice",
    "lucky you", "good for you", "great timing", "perfect timing",
    "how convenient", "oh how shocking", "color me surprised",
    "totally unexpected", "well that's just great",
    "just what i needed", "exactly what i needed",
    "couldn't be better", "couldn't be happier",
    "this is fine", "everything is fine", "nothing to worry about",
    "not like i needed that", "not like it matters",
    "why would i mind", "because why not",
    "of course it did", "of course it would",
    "what could go wrong", "what could possibly go wrong",
    "yeah that makes sense", "totally makes sense",
    "super helpful", "very helpful", "so helpful",
    "very useful", "super useful", "extremely useful",
    "wow so useful", "very impressive",
    "thanks captain obvious", "thanks sherlock",
    "as expected", "just as expected", "no surprises there",
    "like clockwork", "right on cue",
    "couldn't have planned it better",
]

# ── 2. EXPLICIT SARCASM PHRASES (HI) ─────────────────────────────
HINDI_SARCASM_PHRASES = [
    "wah wah", "kya baat hai", "bahut khoob", "acha ji",
    "haan bilkul", "zaroor zaroor", "kyun nahi",
    "bilkul sahi", "ekdum sahi", "sahi kaha",
    "bahut acha", "bohot acha", "bahut badhiya",
    "kya idea hai", "zabardast idea", "shaandaar",
    "waah waah", "kya kehna", "kya hi kehna",
    "haan haan", "ji bilkul", "ji zaroor",
    "maan gaye tumhe", "maan gaye aapko",
    "koi nahi hoga tumse behtar", "tumse acha koi nahi",
    "kya soch hai", "bohot badi baat", "kya baat keh di",
    "shukriya bahut zyada", "dhanyawad bahut zyada",
    "kitna acha kiya", "bahut hi acha kiya",
    "pehli baar dekha aisa", "bade kaam ki baat",
    "toh theek hai", "jo aap kaho",
    "duniya mein sab theek hai", "sab achha hai",
    "mera din ban gaya", "zindagi ban gayi",
    "kise pata tha", "ajeeb baat",
    "genius ho tum", "bahut smart ho",
    "bilkul sahi kaha", "haan ji zaroor",
    "bahut zyada helpful", "bohot zyada acha",
    "kya hi baat", "kya hi kehna aapka",
    "pata hi nahi tha", "kaun jaanta tha",
    "exactly yahi chahiye tha", "yahi toh chahiye tha",
    "aur kya chahiye", "ekdum perfect",
    "kya timing hai", "kya coincidence hai",
    "wah bhai wah", "bhai wah", "yaar wah",
]

# ── 3. STRONG POSITIVE WORDS (sentiment openers) ─────────────────
STRONG_POSITIVE_WORDS = {
    "great", "perfect", "wonderful", "fantastic", "amazing", "brilliant",
    "excellent", "superb", "awesome", "terrific", "outstanding", "lovely",
    "beautiful", "nice", "cool", "splendid", "magnificent", "glorious",
    "marvelous", "phenomenal", "spectacular", "incredible", "unbelievable",
    "ideal", "flawless", "impeccable", "stunning", "impressive", "delightful",
    "charming", "pleasant", "enjoyable", "fabulous", "extraordinary",
    "convenient", "helpful", "useful", "handy", "lucky", "fortunate",
}

# ── 4. BAD SITUATION WORDS ────────────────────────────────────────
STRONG_NEGATIVE_WORDS = {
    # Failure/damage
    "died", "dead", "broken", "broke", "crashed", "failed", "fail",
    "error", "disaster", "catastrophe", "mess", "chaos", "nightmare",
    # Loss
    "lost", "missing", "stolen", "ruined", "destroyed", "wasted",
    "burned", "flooded", "leaked", "spilled", "dropped",
    # Timing pain
    "late", "cancelled", "missed", "forgot", "forgotten", "overdue",
    "behind", "stuck", "trapped", "locked", "delayed",
    # Physical/emotion
    "hurt", "injured", "sick", "ill", "tired", "exhausted", "stressed",
    "annoyed", "disappointed", "embarrassed", "humiliated", "upset",
    "angry", "frustrated", "depressed", "anxious", "worried",
    # Need/urgency
    "needed", "critical", "urgent", "emergency", "desperate", "helpless",
    "stranded", "alone",
    # External bad events
    "raining", "storm", "flood", "earthquake", "accident", "fire",
    "traffic", "rejection", "rejected", "denied", "blocked",
    # Work/school
    "fired", "expelled", "flunked", "cheated", "scammed", "betrayed",
    # Money
    "bankrupt", "debt", "fine", "penalty",
    # Tech
    "frozen", "disconnected", "unresponsive", "overheated", "slow",
    # Explicit negative adjectives
    "terrible", "horrible", "awful", "dreadful", "disgusting",
    "pathetic", "absurd", "ridiculous", "pointless", "useless",
    "hopeless", "worthless",
}

# ── 5. CONTEXTUAL INCONGRUITY PATTERNS (Regex) ───────────────────
# Core innovation: positive opener + bad situation = sarcasm
INCONGRUITY_PATTERNS = [
    # "Great, my X died/broke/failed/crashed/lost..."
    r'\b(great|perfect|wonderful|fantastic|amazing|brilliant|excellent|awesome|nice|cool|lovely|fine|good|splendid)\b[,!.]*\s+.{0,60}\b(died|broke|broken|crashed|failed|fail|lost|ruined|stuck|missed|cancelled|late|dead|frozen|disconnected|spilled|dropped|flooded|burned)\b',
    # "Wonderful/Perfect, the X [bad thing]"
    r'\b(wonderful|perfect|great|amazing|brilliant)\b[,.]?\s+(the|my|our|your|his|her|their)\b.{0,40}\b(died|crashed|failed|broke|cancelled|missed|lost|ruined|stuck|late)\b',
    # "Oh X, right when I needed it"
    r'\b(great|perfect|wonderful|oh|wow|nice|brilliant|fantastic)\b.{0,40}\b(right when|just when|exactly when|when i needed|when we needed|when they needed)\b',
    # "Lovely/Great, it's [bad weather/situation]"
    r'\b(lovely|great|perfect|wonderful|amazing)\b[,.]?\s+(it\'?s?|its)\s+(raining|storming|flooding|broken|crashed|late|cancelled|delayed|terrible|awful)\b',
    # "couldn't be better/more perfect" (sarcastic)
    r"\bcouldn'?t be (better|worse|more perfect|more helpful|more convenient)\b",
    # Positive + "again" / "as always"  (implies repeated bad thing)
    r'\b(great|perfect|wonderful|amazing|awesome|nice|brilliant|fantastic)\b.{0,60}\b(again|as always|like always|every single time|every time|always happens|like clockwork)\b',
    # "Thanks" sarcastic + bad event
    r'\bthanks?\b.{0,40}\b(ruined|broke|destroyed|cancelled|missed|lost|failed|died|killed|crashed)\b',
    # "Love how" + negative
    r'\blove how\b.{0,70}\b(never|always|every time|can\'t|won\'t|doesn\'t|failed|broke|ruined|dies|crashes)\b',
    # "I love it when" + bad thing
    r'\bi (love|like|enjoy|appreciate) (it |this )?(when|how)\b.{0,60}\b(never|always|can\'t|won\'t|fail|broke|die|crash|stuck|delayed|cancelled)\b',
    # "Convenient" + timing / tech problem
    r'\b(convenient|helpful|handy|great|perfect|amazing|wonderful)\b.{0,50}\b(battery|signal|wifi|internet|connection|data)\b.{0,30}\b(died|dead|low|gone|no|lost|out|drained|empty)\b',
    # "Right on time / perfect timing" + negative
    r'\b(right on time|just in time|perfect timing|great timing|convenient)\b.{0,40}\b(not|never|fail|broke|crash|die|rain|storm|cancelled|delayed)\b',
    # "What a [positive] [negative situation]"
    r'\bwhat a (great|wonderful|amazing|fantastic|perfect|brilliant|lovely)\b.{0,40}\b(mess|disaster|failure|mistake|day|situation|time|way to)\b',
    # "Nothing better than [bad thing]"
    r'\bnothing (better|like) than\b.{0,50}\b(fail|broke|crash|dead|stuck|waiting|losing|missing|being|having)\b',
    # Positive + "of course" (resigned sarcasm)
    r'\b(great|perfect|of course|naturally|obviously)\b[,.]?\s+(it|this|that|my|the)\b.{0,40}\b(happened|occurred|failed|broke|crashed|died|cancelled|missed)\b',
    # "Best X ever" + bad event near it
    r'\b(best|greatest|most amazing|most wonderful).{0,30}(day|moment|thing|experience|news|idea|time).{0,20}(ever|of my life)\b',
]

HINDI_INCONGRUITY_PATTERNS = [
    r'\b(acha|accha|badhiya|shandar|mast|zabardast|wah|waah)\b.{0,60}\b(kharab|tuta|fail|band|nahi chala|problem|dikkat|crash|late|cancel|miss|bimar)\b',
    r'\b(bilkul|ekdum|perfect|kya)\b.{0,30}\b(timing|coincidence|baat)\b.{0,30}\b(nahi|mat|bekar|ganda|kharab|problem|dikkat)\b',
    r'\b(kitna|bahut|bohot)\b.{0,20}\b(acha|badhiya|shandar)\b.{0,40}\b(nahi|problem|dikkat|kharab|fail|tuta|band)\b',
    r'\b(wah|waah)\b.{0,20}\b(timing|coincidence|din|waqt)\b',
]

# ── 6. IRONY STRUCTURES ───────────────────────────────────────────
IRONY_PATTERNS = [
    r'\bi (love|enjoy|adore|like) (when )?.{0,40}(fail|broke|crash|die|rain|traffic|wait|stuck|annoying|ruin|goes wrong|doesn\'t work)\b',
    r'\bmy (favorite|favourite|best loved) (part|thing|moment).{0,30}(fail|crash|mistake|error|bug|disaster|problem|broke|ruined)\b',
    r'\bsaid no one ever\b',
    r'\btotally (fine|okay|cool|great|perfect|normal|acceptable)\b.{0,20}(not|never|but|when|while)\b',
    r'\bi\'m so (excited|thrilled|happy|glad|pleased|delighted).{0,40}(not|never|fail|broke|crash|lost|ruined|stuck|bad|terrible)\b',
    r'\bcan\'t wait to.{0,40}(wait|fail|sit|deal with|handle|explain|redo|fix|apologize)\b',
    r'\b(what a|such a) (great|wonderful|amazing|fantastic|perfect|brilliant).{0,40}(mess|disaster|failure|mistake|waste|joke)\b',
    r'\b(clearly|obviously|naturally).{0,30}(my|their|our|your|his|her)\b.{0,30}\b(fault|problem|mistake|issue|bad|wrong|failure)\b',
    r'\b(right|just) (as|when|while|before|after).{0,20}(needed|expected|hoped|planned|wanted)\b',
]

# ── 7. HYPERBOLIC SARCASM ─────────────────────────────────────────
HYPERBOLE_PATTERNS = [
    r'\b(best|greatest|most amazing|most wonderful|most fantastic).{0,25}(day|moment|thing|experience|news|idea).{0,20}(ever|of my life|in history|of all time)\b',
    r'\b(absolutely|completely|totally|utterly|perfectly).{0,15}(fine|okay|cool|normal|expected|planned)\b',
    r'\bso (happy|excited|thrilled|glad|pleased).{0,40}(about this|for this|that this|it happened|this happened)\b',
    r'\b(couldn\'t|could not) (have gone|be going|be) (better|worse|more smoothly|more perfectly)\b',
]

# ── 8. TIMING / SITUATION IRONY ───────────────────────────────────
TIMING_PATTERNS = [
    r'\b(right|exactly|just|precisely) when (i|we|they|he|she).{0,40}(need|needed|want|wanted|have to|had to|was about to|were about to)\b',
    r'\b(of course|naturally|obviously|as always|like always).{0,50}\b(when|during|before|after|while|right as|just as)\b',
    r'\b(always|every time|without fail|every single time).{0,40}\b(when|during|before|after|just as|right as|at the worst)\b',
    r'\b(couldn\'t have (come|happened|timed)).{0,30}(worse|better|more (inconvenient|convenient|perfectly))\b',
    r'\b(of all (days|times|moments|places)).{0,30}(today|now|here|this)\b',
    r'\b(typical|classic|figures|go figure)\b',
]

# ── 9. PUNCTUATION / EMOJI / CAPS ────────────────────────────────
SARCASM_EMOJIS  = {'🙄','😒','🤦','😏','😑','🤷','💀','😂','🤣','👏','😅','🙃','🫠','😤','🤡','💅'}
POSITIVE_EMOJIS = {'😊','❤️','🥰','😍','🤗','😄','🎉','✨','💕','🌟','🥳','🎊'}

HINDI_MARKERS = {
    'hai','hain','kya','nahi','aur','mein','ke','ki','ka',
    'wah','bahut','bohot','accha','acha','toh','yaar','bhai',
    'haan','bilkul','zaroor','matlab','shukriya','dhanyawad',
    'zyada','thoda','abhi','kab','kaise','kyun','kaun',
    'jo','jab','tab','agar','lekin','par','bhi','hi',
    'raha','rahi','gaya','gayi','gaye','theek','thik','sahi',
    'galat','phir','waise','seedha',
}


# ══════════════════════════════════════════════════════════════════
#  LANGUAGE DETECTION
# ══════════════════════════════════════════════════════════════════

def detect_language(text):
    words = text.lower().split()
    count = sum(1 for w in words if w in HINDI_MARKERS)
    return 'Hindi' if count >= 2 else 'English'


# ══════════════════════════════════════════════════════════════════
#  MAIN DETECTION ENGINE
# ══════════════════════════════════════════════════════════════════

def analyze_sarcasm(text):
    text_lower = text.lower().strip()
    words      = text_lower.split()
    score      = 0.0
    reasons    = []
    language   = detect_language(text)

    # ── MODULE 1: Explicit sarcasm phrases ───────────────────────
    phrase_list = HINDI_SARCASM_PHRASES if language == 'Hindi' else ENGLISH_SARCASM_PHRASES

    # Phrases that look sarcastic but are sincere compliments in context
    SINCERE_OVERRIDE_PATTERNS = [
        r'\bbahut acha kaam\b',     # "bahut acha kaam kiya" = sincere compliment
        r'\bbahut badhiya kaam\b',  # "very good work"
        r'\bsach mein\b',           # "sach mein" = truly/honestly → sincere
        r'\bwaqai\b',               # truly/really in a sincere way
    ]
    has_sincere_override = any(re.search(p, text_lower) for p in SINCERE_OVERRIDE_PATTERNS)

    matched = [p for p in phrase_list if p in text_lower]
    # Remove generic positive phrases if sincere override is detected
    if has_sincere_override:
        matched = [p for p in matched if p not in ("bahut acha","bohot acha","bahut badhiya")]
    if matched:
        score += min(len(matched) * 25, 45)
        reasons.append(f'Explicit sarcasm phrase detected: "{matched[0]}"')

    # ── MODULE 2A: Contextual incongruity — Regex patterns ────────
    # Positive opener + bad situation (e.g., "Great, my phone died")
    inc_patterns = HINDI_INCONGRUITY_PATTERNS if language == 'Hindi' else INCONGRUITY_PATTERNS
    for pat in inc_patterns:
        if re.search(pat, text_lower, re.IGNORECASE):
            score += 40
            reasons.append(
                'Positive opener + negative situation detected '
                '(e.g., "Great, my phone died") — core sarcasm structure'
            )
            break

    # ── MODULE 2B: Structural sentiment inversion ─────────────────
    # Find the FIRST strong positive word, then look for any strong
    # negative word appearing AFTER it in the same sentence.
    if score < 40:
        clean_words = [re.sub(r"[^a-z']", '', w) for w in words]
        first_pos_idx = next(
            (i for i, w in enumerate(clean_words) if w in STRONG_POSITIVE_WORDS),
            None
        )
        if first_pos_idx is not None:
            after = clean_words[first_pos_idx + 1:]
            hits  = [w for w in after if w in STRONG_NEGATIVE_WORDS]
            if hits:
                score += 40
                reasons.append(
                    f'Positive word ("{clean_words[first_pos_idx]}") followed by negative '
                    f'event ("{hits[0]}") — sentiment inversion / sarcasm'
                )

    # ── MODULE 3: Irony structures ────────────────────────────────
    for pat in IRONY_PATTERNS:
        if re.search(pat, text_lower, re.IGNORECASE):
            score += 25
            reasons.append('Ironic sentence structure (inverted / opposite meaning)')
            break

    # ── MODULE 4: Timing irony ────────────────────────────────────
    for pat in TIMING_PATTERNS:
        if re.search(pat, text_lower, re.IGNORECASE):
            score += 20
            reasons.append('Unfortunate timing irony ("right when I needed it" pattern)')
            break

    # ── MODULE 5: Hyperbolic sarcasm ─────────────────────────────
    for pat in HYPERBOLE_PATTERNS:
        if re.search(pat, text_lower, re.IGNORECASE):
            score += 15
            reasons.append('Hyperbolic exaggeration used sarcastically')
            break

    # ── MODULE 6: Punctuation ─────────────────────────────────────
    punct = []
    if re.search(r'!{2,}', text):          punct.append('multiple !!')
    if re.search(r'\.{3,}', text):         punct.append('ellipsis ...')
    if re.search(r'\?{2,}', text):         punct.append('multiple ??')
    if re.search(r'!+\?+|!+\?+!+', text): punct.append('!? combo')
    if punct:
        score += min(len(punct) * 8, 18)
        reasons.append(f'Sarcastic punctuation: {", ".join(punct)}')

    # ── MODULE 7: Emoji ───────────────────────────────────────────
    s_em = [e for e in SARCASM_EMOJIS  if e in text]
    p_em = [e for e in POSITIVE_EMOJIS if e in text]
    if s_em:
        score += min(len(s_em) * 15, 25)
        reasons.append(f'Sarcasm emoji used: {" ".join(s_em[:3])}')
    if p_em and any(w in text_lower for w in STRONG_NEGATIVE_WORDS):
        score += 12
        reasons.append('Positive emoji + negative content (irony signal)')

    # ── MODULE 8: ALL CAPS ────────────────────────────────────────
    caps = [w for w in text.split() if w.isupper() and len(w) > 1]
    if caps:
        score += min(len(caps) * 8, 16)
        reasons.append(f'ALL CAPS mocking emphasis: {", ".join(caps[:3])}')

    # ── MODULE 9: Word repetition ─────────────────────────────────
    freq = defaultdict(int)
    for w in words:
        if len(w) > 2: freq[w] += 1
    reps = [w for w, c in freq.items() if c >= 2]
    if reps:
        score += 10
        reasons.append(f'Mocking word repetition: "{reps[0]}"')

    # ── MODULE 10: Dismissive short responses ─────────────────────
    dismissive = {"sure","whatever","okay","fine","right","yeah","ok",
                  "haan","theek","jo","chalega","hah","ha","k"}
    if len(words) <= 5 and any(re.sub(r"[^a-z]", '', w) in dismissive for w in words):
        score += 15
        reasons.append('Dismissive short response pattern')

    # ── MODULE 11: Air quotes ────────────────────────────────────
    if re.search(r'"[^"]{1,30}"', text) or re.search(r"'[^']{1,30}'", text):
        score += 8
        reasons.append('Air-quoted word — likely used mockingly')

    # ── MODULE 12: Explicit sarcasm markers ──────────────────────
    MARKERS = {
        "/s": "Reddit sarcasm tag",
        "jk": "just kidding",
        "just kidding": "just kidding",
        "said no one ever": "said-no-one-ever",
        "not": "negation",
        "lol": "laugh marker",
        "lmao": "laugh marker",
        "mazak": "Hindi joke marker",
    }
    for marker, label in MARKERS.items():
        if re.search(r'\b' + re.escape(marker) + r'\b', text_lower):
            score += 8
            reasons.append(f'Explicit sarcasm marker: "{marker}" ({label})')

    # ── SCORE CAP + VERDICT ───────────────────────────────────────
    score = min(score, 100)

    if score >= 55:
        verdict, confidence, color = "Sarcastic 🙄", "High", "sarcastic"
    elif score >= 28:
        verdict, confidence, color = "Possibly Sarcastic 🤔", "Medium", "maybe"
    else:
        verdict, confidence, color = "Sincere 😊", "High" if score < 10 else "Medium", "sincere"

    if not reasons:
        reasons.append("No sarcasm signals detected — text appears sincere")

    return {
        "verdict":    verdict,
        "score":      round(score, 1),
        "confidence": confidence,
        "color":      color,
        "language":   language,
        "reasons":    reasons[:5],
        "word_count": len(words),
    }


# ══════════════════════════════════════════════════════════════════
#  HTML UI
# ══════════════════════════════════════════════════════════════════

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SarcasmSense v2 — NLP Sarcasm Detector</title>
<link href="https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@300;400;500&display=swap" rel="stylesheet">
<style>
:root {
  --bg: #08080f; --surface: #111118; --surface2: #18181f;
  --border: #25253a; --accent: #7c3aed;
  --sarcastic: #f59e0b; --sincere: #10b981; --maybe: #8b5cf6;
  --text: #e2e8f0; --muted: #5a6478;
  --font: 'Syne', sans-serif; --mono: 'JetBrains Mono', monospace;
}
* { margin:0; padding:0; box-sizing:border-box; }
body { background:var(--bg); color:var(--text); font-family:var(--font); min-height:100vh; overflow-x:hidden; }
body::before {
  content:''; position:fixed; inset:0;
  background-image: linear-gradient(rgba(124,58,237,0.04) 1px,transparent 1px), linear-gradient(90deg,rgba(124,58,237,0.04) 1px,transparent 1px);
  background-size:44px 44px; pointer-events:none; z-index:0;
}
.orb { position:fixed; border-radius:50%; filter:blur(90px); pointer-events:none; z-index:0; }
.orb1 { width:500px; height:500px; background:rgba(124,58,237,0.1); top:-150px; right:-150px; animation:orbFloat 8s ease-in-out infinite; }
.orb2 { width:350px; height:350px; background:rgba(6,182,212,0.07); bottom:0; left:-100px; animation:orbFloat 10s ease-in-out infinite reverse; }
@keyframes orbFloat { 0%,100%{transform:translate(0,0)} 50%{transform:translate(20px,20px)} }

.wrap { position:relative; z-index:1; max-width:860px; margin:0 auto; padding:48px 24px 80px; }
header { text-align:center; margin-bottom:52px; animation:fadeDown 0.7s ease both; }
.badge { display:inline-flex; align-items:center; gap:6px; background:rgba(124,58,237,0.12); border:1px solid rgba(124,58,237,0.25); color:#a78bfa; font-family:var(--mono); font-size:10px; letter-spacing:.18em; padding:5px 14px; border-radius:20px; margin-bottom:18px; text-transform:uppercase; }
h1 { font-size:clamp(2.4rem,7vw,4rem); font-weight:800; line-height:1.05; background:linear-gradient(140deg,#fff 0%,#a78bfa 45%,#22d3ee 100%); -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text; margin-bottom:10px; }
.tagline { color:var(--muted); font-family:var(--mono); font-size:12px; letter-spacing:.07em; line-height:1.8; }
.tagline span { color:#6366f1; }

.tabs { display:flex; gap:8px; margin-bottom:18px; animation:fadeUp 0.5s ease 0.2s both; }
.tab { flex:1; padding:11px 8px; background:var(--surface); border:1px solid var(--border); border-radius:10px; color:var(--muted); font-family:var(--font); font-size:13px; font-weight:700; cursor:pointer; transition:all 0.2s; text-align:center; }
.tab:hover { border-color:var(--accent); color:var(--text); }
.tab.on { background:rgba(124,58,237,0.14); border-color:var(--accent); color:#c4b5fd; }

.card { background:var(--surface); border:1px solid var(--border); border-radius:18px; padding:26px; margin-bottom:18px; }
.card-anim { animation:fadeUp 0.5s ease 0.3s both; }
.lbl { font-family:var(--mono); font-size:10px; color:var(--muted); letter-spacing:.12em; text-transform:uppercase; margin-bottom:10px; display:block; }
textarea { width:100%; background:var(--surface2); border:1px solid var(--border); border-radius:12px; color:var(--text); font-family:var(--mono); font-size:14px; line-height:1.7; padding:16px; resize:none; outline:none; transition:border-color 0.2s; min-height:110px; }
textarea:focus { border-color:var(--accent); }
textarea::placeholder { color:var(--muted); }

.btns { display:flex; gap:10px; margin-top:14px; }
.btn { display:flex; align-items:center; gap:7px; padding:11px 20px; border-radius:9px; font-family:var(--font); font-size:13px; font-weight:700; cursor:pointer; border:none; transition:all 0.18s; letter-spacing:.02em; }
.btn-main { background:var(--accent); color:#fff; flex:1; justify-content:center; }
.btn-main:hover { background:#6d28d9; transform:translateY(-1px); box-shadow:0 8px 24px rgba(124,58,237,0.35); }
.btn-mic { background:var(--surface2); border:1px solid var(--border); color:var(--text); padding:11px 16px; }
.btn-mic:hover { border-color:#f59e0b; color:#f59e0b; }
.btn-mic.on { background:rgba(245,158,11,0.18); border-color:#f59e0b; color:#f59e0b; animation:pulse 1.2s infinite; }
.btn-x { background:transparent; border:1px solid var(--border); color:var(--muted); }
.btn-x:hover { border-color:#ef4444; color:#ef4444; }

.status { display:flex; align-items:center; gap:8px; font-family:var(--mono); font-size:11px; color:var(--muted); margin-top:10px; min-height:20px; }
.dot { width:6px; height:6px; border-radius:50%; background:var(--muted); flex-shrink:0; }
.dot.go { background:var(--sincere); animation:pulse 1s infinite; }
.dot.err { background:#ef4444; }
.spin { width:14px; height:14px; border:2px solid var(--border); border-top-color:var(--accent); border-radius:50%; animation:spin .6s linear infinite; display:none; flex-shrink:0; }
.waves { display:none; align-items:center; gap:3px; height:20px; }
.waves.show { display:flex; }
.waves span { display:block; width:3px; background:#f59e0b; border-radius:2px; animation:wave .8s ease-in-out infinite; }
.waves span:nth-child(1){height:5px;animation-delay:0s}
.waves span:nth-child(2){height:13px;animation-delay:.1s}
.waves span:nth-child(3){height:9px;animation-delay:.2s}
.waves span:nth-child(4){height:17px;animation-delay:.15s}
.waves span:nth-child(5){height:7px;animation-delay:.05s}

.result { display:none; }
.result.show { display:block; animation:fadeUp 0.4s ease both; }
.r-header { display:flex; justify-content:space-between; align-items:flex-start; gap:12px; margin-bottom:22px; flex-wrap:wrap; }
.verdict { font-size:clamp(1.4rem,4vw,1.9rem); font-weight:800; line-height:1.2; }
.verdict.sarcastic { color:var(--sarcastic); } .verdict.sincere { color:var(--sincere); } .verdict.maybe { color:var(--maybe); }
.chips { display:flex; gap:7px; flex-wrap:wrap; align-items:center; }
.chip { font-family:var(--mono); font-size:10px; padding:4px 11px; border-radius:20px; border:1px solid var(--border); color:var(--muted); background:var(--surface2); }
.chip.lang { border-color:rgba(6,182,212,.35); color:#67e8f9; }
.chip.conf { border-color:rgba(124,58,237,.35); color:#c4b5fd; }
.score-row { display:flex; justify-content:space-between; font-family:var(--mono); font-size:12px; color:var(--muted); margin-bottom:7px; }
.track { height:9px; background:var(--surface2); border-radius:5px; overflow:hidden; border:1px solid var(--border); margin-bottom:20px; }
.fill { height:100%; border-radius:5px; transition:width .9s cubic-bezier(.34,1.56,.64,1); width:0; }
.fill.sarcastic { background:linear-gradient(90deg,#d97706,#fbbf24); }
.fill.sincere   { background:linear-gradient(90deg,#059669,#34d399); }
.fill.maybe     { background:linear-gradient(90deg,#7c3aed,#a78bfa); }
.reasons-lbl { font-family:var(--mono); font-size:10px; color:var(--muted); letter-spacing:.1em; text-transform:uppercase; margin-bottom:10px; }
.reason { display:flex; align-items:flex-start; gap:10px; padding:11px 14px; background:var(--surface2); border-radius:9px; margin-bottom:7px; border-left:3px solid transparent; font-size:12.5px; line-height:1.55; color:#9eb3cc; font-family:var(--mono); }
.reason.sarcastic { border-color:var(--sarcastic); } .reason.sincere { border-color:var(--sincere); } .reason.maybe { border-color:var(--maybe); }
.reason .arrow { color:var(--muted); flex-shrink:0; }

.ex-grid { display:grid; grid-template-columns:1fr 1fr; gap:9px; animation:fadeUp .5s ease .4s both; }
@media(max-width:560px){ .ex-grid{grid-template-columns:1fr;} }
.ex-btn { background:var(--surface); border:1px solid var(--border); border-radius:11px; padding:12px 14px; text-align:left; cursor:pointer; transition:all .2s; color:var(--text); }
.ex-btn:hover { border-color:var(--accent); transform:translateY(-1px); }
.ex-tag { font-family:var(--mono); font-size:9.5px; color:var(--muted); letter-spacing:.1em; margin-bottom:4px; text-transform:uppercase; }
.ex-txt { font-size:12.5px; color:#94a3b8; line-height:1.5; }

.hist { margin-top:32px; display:none; animation:fadeUp .5s ease .5s both; }
.sec-lbl { font-family:var(--mono); font-size:10px; color:var(--muted); letter-spacing:.12em; text-transform:uppercase; margin-bottom:14px; display:flex; align-items:center; gap:8px; }
.hist-list { display:flex; flex-direction:column; gap:8px; }
.hist-item { background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:11px 15px; display:flex; justify-content:space-between; align-items:center; gap:12px; cursor:pointer; transition:border-color .2s; }
.hist-item:hover { border-color:var(--accent); }
.hist-txt { font-size:12.5px; color:#6b7a94; font-family:var(--mono); flex:1; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.hist-sc { font-family:var(--mono); font-size:11.5px; font-weight:600; white-space:nowrap; }
.hist-sc.sarcastic{color:var(--sarcastic)} .hist-sc.sincere{color:var(--sincere)} .hist-sc.maybe{color:var(--maybe)}

@keyframes spin{to{transform:rotate(360deg)}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.4}}
@keyframes fadeDown{from{opacity:0;transform:translateY(-18px)}to{opacity:1;transform:translateY(0)}}
@keyframes fadeUp{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:translateY(0)}}
@keyframes wave{0%,100%{transform:scaleY(.5)}50%{transform:scaleY(1)}}
</style>
</head>
<body>
<div class="orb orb1"></div><div class="orb orb2"></div>
<div class="wrap">

<header>
  <div class="badge">⚡ NLP Mini Project · Contextual Detection v2</div>
  <h1>SarcasmSense</h1>
  <p class="tagline">Sarcasm Detection in <span>English</span> &amp; <span>Hindi</span><br>
  Contextual NLP · Sentiment Inversion · Speech &amp; Text</p>
</header>

<div class="tabs">
  <button class="tab on" onclick="setLang('auto')" id="tab-auto">🔍 Auto-Detect</button>
  <button class="tab" onclick="setLang('en')"  id="tab-en">🇬🇧 English</button>
  <button class="tab" onclick="setLang('hi')"  id="tab-hi">🇮🇳 Hindi</button>
</div>

<div class="card card-anim">
  <label class="lbl" for="inp">Enter or speak your text</label>
  <textarea id="inp" placeholder="e.g. 'Great, my phone died right when I needed it.' or 'Wah wah, kya timing hai!'" rows="4"></textarea>
  <div class="btns">
    <button class="btn btn-main" onclick="run()"><span>⚡</span> Analyze</button>
    <button class="btn btn-mic" id="micBtn" onclick="toggleMic()" title="Record speech">🎤</button>
    <button class="btn btn-x" onclick="clearAll()">✕ Clear</button>
  </div>
  <div class="status">
    <div class="dot" id="dot"></div>
    <span id="stTxt">Ready — type text or click 🎤 for speech input</span>
    <div class="spin" id="spin"></div>
    <div class="waves" id="waves"><span></span><span></span><span></span><span></span><span></span></div>
  </div>
</div>

<div class="card result" id="res">
  <div class="r-header">
    <div class="verdict" id="verd"></div>
    <div class="chips">
      <span class="chip lang" id="langChip"></span>
      <span class="chip conf" id="confChip"></span>
    </div>
  </div>
  <div class="score-row"><span>Sarcasm Score</span><span id="scNum" style="color:var(--text);font-weight:700"></span></div>
  <div class="track"><div class="fill" id="fill"></div></div>
  <div class="reasons-lbl">📋 Why this verdict?</div>
  <div id="reasons"></div>
</div>

<div style="margin-top:28px">
  <div class="sec-lbl">💡 Try these examples</div>
  <div class="ex-grid" id="exGrid"></div>
</div>

<div class="hist" id="hist">
  <div class="sec-lbl">🕒 Recent Analyses <span style="color:var(--accent);cursor:pointer;margin-left:6px" onclick="clearHist()">— clear</span></div>
  <div class="hist-list" id="histList"></div>
</div>
</div>

<script>
const EXAMPLES = {
  en: [
    {label:"Sarcastic — contextual",  text:"Great, my phone died right when I needed it."},
    {label:"Sarcastic — contextual",  text:"Perfect, the presentation crashed right before the client meeting."},
    {label:"Sarcastic — contextual",  text:"Lovely, it's raining on my wedding day."},
    {label:"Sarcastic — contextual",  text:"Fantastic, the WiFi died right when my deadline hit."},
    {label:"Sarcastic — irony",       text:"I love how the internet always crashes right when I have a deadline."},
    {label:"Sarcastic — timing",      text:"Of course the train is cancelled right when I have an interview."},
    {label:"Sincere",                 text:"Thank you so much for your help. I really appreciate everything!"},
    {label:"Sincere",                 text:"The project went really well today. Great teamwork everyone."},
  ],
  hi: [
    {label:"Sarcastic (Hindi)",  text:"Wah wah! Kya timing hai, bilkul sahi waqt pe phone band ho gaya."},
    {label:"Sarcastic (Hindi)",  text:"Bahut badhiya, exam ke din hi bimar pad gaya main."},
    {label:"Sarcastic (Hindi)",  text:"Kya baat hai genius! Yahi toh chahiye tha hume."},
    {label:"Sincere (Hindi)",    text:"Bahut acha kaam kiya aapne. Sach mein bahut helpful raha."},
  ]
};

let lang='auto', recog=null, recording=false, hist=[];

function setLang(l){lang=l;document.querySelectorAll('.tab').forEach(t=>t.classList.remove('on'));document.getElementById('tab-'+l).classList.add('on');renderEx();}
function renderEx(){
  const g=document.getElementById('exGrid');
  const items=lang==='en'?EXAMPLES.en:lang==='hi'?EXAMPLES.hi:EXAMPLES.en;
  g.innerHTML=items.map(e=>`<button class="ex-btn" onclick="useEx(this)" data-t="${e.text.replace(/"/g,'&quot;')}"><div class="ex-tag">${e.label}</div><div class="ex-txt">${e.text}</div></button>`).join('');
}
function useEx(b){document.getElementById('inp').value=b.dataset.t;run();}

async function run(){
  const text=document.getElementById('inp').value.trim();
  if(!text){setStatus('Please enter some text first.','err');return;}
  setStatus('Analyzing…','go');
  document.getElementById('spin').style.display='block';
  try{
    const r=await fetch('/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text,lang})});
    const d=await r.json();
    showResult(d);addHist(text,d);setStatus('Done! Analysis complete.','go');
  }catch(e){setStatus('Server error — is app.py running?','err');}
  finally{document.getElementById('spin').style.display='none';}
}

function showResult(d){
  document.getElementById('res').className='card result show';
  document.getElementById('verd').textContent=d.verdict;
  document.getElementById('verd').className='verdict '+d.color;
  document.getElementById('langChip').textContent='🌐 '+d.language;
  document.getElementById('confChip').textContent='📊 Confidence: '+d.confidence;
  document.getElementById('scNum').textContent=d.score+'%';
  const fill=document.getElementById('fill');
  fill.className='fill '+d.color;
  setTimeout(()=>fill.style.width=d.score+'%',60);
  document.getElementById('reasons').innerHTML=d.reasons.map(r=>`<div class="reason ${d.color}"><span class="arrow">→</span><span>${r}</span></div>`).join('');
}

function addHist(text,d){hist.unshift({text,d});if(hist.length>6)hist.pop();renderHist();}
function renderHist(){
  const sec=document.getElementById('hist');
  if(!hist.length){sec.style.display='none';return;}
  sec.style.display='block';
  document.getElementById('histList').innerHTML=hist.map((h,i)=>`<div class="hist-item" onclick="loadHist(${i})"><span class="hist-txt">${h.text}</span><span class="hist-sc ${h.d.color}">${h.d.score}% · ${h.d.verdict.split(' ')[0]}</span></div>`).join('');
}
function loadHist(i){document.getElementById('inp').value=hist[i].text;showResult(hist[i].d);}
function clearHist(){hist=[];renderHist();}
function clearAll(){document.getElementById('inp').value='';document.getElementById('res').className='card result';setStatus('Ready — type text or click 🎤 for speech input','');}
function setStatus(msg,type){document.getElementById('stTxt').textContent=msg;document.getElementById('dot').className='dot'+(type?' '+type:'');}

function toggleMic(){
  if(recording){stopMic();return;}
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){setStatus('Speech not supported — use Chrome','err');return;}
  recog=new SR();recog.continuous=false;recog.interimResults=true;
  recog.lang=lang==='hi'?'hi-IN':'en-US';
  recog.onstart=()=>{recording=true;document.getElementById('micBtn').className='btn btn-mic on';document.getElementById('micBtn').textContent='⏹';document.getElementById('waves').classList.add('show');setStatus('Listening… speak now','go');};
  recog.onresult=e=>{let t='';for(let i=e.resultIndex;i<e.results.length;i++)t+=e.results[i][0].transcript;document.getElementById('inp').value=t;if(e.results[e.results.length-1].isFinal){stopMic();run();}};
  recog.onerror=e=>{setStatus('Mic error: '+e.error,'err');stopMic();};
  recog.onend=()=>stopMic();
  recog.start();
}
function stopMic(){recording=false;try{recog&&recog.stop();}catch(e){}document.getElementById('micBtn').className='btn btn-mic';document.getElementById('micBtn').textContent='🎤';document.getElementById('waves').classList.remove('show');setStatus('Mic stopped','');}

let timer;
document.addEventListener('DOMContentLoaded',()=>{
  renderEx();
  document.getElementById('inp').addEventListener('input',()=>{
    clearTimeout(timer);
    if(document.getElementById('inp').value.trim().length>12)timer=setTimeout(run,900);
  });
});
</script>
</body>
</html>"""

@app.route('/')
def index():
    return render_template_string(HTML_PAGE)

@app.route('/analyze', methods=['POST'])
def analyze():
    data = request.get_json()
    text = data.get('text', '').strip()
    if not text:
        return jsonify({"error": "No text provided"}), 400
    return jsonify(analyze_sarcasm(text))

if __name__ == '__main__':
    print("\n" + "="*58)
    print("  SarcasmSense v2 — Contextual NLP Sarcasm Detector")
    print("  12-module engine | English + Hindi | Text + Speech")
    print("="*58)
    print("\n  ▶  Open: http://127.0.0.1:5000\n")
    app.run(debug=True, port=5000)