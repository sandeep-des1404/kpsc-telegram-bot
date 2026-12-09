"""Gemini-powered Kannada content generation in the STUDY MONK post style."""
import json
import time

from google import genai
from google.genai import types

from . import config

_client = None


def client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


FALLBACK_MODELS = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash",
                   "gemini-3.5-flash", "gemini-3.1-flash-lite",
                   "gemma-4-26b-a4b-it"]


def _json(prompt):
    models = [config.GEMINI_MODEL] + [m for m in FALLBACK_MODELS
                                      if m != config.GEMINI_MODEL]
    last_err = None
    for attempt in range(2):
        if attempt:
            time.sleep(10)
        for model in models:
            try:
                resp = client().models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.6,
                        http_options=types.HttpOptions(
                            timeout=45000,
                            retry_options=types.HttpRetryOptions(attempts=1),
                        ),
                    ),
                )
                return json.loads(resp.text)
            except Exception as e:
                print(f"[gemini] {model} failed: {str(e)[:120]}")
                last_err = e
    raise last_err


STYLE = """You are the editor of a Kannada Telegram channel for KPSC/KAS/PSI/FDA exam aspirants.

POST STYLE RULES (follow exactly):
- Write in Kannada only. Keep proper nouns, schemes, missions, institutions and technical
  terms in English inside brackets, e.g. ಸಂವಿಧಾನದ ವಿಧಿ 217 (Article 217).
- Bullets must be short, fact-dense and exam-relevant: names, dates, numbers, places,
  ranks, articles of the Constitution, organisations.
- Tone: crisp, factual, serious. No opinions, no speculation, no filler.
- Return ONLY the JSON object requested. No markdown.
"""


SYLLABUS = """
KPSC KAS MAINS SYLLABUS DOMAINS — a story qualifies ONLY if its substance maps
to one of these:

1. POLITY & CONSTITUTION: Constitutional articles, Fundamental Rights, DPSP,
   amendments, constitutional bodies (Election Commission, PSCs, Finance
   Commission, CAG, Attorney General), centre-state relations, judiciary
   verdicts of constitutional significance, panchayati raj, reservation policy,
   legislature procedure, welfare commissions.
2. GEOGRAPHY & ENVIRONMENT: India/Karnataka physiography, rivers, minerals,
   climate, forests, wildlife, national parks, biodiversity, pollution control,
   climate change, disasters and disaster management.
3. ECONOMY & RURAL DEVELOPMENT: trade, industry, five-year-plan legacy,
   agriculture schemes and price policy, irrigation, rural credit, food
   security, poverty alleviation programmes, Karnataka economy and exports,
   SEZ and regional development.
4. SCIENCE & TECHNOLOGY: ISRO and space programmes, energy resources
   (solar, nuclear, hydrogen), biotechnology, health programmes, diseases and
   vaccines, ICT, e-governance.
5. INTERNATIONAL RELATIONS: UN and specialised agencies (WHO, FAO, ILO),
   IMF, World Bank, WTO, ASEAN, SAARC, G20, treaties and India's relations
   with neighbours (substance of the agreement, not the diplomacy drama).
6. SOCIETY & HISTORY: social reform movements, caste and gender issues,
   Karnataka history, culture, heritage, archaeology, language and literature.
7. MISCELLANY: national awards and honours, appointments to constitutional or
   statutory posts, major sports records, notable books/authors, notable days.

HARD REJECT — never pick a story whose substance is:
- party politics: protests, rallies, bandhs, dharnas, defections, alliance
  talks, election campaigning, minister/CM statements, visits and meetings
- exam administration: KPSC/KEA/UPSC/SSC result lists, cutoffs, rank lists,
  hall tickets, exam schedules, vacancy counts
- crime, accidents, FIRs, arrests, routine court procedure with no
  constitutional or policy angle
- entertainment, celebrity, lifestyle, routine weather

TEST: the post must teach exam-usable knowledge. If the story's only claim to
relevance is "a politician said/did something", REJECT it — even when the
underlying issue is important (e.g. a CM's protest threat over drought is a
reject; a Finance Commission report ON drought funding qualifies).
"""


def pick_best_story(candidates):
    """Choose the single most exam-relevant story from candidates."""
    listing = "\n".join(f"{i}. {c['title']} ({c['source']})" for i, c in enumerate(candidates))
    res = _json(
        STYLE + SYLLABUS + f"""
From the stories below pick the ONE most useful for a KAS aspirant per the
syllabus rules. If NONE qualifies, return {{"index": -1}}.

Stories:
{listing}

Return JSON: {{"index": <int or -1>, "tags": [<3-6 English topic tags like "polity","science-tech","karnataka","sports","awards","appointment","judiciary","defence","economy","environment","international","books">]}}"""
    )
    i = res.get("index", -1)
    if not (0 <= i < len(candidates)):
        return None
    candidates[i]["tags"] = res.get("tags", [])
    return candidates[i]


def generate_deepdive(article):
    """Full STUDY MONK deep-dive post for an article."""
    return _json(
        STYLE + f"""
Create a Kannada deep-dive post for this news article, in this exact JSON shape:
{{
  "headline_en": "<short English headline of the story, ending with '.....!!!!!'>",
  "section": "<emoji + Kannada section header matching the beat, e.g. '🏏 ಕ್ರೀಡಾ ಸುದ್ದಿಗಳು', '🔬 ವಿಜ್ಞಾನ ಮತ್ತು ತಂತ್ರಜ್ಞಾನ', '⚖️ ನೇಮಕಾತಿಗಳು', '🏆 ಪ್ರಶಸ್ತಿ ಮತ್ತು ಗೌರವಗಳು', '📜 ಸಂವಿಧಾನ ಮತ್ತು ರಾಜಕೀಯ', '🛡️ ರಕ್ಷಣೆ', '💰 ಆರ್ಥಿಕತೆ', '🌿 ಪರಿಸರ', '🌍 ಅಂತರರಾಷ್ಟ್ರೀಯ', '🟨🟥 ಕರ್ನಾಟಕ'>",
  "bullets": ["4-7 Kannada bullet facts from THIS article"],
  "monk_view": ["2-4 Kannada bullets of CONNECTED static GK an aspirant must know, drawn from the KAS mains syllabus domains (related Constitutional articles, geography facts, missions/schemes/institutions, previous holders of the post) — NOT repeating the bullets"],
  "title_kn": "<4-8 word Kannada title used in cross-link lists>"
}}

Article title: {article['title']}
Source: {article['source']}

Article text:
{article.get('text') or article.get('summary') or article['title']}"""
    )


def generate_quiz(tags_hint=None):
    topic = f" related to {', '.join(tags_hint)}" if tags_hint else ""
    return _json(
        STYLE + SYLLABUS + f"""
Create ONE KPSC/KAS prelims-style multiple choice question in Kannada{topic},
drawn from the syllabus domains above (static GK or syllabus-linked current
affairs — never party politics or exam-administration news), exactly this JSON:
{{
  "question": "<Kannada question, 1-2 lines>",
  "options": ["<option A>", "<option B>", "<option C>", "<option D>"],
  "correct": <0-3>,
  "explanation": "<2-3 line Kannada explanation with the key fact>",
  "title_kn": "<short Kannada topic label>",
  "tags": [<English topic tags>]
}}"""
    )


def generate_editorial(article):
    return _json(
        STYLE + SYLLABUS + f"""
Summarise this newspaper editorial for KAS essay-writing prep, exactly this JSON:
{{
  "headline_en": "<English editorial headline, ending with '.....!!!!!'>",
  "section": "✍️ ಸಂಪಾದಕೀಯ ಸಾರಾಂಶ",
  "bullets": ["4-6 Kannada bullets capturing the editorial's argument, data points and examples"],
  "essay_points": ["2-4 Kannada bullets: angles/quotes/concepts usable in KAS mains essays — themes like federalism, governance, environment, social justice"],
  "title_kn": "<short Kannada title>",
  "tags": [<English topic tags>]
}}

Editorial: {article['title']}
Source: {article['source']}

Text:
{article.get('text') or article.get('summary') or article['title']}"""
    )


def generate_day_post(observance_en, observance_kn, facts):
    return _json(
        STYLE + f"""
Create a Kannada post about today's observance: {observance_en} ({observance_kn}).
Known facts: {facts}. Add the CURRENT year's official theme if you know it;
if unsure, omit the theme rather than guessing.

Exactly this JSON:
{{
  "headline_en": "<English observance name, ending with '.....!!!!!'>",
  "section": "📅 ದಿನಾಚರಣೆ ಮತ್ತು ವಿಷಯ",
  "bullets": ["4-6 Kannada bullets: date, history, UN resolution/organisation, related persons/events, theme if known"],
  "title_kn": "<short Kannada title>",
  "tags": ["days"]
}}"""
    )
