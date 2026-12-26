# Anupassana (अनुपस्सना)

**Watch your understanding grow.** *(Apni samajh badhte dekho.)*

> From the Pali word *anupassanā*: close, repeated observation.

Many students can repeat a lesson but cannot explain it. Some understand it but struggle to say it in English. Anupassana is a voice-first **Learn by Teaching** app: you teach a curious learner, find your gaps, and try again.

## Idea first
 
Focuses on concept mastery first, checking whether you truly grasp the ideas before polishing phrasing or language. Your confidence rating sits right beside those results so you can spot false certainty early.

- **Status:** In development. Not yet fully tested.
- **Built for:** Sarvam AI Year-End Hackathon 2026, Learn a New Skill
- **Built by:** Sridevi Prasanna T
- **Live link:** Coming soon
- **Demo video:** Coming soon

## How it works

1. Upload study notes, document, or paste text.
2. The app picks key ideas (3 in demo).
3. A curious learner asks a question.
4. Explain by voice or text, in English, Hindi, Kannada, Telugu or Tamil.
5. Each idea is marked **right**, **wrong** or **missed**.
6. A helper gives a hint and words to use. It aims not to give the full answer.
7. Try up to three times. You can change language between tries.
8. See your progress, along with your own "How sure are you?" rating (1 to 5).

## Sarvam products

| Product | What it does here |
| --- | --- |
| Document AI | Reads the uploaded page |
| Saaras v4 | Turns speech into text, including mixed language |
| Sarvam 105B | Picks ideas, gives hints, plays the curious learner |
| Sarvam Prism | Marks each idea |
| Sarvam Translate | Puts questions and hints in your language |
| Bulbul v3 | Speaks the learner's questions and replies |

## Coming next

- **Word Bridge:** explain in your language, then in English. See whether the gap is in the idea or in the English.
- Long pauses shown as a hint beside your sureness rating.
- Speak on a topic without notes, with a source link to check.
- "Add to calendar" reminder to practise again.
- A short lesson and study tip before teaching.

## Run it

```bash
pip install -r requirements.txt
export SARVAM_API_KEY="your_key"
# Windows PowerShell: $env:SARVAM_API_KEY="your_key"
uvicorn app:app
```

Open `http://localhost:8000`.

One FastAPI app serves the web page and calls Sarvam.

## Limits and privacy

- AI marking is checked against the notes.
- Voice answers are up to 29 seconds.
- Your pages, text and voice are sent to Sarvam for processing. Do not upload private information.

