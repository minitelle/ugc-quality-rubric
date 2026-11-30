# ugc-quality-rubric

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A content-quality rubric for user-generated marketplace content (listing titles, descriptions, tags, bios, reviews) that answers a hard question: **how much AI is acceptable, and when is it slop?**

It works with **any LLM**: Claude, Qwen, Mistral, Llama, GPT or anything that follows instructions. The skill is one plain-English file, [`SKILL.md`](SKILL.md). Two small helpers, [`slop_lint.py`](slop_lint.py) and [`calibrate.py`](calibrate.py), supply counts and thresholds from real evidence so the model does not have to guess.

## The approach

1. **Judge what is on the page, not whether AI wrote it.** Text-based AI detection is unreliable and accusing sellers is costly. The rubric never claims to detect AI. Slop is a quality failure: generic, interchangeable, inaccurate or mass-produced copy, whoever wrote it.
2. **Acceptable AI helps a seller say true, specific things more clearly:** grammar, translation, structure, alt text, wording the seller then checks. **Unacceptable** is invented facts about the item, near-identical copy across listings, fabricated reviews, or anything that misleads the buyer.
3. **Judge the effect on the seller.** Buyers read content as a signal of the business. A generic or cheap-looking restaurant menu or shop page lowers trust in the whole business, so it can hurt the seller even when technically accurate.
4. **Let your users set the line, by market and content type.** Tolerance for AI-generated content differs between regions and between content types, and nobody should assume how. `calibrate.py` measures it from your own feedback, segment by segment. The rubric then refuses to carry evidence from one region or category to another.

## What you get back

Verdict (Publish, Publish with edits, Hold for review, Reject) · Classification (Human-led, AI-assisted and acceptable, AI-heavy and needs work, Slop) · AI involvement (declared, never guessed) · Context (region and content type) · a seven-dimension scorecard with quotes (accuracy and fit, specificity, originality, usefulness, voice and authenticity, clarity, discoverability) · slop signals · what users say · effect on the seller · up to five fixes.

## Use it

### Claude Code
```sh
mkdir -p ~/.claude/skills/ugc-quality-rubric
cp SKILL.md ~/.claude/skills/ugc-quality-rubric/
```
Then ask: "Review this listing" and paste it, with the region, content type and any feedback you have.

### Any other model: paste
Copy everything below the `---` front matter in `SKILL.md` into your tool's system prompt, then paste the listing as the message.

### Any OpenAI-compatible endpoint: command line
`run.py` uses only the Python standard library (3.8+). No installs.

```sh
# Local model with Ollama (Qwen, Mistral, Llama ...)
ollama pull qwen2.5:14b
(echo "Region: R1. Category: prints."; cat examples/listings/generic.txt) | LLM_MODEL=qwen2.5:14b python3 run.py

# Mistral API
LLM_BASE_URL=https://api.mistral.ai/v1 LLM_API_KEY=... LLM_MODEL=mistral-small-latest \
  python3 run.py examples/listings/generic.txt

# Qwen via Alibaba Cloud (check your region's base URL in their docs)
LLM_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1 LLM_API_KEY=... \
  LLM_MODEL=qwen-plus python3 run.py examples/listings/generic.txt
```

Settings: `LLM_BASE_URL` (default `http://localhost:11434/v1`, which is Ollama), `LLM_MODEL` (required), `LLM_API_KEY` (not needed for local servers), `--temperature` (default 0.2).

## Helper 1: slop lint (evidence for the page)

`slop_lint.py` counts visible patterns: filler phrases, concrete details (sizes, materials, techniques), repeated phrasing, a dominant keyword, and near-duplicate copy across listings. **It is not an AI detector.** Paste its output alongside the listing and the skill uses the counts verbatim.

```sh
python3 slop_lint.py examples/listings/*.txt
```
```
Lint summary (computed by slop_lint.py; counts visible patterns, does not detect AI)
- assisted.txt: 70 words, 0 filler phrases, 5 concrete details (7.1 per 100 words), repeat share 0%, top term 4%
  flags: none
- duplicate.txt: 80 words, 16 filler phrases, 0 concrete details (0.0 per 100 words), repeat share 0%, top term 10%
  flags: 16 filler phrases; almost no concrete details (sizes, materials, techniques); one term dominates the text (possible keyword stuffing)
- generic.txt: 80 words, 16 filler phrases, 0 concrete details (0.0 per 100 words), repeat share 0%, top term 10%
  flags: 16 filler phrases; almost no concrete details (sizes, materials, techniques); one term dominates the text (possible keyword stuffing)
- specific.txt: 96 words, 0 filler phrases, 14 concrete details (14.6 per 100 words), repeat share 0%, top term 4%
  flags: none
- Near-duplicate copy: duplicate.txt and generic.txt (similarity 85%)
```

Note that `assisted.txt` is polished, structured copy and is not flagged, because it is specific and true. `generic.txt` is flagged whatever tool wrote it.

## Helper 2: calibration (how much AI your users tolerate)

`calibrate.py` reads a CSV of listings (`listing_id, ai_level, views, orders, ai_reports, not_as_described`, plus optional `region` and `category`). `ai_level` runs from 0 (no AI) to 4 (fully automated). For each level it compares conversion, not-as-described rate and "looks generated" reports against the baseline level, and names the highest level with no measurable harm.

```sh
python3 calibrate.py your-data.csv --segment-by region,category
```

On the included example data, tolerance differs by segment. Highest AI level with no measurable harm:

| Region | Category | Highest acceptable level |
|---|---|---|
| R1 | menus | 2 (Drafting help, human edited) |
| R1 | prints | 3 (Generated, light review) |
| R2 | menus | 1 (Polish (grammar, translation)) |
| R2 | prints | 2 (Drafting help, human edited) |
| R3 | menus | 0 (No AI) |
| R3 | prints | 1 (Polish (grammar, translation)) |

One segment in detail:

```
### region=R3 / category=menus
| Level | Listings | Conversion | Not as described | Reports per 1,000 views | Result |
|---|---|---|---|---|---|
| 0 No AI | 8 | 3.99% | 1.5% | 0.6 | baseline |
| 1 Polish (grammar, translation) | 8 | 2.78% | 5.8% | 4.8 | worse on conversion, not-as-described, reports of generated content |
| 2 Drafting help, human edited | 8 | 2.88% | 4.0% | 4.8 | worse on conversion, not-as-described, reports of generated content |
| 3 Generated, light review | 8 | 2.78% | 5.3% | 5.2 | worse on conversion, not-as-described, reports of generated content |
| 4 Fully automated | 8 | 2.96% | 3.3% | 5.0 | worse on conversion, reports of generated content |
Highest level with no measurable harm: 0 (No AI)
```

**The example data is invented to demonstrate the tool. Region labels R1 to R3 are placeholders, not claims about any country.** Use your own country or region codes and your own categories.

## Limits you should know

- **Correlation, not cause.** Sellers choose their AI level, and sellers who automate may also differ in other ways. Treat the result as a signal to investigate.
- **Many comparisons mean false alarms.** Each level is tested on three outcomes in every segment. At the usual 5% threshold a level was flagged as harmful by chance in testing, so the default is 1% (`--alpha`). Small segments are marked "not enough data" and never judged.
- **Segments are separate.** Do not carry a conclusion from one region or category to another.
- The lint thresholds are simple and tunable in `slop_lint.py`; its phrase list is English only.
- The prompt has not been benchmarked across models.

## What is tested

`python3 -m unittest discover -s tests` covers the runner (against a fake OpenAI-compatible server), the lint, and the calibration maths against hand-calculated values.

## License

[MIT](LICENSE)
