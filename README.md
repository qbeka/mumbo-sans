# Mumbo Sans

A font that turns mumbo jumbo into the good word.

Type "bro when i run off the edge it doesnt let me jump, like give me a split second" and it draws "Add coyote time."

## Use it

- **App**: install `dist/MumboSans-Regular.ttf`. Contextual alternates must be on (the default in most apps).
- **Page**: `@font-face` with `dist/MumboSans-Regular.woff2`. Keep `letter-spacing` normal. `ss01` draws the font's own words in semibold.
- **Chrome**: load `extension/` unpacked, click the button on a page and type. Each finished sentence becomes the font's version for real, and so does the last one when you press Enter. Backspace right after gives your words back, and so does Cmd+Z. A sentence you took back is left alone.
- **Terminal**: `npm i && node cli/mumbo.mjs "it charged me twice when i clicked pay twice"`
- **Claude Code**: a `UserPromptSubmit` hook running `node /path/to/cli/mumbo.mjs --hook` sends the font's reading along with your prompt, which goes through untouched.

## How it works

Everything is in the font's GSUB table. No script, no WebAssembly shaper.

1. **Read.** Letters fold to lowercase and each known word becomes one hidden glyph. Known word pairs add another.
2. **Split.** Sentence ends, "also" and "plus" separate clauses, so evidence never leaks between sentences.
3. **Add.** Every term keeps a running total. Its lookup drops a number glyph after each word that counts for or against it, and one chained rule adds them up left to right.
4. **Choose.** A total that reaches the threshold becomes that term's score. Two more lookups keep the highest score, and only once the sentence has ended, so nothing moves while you type.
5. **Listen for the vague ones.** "its ugly" has almost no words to add up, so a second, smaller set of totals only knows everyday words, and every word it does not know counts against it.
6. **Write.** The clause is hidden, the term is carried to its first letter so lines only break between sentences, and the letters are spelled out. If nothing fires, your words and capitals are put back.

One rule matches every pair of letters and does nothing. Browsers reshape from the last safe place to split text, and that rule marks the whole clause unsafe, which is what makes it work while you type. The space between two sentences is left out of it, so a long message stays quick to type.

## What it cannot do

- Copying text gives back what you typed. A font cannot edit text, so the extension and command line do that part.
- In a PDF it depends on the reader: pypdf, pdfplumber and pdf.js give the rewrite, PyMuPDF and Apple's reader give what you typed.
- A rewritten sentence drops its details. "wait like 2 seconds" becomes "Add timeouts." and the 2 is gone.
- In Safari a rewritten sentence leaves a gap after it, because Safari gives hidden spaces their full width. On a page that swaps the real text, like the site, it closes at once.
- It reads single words and pairs, not grammar, so it can be confidently wrong.

## How good it is

Graded on the font file.

| | |
|---|---|
| 179 first messages it should help with | 69% helped, 9% wrong, 22% left alone |
| 90 first messages it should leave alone | 2% changed |
| 1,500 rambles, each meant for one of 250 terms | 75% right, 3% wrong, 22% left alone |
| 300 plain messages | 6 changed |

None of these were trained on. They were graded a few times while the last versions were made.

## Build

`build/train2.py` learns the weights, `build/vague.py` adds the small set for vague asks, `build/compile.py model.json out.ttf` writes the font, `test/exam.py` grades the font file. `test/typing.mjs`, `test/webkit_site.swift` and `test/extension.mjs` type into it with real keys.

## Credits

Letters are adapted from Instrument Sans (SIL OFL 1.1), and so this font is OFL too. The idea follows Geist Mono Highlight by Shu Ding, Slop Sans by Context.dev, Geist Auto by Sam Schooler and ShaperNet by Alexey Fateev. The restate prompt is Lauren Tan's.
