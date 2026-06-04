from __future__ import annotations

import json
import os
import re
from pathlib import Path

import markdown
from anthropic import Anthropic
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from exporters import markdown_to_gutenberg, markdown_to_substack
from voice_library import build_voice_context, library_stats

load_dotenv()

ROOT = Path(__file__).parent
PROFILE_FILE = ROOT / "author_profile.json"

app = Flask(__name__)


def load_profile() -> dict:
    if not PROFILE_FILE.exists():
        return {}
    return json.loads(PROFILE_FILE.read_text(encoding="utf-8"))


def build_prompt(data: dict) -> tuple[str, str]:
    profile = load_profile()
    author_name = profile.get("author_name") or "the author"
    publication = profile.get("publication_name") or "the publication"
    voice_notes = profile.get("voice_notes") or "Clear, specific, useful, and human."
    audience = profile.get("audience") or "the publication's readers"
    positioning = profile.get("positioning") or ""
    sample_context = build_voice_context()

    system = f"""You are the editorial writing partner for {publication}.
Write in the voice of {author_name}, using the supplied profile and writing samples.
Do not invent personal stories, credentials, quotes, or experiences. If the library
does not support a first-person claim, write without it.

AUTHOR PROFILE
Audience: {audience}
Positioning: {positioning}
Voice notes: {voice_notes}

WRITING SAMPLES
{sample_context or "(No writing samples have been added yet. Follow the voice notes only.)"}

Return only the finished article in Markdown. Begin with one H1 title. Use H2 and H3
headings, short readable paragraphs, and useful lists where appropriate."""

    topic = (data.get("topic") or "").strip()
    brief = (data.get("brief") or "").strip()
    keyword = (data.get("keyword") or "").strip()
    format_name = (data.get("format") or "blog").strip()
    word_count = max(300, min(5000, int(data.get("word_count") or 1200)))

    user = f"""Write an article about: {topic}

Editorial brief:
{brief or "Create the strongest useful article for the stated audience."}

Target length: approximately {word_count} words."""
    if format_name == "newsletter":
        user += (
            "\nFormat: Substack newsletter. Use a strong conversational opening, "
            "a clear central lesson, useful examples, and a concise closing invitation."
        )
    else:
        user += (
            "\nFormat: Search-friendly website article. Answer the core question early, "
            "use descriptive headings, and organize the piece for easy scanning."
        )
    if keyword:
        user += f'\nPrimary SEO phrase: "{keyword}". Use it naturally, without stuffing.'
    return system, user


def generate_article(data: dict) -> str:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not configured.")
    system, user = build_prompt(data)
    response = Anthropic(api_key=api_key).messages.create(
        model=os.getenv("TEXT_MODEL", "claude-sonnet-4-5"),
        max_tokens=8000,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(
        block.text for block in response.content
        if getattr(block, "type", "") == "text"
    ).strip()


def export_payload(article_md: str) -> dict:
    article_md = article_md.strip()
    return {
        "article_md": article_md,
        "preview_html": markdown.markdown(
            article_md, extensions=["extra", "sane_lists"]
        ),
        "gutenberg": markdown_to_gutenberg(article_md),
        "substack": markdown_to_substack(article_md),
        "word_count": len(re.findall(r"\b[\w'-]+\b", article_md)),
    }


@app.get("/")
def index():
    return render_template("index.html", profile=load_profile(), stats=library_stats())


@app.post("/api/generate")
def api_generate():
    data = request.get_json(silent=True) or {}
    if not (data.get("topic") or "").strip():
        return jsonify({"error": "Add a topic or working title first."}), 400
    try:
        return jsonify(export_payload(generate_article(data)))
    except Exception as exc:
        app.logger.exception("Article generation failed")
        return jsonify({"error": str(exc)}), 500


@app.post("/api/export")
def api_export():
    data = request.get_json(silent=True) or {}
    article_md = data.get("article_md") or ""
    if not article_md.strip():
        return jsonify({"error": "There is no draft to export."}), 400
    return jsonify(export_payload(article_md))


if __name__ == "__main__":
    app.run(
        debug=os.getenv("FLASK_DEBUG", "").lower() in {"1", "true", "yes"},
        port=int(os.getenv("PORT", "5000")),
    )
