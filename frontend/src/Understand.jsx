import { CircleCheck, LoaderCircle, PenLine, Sparkles, TriangleAlert } from "lucide-react";
import { FIELDS } from "./labels.js";
import { Card, Notice } from "./ui.jsx";

const escapeRegExp = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Split the message into pieces, each with the fields whose evidence covers it. */
function splitByEvidence(message, evidence) {
  const owners = Array.from({ length: message.length }, () => []);
  for (const [name, words] of Object.entries(evidence)) {
    // Prefer a whole-word match, so "5 cm" is not marked inside "15 cm".
    const whole = message.match(new RegExp(`(?<![\\p{L}\\p{N}])${escapeRegExp(words)}(?![\\p{L}\\p{N}])`, "u"));
    const start = whole ? whole.index : message.indexOf(words);
    if (start < 0) continue;
    for (let i = start; i < start + words.length; i++) owners[i].push(name);
  }
  const pieces = [];
  for (let i = 0; i < message.length; i++) {
    const key = owners[i].join();
    if (pieces.at(-1)?.key === key) pieces.at(-1).text += message[i];
    else pieces.push({ key, names: owners[i], text: message[i] });
  }
  return pieces;
}

function Evidence({ message, evidence }) {
  return (
    <div className="evidence">
      <h3>Evidence in the message</h3>
      <p>
        {splitByEvidence(message, evidence).map(({ names, text }, index) =>
          names.length ? (
            <mark key={index} data-field={names[0]}>
              {text}
              <small>{names.map((name) => FIELDS[name].label).join(" + ")}</small>
            </mark>
          ) : (
            <span key={index}>{text}</span>
          ),
        )}
      </p>
    </div>
  );
}

const STATUS = {
  found: { text: "Found", icon: CircleCheck },
  missing: { text: "Missing", icon: TriangleAlert },
  edited: { text: "Entered by you", icon: PenLine },
};

function FieldRow({ name, value, status, words, onChange }) {
  const { label, icon: Icon } = FIELDS[name];
  const { text, icon: StatusIcon } = STATUS[status] ?? {};
  const number = name === "quantity" && { type: "number", min: 1, inputMode: "numeric" };
  return (
    <div className="row">
      <label htmlFor={`field-${name}`} className="tag" data-field={name}>
        <Icon size={17} aria-hidden /> {label}
      </label>
      <input
        id={`field-${name}`}
        autoComplete="off"
        maxLength={100}
        placeholder="Type here"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onWheel={(event) => event.currentTarget.blur()}
        aria-describedby={`status-${name}`}
        {...number}
      />
      <span className="words">{words && `“${words}”`}</span>
      <span className={`state ${status}`} id={`status-${name}`}>
        {text && <StatusIcon size={17} aria-hidden />} {text}
      </span>
    </div>
  );
}

export default function Understand({ config, order, busy, onMessage, onExtract, onField }) {
  const { message, analysed, extracted, fields, sample, notice } = order;
  // A fresh page has nothing missing yet.
  const started = analysed !== null || Object.values(fields).some((value) => value.trim());
  const evidence = {};
  const statuses = {};
  for (const name of Object.keys(FIELDS)) {
    const value = fields[name].trim();
    const found = extracted[name];
    if (!value) {
      statuses[name] = started ? "missing" : "";
    } else if (found?.value != null && String(found.value) === value) {
      evidence[name] = found.evidence;
      statuses[name] = "found";
    } else {
      statuses[name] = "edited";
    }
  }

  return (
    <>
      <Card
        id="understand"
        step="1"
        title="Understand"
        description="Paste the customer's message, then check the details found in it."
      >
        <div>
          <textarea
            aria-label="Customer message"
            rows={3}
            maxLength={5000}
            value={message}
            onChange={(event) => onMessage(event.target.value)}
            placeholder="Hi, need 50 pcs of this in black PLA, by Friday. What will it cost?"
          />
          <div className="actions">
            <p>
              {config.ai_ready
                ? "Sent to Groq when you extract. Leave out personal data."
                : "No Groq key is set up. Use a sample or type the details below."}
            </p>
            <button className="primary" onClick={onExtract} disabled={busy || !message.trim()}>
              {busy ? <LoaderCircle size={17} className="spin" aria-hidden /> : <Sparkles size={17} aria-hidden />}
              {busy ? "Reading…" : "Extract details"}
            </button>
          </div>
        </div>

        {notice && <Notice tone="warning">{notice}</Notice>}
        {analysed !== null && analysed !== message && (
          <Notice tone="warning">
            The message has changed since the details were filled in. Extract again, or check each one.
          </Notice>
        )}
        {sample && (
          <Notice>
            <strong>Saved sample.</strong> These details were prepared by hand. No AI call was made.
          </Notice>
        )}
        {analysed && Object.keys(evidence).length > 0 && <Evidence message={analysed} evidence={evidence} />}
      </Card>

      <section className="rows" aria-label="Order details">
        <div className="row-head" aria-hidden>
          <span>Detail</span>
          <span>Value</span>
          <span>Customer's words</span>
          <span>Status</span>
        </div>
        {Object.keys(FIELDS).map((name) => (
          <FieldRow
            key={name}
            name={name}
            value={fields[name]}
            status={statuses[name]}
            words={evidence[name]}
            onChange={(value) => onField(name, value)}
          />
        ))}
      </section>
    </>
  );
}
