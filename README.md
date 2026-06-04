# Client Editorial Studio

An editorial workspace for Bobby Kania's Writing With AI, with an author voice
library and ready-to-paste exports for WordPress Gutenberg, Substack, and
Markdown.

## Setup

1. Copy `.env.example` to `.env` and add an Anthropic API key.
2. Install dependencies with `pip install -r requirements.txt`.
3. Run `python app.py`, then open `http://localhost:5000`.

## Add the author's voice

Update `author_profile.json` with confirmed author and publication details.
Place the author's approved writing samples in `voice_library/` as UTF-8 `.txt`
files. The app samples that library on each generation request.

The prompt explicitly prevents the model from inventing first-person stories
that are not supported by the profile or writing library.

Public brand and content references:

- https://writingwithai.com/
- https://writingwithai.substack.com/

## Publishing formats

- Gutenberg: paste into the WordPress editor's Code editor.
- Substack: paste into Substack's editor; the copied HTML preserves headings,
  links, emphasis, quotes, and lists.
- Markdown: portable source draft.
