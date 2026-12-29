"""Streamlit interface: Understand, Calculate, Reply."""

import json
import re
from html import escape
from pathlib import Path

import streamlit as st

import reply
from extractor import FIELDS, MAX_QUANTITY, ExtractionError, check_evidence, extract, load_settings
from gcode_parser import DEFAULT_DIAMETER_MM, density_for, format_hours, metres_to_grams, parse_gcode
from pricing import Rates, calculate_quote, money

SAMPLES_DIR = Path(__file__).parent / "samples"
LABELS = {name: name.capitalize() for name in FIELDS}
# Dark text on pale backgrounds, readable in both light and dark themes.
MARK_COLOURS = {
    "quantity": "#FDE68A",
    "material": "#A7F3D0",
    "colour": "#FBCFE8",
    "size": "#BFDBFE",
    "deadline": "#FED7AA",
}
PLATE_LABELS = {
    "pieces_per_plate": "pieces per plate",
    "plate_hours": "print time per plate",
    "plate_grams": "filament per plate",
}
RATE_INPUTS = {
    "filament_per_kg": ("Filament price (₹/kg)", 50.0),
    "machine_per_hour": ("Machine rate (₹/hour)", 5.0),
    "setup_fee": ("Setup fee (₹)", 50.0),
    "finishing_per_piece": ("Finishing (₹/piece)", 1.0),
    "failure_percent": ("Failure allowance (%)", 1.0),
    "markup_percent": ("Markup (%)", 5.0),
}


# ---------- State ----------


def init_state() -> None:
    state = st.session_state
    if "ready" in state:
        return
    state.ready = True
    state.message = ""
    state.upload_id = 0
    for name, value in vars(Rates()).items():
        state[f"rate_{name}"] = value
    clear_order()


def clear_order() -> None:
    """Forget everything that belongs to one customer. Rates stay."""
    state = st.session_state
    state.analysed_message = None
    state.extracted = {}
    state.sample = None
    state.notice = None
    for name in FIELDS:
        state[f"field_{name}"] = None
    state.pieces_per_plate = None
    clear_plate()
    state.upload_id += 1  # a new key empties the file uploader


def clear_plate() -> None:
    state = st.session_state
    state.gcode = None
    state.plate_hours = None
    state.plate_grams = None
    state.density_for = None
    state.conversion = None


def apply_gcode(data: bytes, source: str) -> None:
    clear_plate()
    state = st.session_state
    state.gcode_source = source
    state.gcode = parse_gcode(data)
    state.plate_hours = state.gcode.hours
    state.plate_grams = state.gcode.grams


def apply_extraction(extraction) -> None:
    state = st.session_state
    state.extracted = extraction.model_dump()
    for name, item in state.extracted.items():
        state[f"field_{name}"] = item["value"]


# ---------- Callbacks ----------


def load_sample(sample: dict) -> None:
    clear_order()
    state = st.session_state
    state.message = state.analysed_message = sample["message"]
    state.sample = sample["name"]
    apply_extraction(check_evidence(sample["fields"], sample["message"]))
    apply_gcode((SAMPLES_DIR / sample["gcode"]).read_bytes(), "sample ")
    state.pieces_per_plate = sample["pieces_per_plate"]


def run_extraction() -> None:
    state = st.session_state
    message = state.message or ""
    # Details from a sample or an earlier customer must not leak into this one.
    if state.sample or state.analysed_message not in (None, message):
        clear_order()
    state.notice = None
    try:
        apply_extraction(extract(message, *load_settings()))
        state.analysed_message = message
    except ExtractionError as error:
        state.notice = f"{error} You can fill in the order details by hand."
        if message.strip():
            state.analysed_message = message


def start_over() -> None:
    clear_order()
    st.session_state.message = ""


def on_upload(key: str) -> None:
    uploaded = st.session_state.get(key)
    if uploaded is None:
        clear_plate()
    else:
        apply_gcode(uploaded.getvalue(), "")


def approve() -> None:
    st.session_state.approved_text = st.session_state.reply_text


# ---------- Helpers ----------


def current_fields() -> dict:
    fields = {}
    for name in FIELDS:
        value = st.session_state[f"field_{name}"]
        fields[name] = (value.strip() or None) if isinstance(value, str) else value
    return fields


def is_supported(name: str, value) -> bool:
    """True while the field still holds the value its evidence was given for."""
    item = st.session_state.extracted.get(name)
    return bool(item) and value is not None and item["value"] == value


def highlight(message: str, evidence: dict[str, str]) -> str:
    """Return the message as safe HTML with each field's evidence marked."""
    owners: list[list[str]] = [[] for _ in message]
    for name, words in evidence.items():
        whole = re.search(rf"(?<!\w){re.escape(words)}(?!\w)", message)
        start = whole.start() if whole else message.find(words)
        if start < 0:
            continue
        for position in range(start, start + len(words)):
            owners[position].append(name)

    parts, start = [], 0
    for end in range(1, len(message) + 1):
        if end < len(message) and owners[end] == owners[start]:
            continue
        text, names = escape(message[start:end]), owners[start]
        if names:
            label = " + ".join(LABELS[name] for name in names)
            text = (
                f'<mark style="background:{MARK_COLOURS[names[0]]};color:#1F2937;padding:2px 5px;'
                f'border-radius:5px;">{text}'
                f'<span style="font-size:0.7em;font-weight:600;margin-left:5px;">{label}</span></mark>'
            )
        parts.append(text)
        start = end
    return (
        '<div style="white-space:pre-wrap;overflow-wrap:anywhere;line-height:2.1;padding:14px 16px;'
        'border:1px solid rgba(128,128,128,0.35);border-radius:8px;">' + "".join(parts) + "</div>"
    )


def small_text(text: str) -> None:
    """Show text that may quote the customer, without interpreting it."""
    st.html(f'<div style="font-size:0.82rem;opacity:0.75;margin-top:-10px;">{escape(text)}</div>')


def step(number: int, title: str, description: str) -> None:
    st.subheader(f"{number}. {title}", divider="gray")
    st.caption(description)


# ---------- Step 1 ----------


def render_understand() -> dict:
    state = st.session_state
    step(1, "Understand", "Paste the customer's message, then check the details found in it.")

    samples = json.loads((SAMPLES_DIR / "saved_samples.json").read_text(encoding="utf-8"))
    for column, sample in zip(st.columns(len(samples)), samples):
        column.button(
            f"Saved sample: {sample['name']}",
            key=f"sample_{sample['name']}",
            on_click=load_sample,
            args=(sample,),
            width="stretch",
        )

    left, right = st.columns(2, gap="large")
    with left:
        st.text_area(
            "Customer message",
            key="message",
            height=130,
            max_chars=5000,
            placeholder="Hi, need 50 pcs of this in black PLA, by Friday. What will it cost?",
            help="The message is sent to Google Gemini when you extract details. Leave out personal data.",
        )
        extract_column, clear_column = st.columns([2, 1])
        extract_column.button("Extract details", type="primary", on_click=run_extraction, width="stretch")
        clear_column.button("Start over", on_click=start_over, width="stretch")

    with right:
        first, second = st.columns(2)
        with first:
            st.number_input("Quantity", key="field_quantity", min_value=1, max_value=MAX_QUANTITY, step=1, value=None)
            quantity_note = st.container()
            st.text_input("Colour", key="field_colour", value=None, max_chars=100)
            colour_note = st.container()
            st.text_input("Deadline", key="field_deadline", value=None, max_chars=100)
            deadline_note = st.container()
        with second:
            st.text_input("Material", key="field_material", value=None, max_chars=100)
            material_note = st.container()
            st.text_input("Size", key="field_size", value=None, max_chars=100)
            size_note = st.container()
        notes = {
            "quantity": quantity_note,
            "material": material_note,
            "colour": colour_note,
            "size": size_note,
            "deadline": deadline_note,
        }

    fields = current_fields()
    evidence = {}
    for name in FIELDS:
        with notes[name]:
            if fields[name] is None:
                small_text("⚠ Missing")
            elif is_supported(name, fields[name]):
                evidence[name] = state.extracted[name]["evidence"]
                small_text(f"✓ From “{evidence[name]}”")
            else:
                small_text("✎ Entered by you")

    with left:
        if state.notice:
            st.warning(state.notice)
        if state.analysed_message is not None and state.message != state.analysed_message:
            st.warning("The message has changed since the details were filled in. Extract again or check each field.")
        if state.sample:
            st.badge("Saved sample", color="blue")
            st.caption("Prepared in advance by hand. No AI call was made.")
        if state.analysed_message and evidence:
            st.html(highlight(state.analysed_message, evidence))
    return fields


# ---------- Step 2 ----------


def render_calculate(fields: dict):
    step(2, "Calculate", "Add the sliced file and your rates. The quote updates as you change them.")
    left, right = st.columns(2, gap="large")
    with left:
        render_plate(fields["material"])
        with st.container(border=True):
            st.markdown("**Shop rates**")
            st.caption("These start as sample values. Replace them with your own.")
            columns = st.columns(2)
            for index, (name, (label, increment)) in enumerate(RATE_INPUTS.items()):
                columns[index % 2].number_input(
                    label, key=f"rate_{name}", min_value=0.0, max_value=1e7, step=increment, value=None, format="%.2f"
                )
    with right:
        return render_quote(fields)


def render_plate(material: str | None) -> None:
    state = st.session_state
    with st.container(border=True):
        st.markdown("**One plate**")
        key = f"upload_{state.upload_id}"
        st.file_uploader(
            "Sliced G-code from PrusaSlicer or Cura",
            key=key,
            type=["gcode", "gco", "g", "bgcode"],
            on_change=on_upload,
            args=(key,),
        )
        info = state.gcode
        if info:
            found = [format_hours(info.hours)] if info.hours else []
            if info.grams:
                found.append(f"{info.grams:g} g")
            if info.filament_metres:
                found.append(f"{info.filament_metres:g} m of filament")
            if found:
                st.success(f"Read from {state.gcode_source}{info.slicer} file: {', '.join(found)}")
            for note in info.notes:
                st.warning(note)
            if info.filament_metres:
                render_conversion(info.filament_metres, material)

        st.number_input(
            "Pieces per plate",
            key="pieces_per_plate",
            min_value=1,
            max_value=MAX_QUANTITY,
            step=1,
            value=None,
            help="How many pieces the sliced file prints at once.",
        )
        first, second = st.columns(2)
        first.number_input(
            "Print time (hours)", key="plate_hours", min_value=0.0, max_value=1e5, step=0.25, value=None, format="%.2f"
        )
        second.number_input(
            "Filament (g)", key="plate_grams", min_value=0.0, max_value=1e6, step=1.0, value=None, format="%.2f"
        )


def render_conversion(metres: float, material: str | None) -> None:
    """Cura reports length, so convert it with a diameter and density the user can see."""
    state = st.session_state
    if state.density_for != (material,):
        state.density_for = (material,)
        state.density = density_for(material)
        state.setdefault("diameter", DEFAULT_DIAMETER_MM)
    st.caption("Cura gives filament length. Check these values, which convert it to grams.")
    first, second = st.columns(2)
    diameter = first.number_input(
        "Filament diameter (mm)", key="diameter", min_value=0.1, max_value=10.0, step=0.05, value=None
    )
    density = second.number_input(
        "Density (g/cm³)", key="density", min_value=0.1, max_value=20.0, step=0.01, value=None
    )
    if state.conversion != (metres, diameter, density):
        state.conversion = (metres, diameter, density)
        ready = diameter and density
        state.plate_grams = round(metres_to_grams(metres, diameter, density), 2) if ready else None
    if not density:
        st.info("Enter the material in step 1 or a density here to convert length to grams.")


def render_quote(fields: dict):
    """Show the quote, or what is still needed for one."""
    state = st.session_state
    rates = {name: state[f"rate_{name}"] for name in RATE_INPUTS}
    needed = [name for name in reply.REQUIRED_FOR_QUOTE if not fields[name]]
    needed += [label for key, label in PLATE_LABELS.items() if not state[key]]
    needed += [RATE_INPUTS[name][0] for name, value in rates.items() if value is None]

    with st.container(border=True):
        st.markdown("**Quote**")
        if needed:
            st.info("Still needed for a quote:\n\n" + "\n".join(f"- {item}" for item in needed))
            return None
        try:
            quote = calculate_quote(
                fields["quantity"], state.pieces_per_plate, state.plate_grams, state.plate_hours, Rates(**rates)
            )
        except (ValueError, ArithmeticError) as error:
            st.error(f"The quote could not be calculated. {error}")
            return None

        total, each, plates = st.columns([2, 2, 1])
        total.metric("Total", money(quote.total))
        each.metric("Per piece", money(quote.per_piece))
        plates.metric("Plates", quote.plates)

        grams, hours = f"{state.plate_grams:,.2f} g", f"{state.plate_hours:,.2f} h"
        st.html(
            breakdown_table(
                [
                    ("Material", f"{quote.plates} × {grams} × ₹{rates['filament_per_kg']:,.2f}/kg", quote.material),
                    ("Machine", f"{quote.plates} × {hours} × ₹{rates['machine_per_hour']:,.2f}/h", quote.machine),
                    (
                        "Labour",
                        f"₹{rates['setup_fee']:,.2f} + {quote.quantity} × ₹{rates['finishing_per_piece']:,.2f}",
                        quote.labour,
                    ),
                    (
                        "Failure allowance",
                        f"{rates['failure_percent']:g}% of material and machine",
                        quote.failure_allowance,
                    ),
                    ("Cost", "", quote.cost),
                    ("Markup", f"{rates['markup_percent']:g}% of cost", quote.markup),
                    ("Quote", "", quote.total),
                ]
            )
        )
        st.caption("GST and delivery are not included.")
        return quote


def breakdown_table(rows: list[tuple]) -> str:
    body = ""
    for label, working, amount in rows:
        bold = "font-weight:700;" if label in ("Cost", "Quote") else ""
        cell = f"padding:8px 4px;border-top:1px solid rgba(128,128,128,0.3);{bold}"
        body += (
            f'<tr><td style="{cell}">{label}<div style="font-size:0.78rem;opacity:0.7;">{working}</div></td>'
            f'<td style="{cell}text-align:right;white-space:nowrap;">{money(amount)}</td></tr>'
        )
    return f'<table style="width:100%;border-collapse:collapse;">{body}</table>'


# ---------- Step 3 ----------


def render_reply(fields: dict, quote) -> None:
    state = st.session_state
    step(3, "Reply", "Review and edit the draft, then approve it. The app never sends anything.")

    if not any(fields.values()):
        st.info("The draft reply appears here once there are order details in step 1.")
        return
    if quote:
        draft = reply.draft_quote(fields, quote)
    elif not reply.can_quote(fields):
        draft = reply.draft_questions(fields)
    else:
        st.info("Finish step 2 to draft the quote.")
        return

    # A new draft replaces old text, so an outdated price can never be left in it.
    if state.get("draft") != draft or "reply_text" not in state:
        state.draft = state.reply_text = draft
        state.approved_text = None
    st.text_area("Draft reply", key="reply_text", height=380)
    st.caption("Changing the order, plate or rates rebuilds this draft and replaces your edits.")
    st.button("Approve reply", type="primary", on_click=approve, disabled=not state.reply_text.strip())

    if state.approved_text and state.approved_text == state.reply_text:
        st.success("Approved. Copy the reply and send it yourself.")
        st.code(state.approved_text, language=None, wrap_lines=True)
    elif state.approved_text:
        st.warning("You edited the reply after approving it. Approve it again to copy it.")


def main() -> None:
    st.set_page_config(page_title="Enquiry to Quote", page_icon="🧾", layout="wide")
    init_state()
    st.title("Enquiry to Quote")
    st.markdown("For 3D printing shops. AI reads the text, Python does the maths, and you approve the reply.")
    if not all(load_settings()):
        st.info("No Gemini key is set up. Try a saved sample, or fill in the details by hand.")

    fields = render_understand()
    quote = render_calculate(fields)
    render_reply(fields, quote)


main()
