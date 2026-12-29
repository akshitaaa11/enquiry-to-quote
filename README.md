# Enquiry-to-Quote for 3D Printing Shops

**Live demo: [enquiry-to-quote-m4p1.onrender.com](https://enquiry-to-quote-m4p1.onrender.com)**

Turns a messy customer message and a sliced G-code file into an itemised quote and a draft reply.

**AI reads the text. Python does the maths. A person approves the reply.**

![The dashboard with the Complete sample loaded](docs/screenshot.png)

## The problem

Customers often send enquiries like this:

> "Hi, need 50 pcs of this in black PLA, by Friday. What will it cost?"

Before replying, someone has to find the order details, notice what is missing, work out the cost and write a response. This tool puts those steps on one screen.

## How it works

```mermaid
flowchart LR
    A[Customer message] --> B[LLM extracts fields]
    B --> C[Code checks the evidence]
    D[Sliced G-code] --> E[Parser reads time and filament]
    C --> F[Person reviews and corrects]
    E --> F
    F --> G[Python calculates quote]
    G --> H[Draft reply]
    H --> I[Person approves and sends]
```

1. **Extract.** The LLM returns quantity, material, colour, size and deadline, each with the exact words it came from.
2. **Check.** If the quoted words are not an exact part of the message, the field is marked missing. The evidence is highlighted in the message.
3. **Parse.** Print time and filament use are read from comments the slicer wrote into the G-code.
4. **Review.** Every field, plate value and rate can be edited, and the quote updates straight away.
5. **Quote.** A plain Python function calculates the price using the shop's own rates.
6. **Reply.** If quantity or material is missing, the draft asks for the missing details and gives no price. Otherwise it is a quote, which also asks for any missing colour, size or deadline. The user edits and approves it, then copies it. The app never sends anything.

The dashboard has three steps: **Understand**, **Calculate** and **Reply**. Three buttons marked "Saved sample" (complete, missing details and Hinglish) show the whole flow without an API key. Their details were prepared by hand, not by the model.

## Pricing

```text
plates            = ceil(quantity / pieces per plate)
material          = plates x grams per plate / 1000 x filament price per kg
machine           = plates x hours per plate x machine rate per hour
labour            = setup fee + quantity x finishing cost per piece
failure allowance = (material + machine) x failure %
cost              = material + machine + labour + failure allowance
quote             = cost x (1 + markup %)
```

### Worked example

The rates below are sample values, not real shop prices.

| Input | Value |
|---|---|
| Quantity | 50, one per plate |
| Filament | 25 g per plate at ₹1,000/kg |
| Print time | 1.5 hours per plate at ₹30/hour |
| Labour | ₹200 setup + ₹10 per piece |
| Failure allowance | 5% |
| Markup | 30% |

| Line | Amount |
|---|---|
| Material | ₹1,250.00 |
| Machine | ₹2,250.00 |
| Labour | ₹700.00 |
| Failure allowance | ₹175.00 |
| **Cost** | **₹4,375.00** |
| Markup | ₹1,312.50 |
| **Quote** | **₹5,687.50 (₹113.75 per piece)** |

GST and delivery are not included.

## Supported G-code

| Slicer | Print time | Filament |
|---|---|---|
| PrusaSlicer | `; estimated printing time (normal mode) = 1h 30m 0s` | `; filament used [g] = 25.0` |
| Cura | `;TIME:5400` | `;Filament used: 8.4m`, converted to grams |

Cura gives filament length, not weight. The app converts it with a filament diameter (1.75 mm to start) and a typical density for PLA, PETG, ABS or TPU. Both are shown and can be edited. For any other material, the user enters the density.

If a value is not found, the user enters it manually. The app does not estimate it. This also applies to files that use more than one filament, and to binary G-code (`.bgcode`), which is not supported. Pieces per plate is always entered by the user.

The files in `samples/` are short, handwritten examples of each format, not real prints.

## Evaluation

**Not run yet.** The test set has 20 enquiries with 5 fields each, giving 100 fields. The enquiries were drafted with Claude Code and approved by me. They include missing details, spelling mistakes, Hinglish and conflicting instructions.

| Field | Correct out of 20 |
|---|---|
| Quantity | `TODO` |
| Material | `TODO` |
| Colour | `TODO` |
| Size | `TODO` |
| Deadline | `TODO` |
| **Total** | **`TODO` / 100** |

**What it got wrong:** `TODO: describe real failures from the evaluation run`

To run it, add a Groq key as described below. Then:

```bash
python evaluate.py
```

The script makes 20 Groq calls and lists every mistake. Case and spacing are ignored when answers are compared, and some fields accept more than one wording. If any call still fails after retries, it prints no score.

## Run it locally

Requires Python 3.11 or later and [Node.js](https://nodejs.org) 22 or later. A [Groq](https://console.groq.com) API key, available on its free plan, is needed only for automatic extraction.

```bash
git clone https://github.com/akshitaaa11/enquiry-to-quote.git
cd enquiry-to-quote
pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
```

Make a copy of `.env.example` named `.env` and put your key in it. Git ignores `.env`, so it is never committed.

```text
GROQ_API_KEY=your-key
GROQ_MODEL=openai/gpt-oss-120b
```

Groq retires models from time to time. If this one stops working, choose another from its [model list](https://console.groq.com/docs/models).

```bash
python -m uvicorn server:app
```

Open http://127.0.0.1:8000. Restart the server after changing `.env`.

Without a key, or if the API fails, the app still works: the order fields are filled in by hand.

To run the tests:

```bash
python -m pytest
```

To work on the interface, keep the server running, start `npm --prefix frontend run dev` in a second terminal and open the address it prints.

## Deploy

The `Dockerfile` builds the page and runs the server, so any host that accepts a Dockerfile will do. `render.yaml` sets it up on [Render](https://render.com):

1. Push the repository to GitHub.
2. In Render, choose **New > Blueprint** and select the repository and branch.
3. Enter `GROQ_API_KEY` when Render asks for it.

Anyone who can open the app uses your Groq quota. When the limit is reached, the app falls back to manual entry.

## Project structure

```text
server.py            Web API, also serves the built page
extractor.py         LLM extraction and evidence check
gcode_parser.py      Reads time and filament from G-code
pricing.py           Quote calculation
reply.py             Draft reply templates
evaluate.py          Runs the 20-enquiry evaluation
frontend/            React dashboard
data/enquiries.json  Test enquiries and expected answers
samples/             Sample G-code files and the three saved samples
tests/               Unit and API tests
docs/                README screenshot
requirements.txt     Pinned Python dependencies
.env.example         Template for the key and model
Dockerfile           Builds and runs the whole app
render.yaml          Render settings
```

## Design decisions

- **The LLM never calculates a price.** The same inputs always give the same quote, and the formula can be tested.
- **Missing means missing.** A wrong guess about quantity or material costs more than a follow-up question.
- **Replies use templates.** The model cannot add a price or promise that nobody approved.

## Limitations

- Slicer times are estimates, and real prints can take longer.
- The evidence check proves the words are in the message, not that they were understood correctly.
- The evaluation set is small and made up for this project, so real customer messages may give different results.
- It does not check whether a part can be printed or a deadline can be met.
- Customer messages are sent to Groq, an external LLM provider, so avoid entering personal data in the demo.

## Next steps

1. Test on real, anonymised enquiries from a print shop.
2. Support more slicers and multi-material prints.
3. Compare quotes with actual job costs.

## Built with

Python, FastAPI, React, Groq API and pytest. Developed with help from Claude Code.
