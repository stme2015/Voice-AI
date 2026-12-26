import io
import json
import os
import re
import time
import urllib.request
import zipfile
from pathlib import Path

import requests
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from sarvamai import SarvamAI

KEY = os.environ["SARVAM_API_KEY"]
client = SarvamAI(api_subscription_key=KEY)
app = FastAPI()

SPEAKER = "ratan"


@app.exception_handler(Exception)
def show_error(request, exc):
    print(repr(exc))
    return JSONResponse({"detail": str(exc)[:300]}, status_code=500)


@app.get("/", response_class=HTMLResponse)
def home():
    return Path(__file__).with_name("index.html").read_text(encoding="utf-8")


def ask(prompt: str, max_tokens: int = 800) -> str:
    r = client.chat.completions(
        model="sarvam-105b",
        messages=[{"role": "user", "content": prompt}],
        reasoning_effort=None,
        max_tokens=max_tokens,
    )
    return r.choices[0].message.content.strip()


def translate(text: str, lang: str) -> str:
    if not text or lang == "en-IN":
        return text
    r = client.text.translate(
        input=text[:900],
        source_language_code="en-IN",
        target_language_code=lang,
    )
    return r.translated_text


def speak(text: str, lang: str):
    try:
        r = requests.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": KEY},
            json={
                "text": text[:2000],
                "target_language_code": lang,
                "model": "bulbul:v3",
                "speaker": SPEAKER,
            },
            timeout=60,
        )
        r.raise_for_status()
        return r.json()["audios"][0]
    except Exception as e:
        print("voice failed:", e)
        return None


def read_page(upload: UploadFile) -> str:
    job = client.doc_ai.parse(
        file=[(upload.filename, upload.file.read(), upload.content_type)],
        language="en-IN",
        output_format="md",
    )
    for _ in range(40):
        status = client.doc_ai.get_status(job_id=job.job_id).status
        if status in ("completed", "partially_completed"):
            url = client.doc_ai.get_download_url(job_id=job.job_id).url
            with urllib.request.urlopen(url) as r, zipfile.ZipFile(io.BytesIO(r.read())) as z:
                return next(z.read(n).decode() for n in z.namelist() if n.endswith(".md"))
        if status in ("failed", "rejected"):
            break
        time.sleep(3)
    raise HTTPException(400, "Could not read the page. Paste the text instead.")


def parse_start_json(raw: str, fallback_text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.S)
    match = re.search(r"\{.*\}", cleaned, re.S)
    if match:
        try:
            data = json.loads(match.group())
            points = [str(p).strip() for p in data.get("points", []) if str(p).strip()][:3]
            question = str(data.get("question", "")).strip()
            target_idx = int(data.get("target_idx", 0))
            if points and question:
                return {
                    "points": points,
                    "target_idx": max(0, min(target_idx, len(points) - 1)),
                    "question": question,
                }
        except Exception:
            pass
    lines = [s.strip() for s in re.split(r"[.\n]+", fallback_text) if s.strip()][:3]
    points = [p[:60] for p in lines] or ["Key idea from the page"]
    return {
        "points": points,
        "target_idx": 0,
        "question": "What are the main ideas on this page?",
    }


@app.post("/start")
def start(
    lang: str = Form(...),
    text: str = Form(""),
    page: UploadFile | None = File(None),
):
    if page and page.filename:
        text = read_page(page)
    if not text.strip():
        raise HTTPException(400, "Upload a page or paste some text.")

    raw = ask(
        "From this study page, extract up to 3 short concept labels (3-6 words each, NO full sentences) "
        "using ONLY facts explicitly stated on the page. Do not add outside terms (such as leaves, "
        "chlorophyll, or mechanisms not in the text). Pick one target_idx (0, 1, or 2) and ask ONE "
        "simple question directly answerable from the page. Never invent facts like taste or soap. "
        'Reply with JSON only: {"points": ["...", "...", "..."], "target_idx": 0, "question": "..."}\n\n'
        + text[:4000]
    )
    data = parse_start_json(raw, text)
    question = translate(data["question"], lang)
    return {
        "points": data["points"],
        "target_idx": data["target_idx"],
        "question": question,
        "audio": speak(question, lang),
    }

@app.post("/lesson")
def lesson(
    lang: str = Form(...),
    text: str = Form(""),
    page: UploadFile | None = File(None),
):
    if page and page.filename:
        text = read_page(page)
    if not text.strip():
        raise HTTPException(400, "Upload a page or paste some text.")
    english = ask(
        "Explain this study page to a student in very simple English, under 90 words. "
        "Use ONLY facts on the page. End with one line starting 'Study tip:'.\n\n" + text[:4000]
    )
    result = translate(english, lang)
    return {"lesson": result, "audio": speak(result, lang), "text": text[:4000]}


@app.post("/try")
def attempt(
    lang: str = Form(...),
    points: str = Form(...),
    got: str = Form("[]"),
    target_idx: int = Form(0),
    number: int = Form(...),
    typed: str = Form(""),
    voice: UploadFile | None = File(None),
):
    points_list = json.loads(points)
    got_set = set(json.loads(got))
    target_idx = max(0, min(target_idx, max(len(points_list) - 1, 0)))
    said = typed.strip()

    if voice:
        mime = (voice.content_type or "audio/webm").split(";")[0]
        said = client.speech_to_text.transcribe(
            file=(voice.filename or "audio.webm", voice.file.read(), mime),
            model="saaras:v4",
            mode="codemix",
        ).transcript
    if not said:
        raise HTTPException(400, "I did not hear anything. Try again.")

    criteria = {
        "right": "The student states this idea correctly, in any words or language",
        "wrong": "The student says something that contradicts this idea",
        "missed": "The student does not mention this idea",
    }
    answers = client.decisions.create(
        model="sarvam-prism",
        state=said,
        questions={
            f"p{i}": {"type": "choice", "instructions": f"Idea: {p}", "criteria": criteria}
            for i, p in enumerate(points_list)
        },
    ).answers

    results = []
    carried = []
    for i in range(len(points_list)):
        verdict = answers[f"p{i}"].choice
        if verdict == "right":
            got_set.add(i)
            carried.append(False)
        elif verdict == "wrong":
            got_set.discard(i)
            carried.append(False)
        elif i in got_set:
            verdict = "right"
            carried.append(True)
        else:
            carried.append(False)
        results.append(verdict)

    gaps = [i for i in range(len(points_list)) if i not in got_set]
    next_target = gaps[0] if gaps else target_idx
    gap_labels = [points_list[i] for i in gaps]

    helper = ""
    if gap_labels:
        helper = ask(
            f"Student said: {said}\nTarget point: {points_list[target_idx]}\nRemaining gaps: {gap_labels}\n"
            "Use only facts from those ideas. In under 30 simple English words, give a short hint "
            "about what to fix, then 'Words to use:' with 1-2 words. Do not give the full answer."
        )

    if not gaps:
        child = ask(
            "You are a curious child. Briefly say 'Now I get it!' and name what they explained "
            f"from {points_list}. Under 20 words, English."
        )
    elif number >= 3:
        child = "Thank you for teaching me! Let us practise the rest later."
    else:
        child = ask(
            "You are a curious child, not a teacher. Ask ONE short, simple question directly about "
            f"this idea without adding outside mechanisms: {points_list[next_target]}. "
            "English, under 18 words."
        )

    child_translated = translate(child, lang)
    return {
        "said": said,
        "results": results,
        "carried": carried,
        "got": sorted(got_set),
        "target_idx": next_target,
        "helper": translate(helper, lang) if helper else "",
        "child": child_translated,
        "audio": speak(child_translated, lang),
        "done": not gaps or number >= 3,
    }
