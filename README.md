# Enquiry-to-Quote for 3D Printing Shops

**Live demo: [enquiry-to-quote-m4p1.onrender.com](https://enquiry-to-quote-m4p1.onrender.com)**

Turns a messy customer message and a sliced G-code file into an itemised quote and a draft reply.

**AI reads the text. Python does the maths. A person approves the reply.**

- Screenshot: `ADD_SCREENSHOT`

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
2. **Check.** If the quoted words do not appear in the message, the field is marked missing.
3. **Parse.** Print time and filament use are read from comments the slicer wrote into the G-code.
4. **Review.** The user can correct every field before a price is calculated.
5. **Quote.** A plain Python function calculates the price using the shop's own rates.
6. **Reply.** The app drafts a quote, or asks for the missing details. It never sends anything.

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

If the values are not found, the user enters them manually. The app does not estimate them.

## Evaluation

The extractor is tested on 20 enquiries with 5 fields each, giving 100 fields. I wrote the enquiries myself. They include missing details, spelling mistakes, Hinglish and conflicting instructions.

| Field | Correct out of 20 |
|---|---|
| Quantity | `TODO` |
| Material | `TODO` |
| Colour | `TODO` |
| Size | `TODO` |
| Deadline | `TODO` |
| **Total** | **`TODO` / 100** |

**What it got wrong:** `TODO: describe real failures from the evaluation run`

To reproduce:

```bash
python evaluate.py
```

## Run it locally

Requires Python 3.10 or later and a Gemini API key.

```bash
git clone ADD_REPO_URL
cd ADD_REPO_NAME
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml`. Do not commit this file.

```toml
GEMINI_API_KEY = "your-key"
GEMINI_MODEL = "your-model-name"
```

```bash
streamlit run app.py
pytest
```

Without a key, the app still works: the order fields are filled in by hand.

## Project structure

```text
app.py               Streamlit interface
extractor.py         LLM extraction and evidence check
gcode_parser.py      Reads time and filament from G-code
pricing.py           Quote calculation
reply.py             Draft reply templates
evaluate.py          Runs the 20-enquiry evaluation
data/enquiries.json  Test enquiries and expected answers
samples/             Sample G-code files
tests/               Unit tests
```

## Design decisions

- **The LLM never calculates a price.** The same inputs always give the same quote, and the formula can be tested.
- **Missing means missing.** A wrong guess about quantity or material costs more than a follow-up question.
- **Replies use templates.** The model cannot add a price or promise that nobody approved.

## Limitations

- Slicer times are estimates, and real prints can take longer.
- The evidence check proves the words are in the message, not that they were understood correctly.
- The evaluation set is small and written by the developer, so real customer messages may give different results.
- It does not check whether a part can be printed or a deadline can be met.
- Customer messages are sent to an external LLM provider, so avoid entering personal data in the demo.

## Next steps

1. Test on real, anonymised enquiries from a print shop.
2. Support more slicers and multi-material prints.
3. Compare quotes with actual job costs.

## Built with

Python, Streamlit, Gemini API and pytest. Developed with help from Claude Code.
