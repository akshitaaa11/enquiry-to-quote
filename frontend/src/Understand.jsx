import { Check, LoaderCircle, PenLine, RotateCcw, Sparkles, TriangleAlert } from "lucide-react";
import { FIELDS } from "./labels.js";
import { Card, Input, Notice, NumberInput } from "./ui.jsx";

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
              <small>{names.map((name) => FIELDS[name]).join(" + ")}</small>
            </mark>
          ) : (
            <span key={index}>{text}</span>
          ),
        )}
      </p>
    </div>
  );
}

export default function Understand({ config, order, busy, onMessage, onExtract, onSample, onReset, onField }) {
  const { message, analysed, extracted, fields, sample, notice } = order;
  const evidence = {};
  const notes = {};
  // A fresh page has nothing missing yet.
  const started = analysed !== null || Object.values(fields).some((value) => value.trim());
  for (const name of Object.keys(FIELDS)) {
    const value = fields[name].trim();
    const found = extracted[name];
    if (!value) {
      notes[name] = started && { tone: "missing", note: <><TriangleAlert size={13} aria-hidden /> Missing</> };
    } else if (found?.value != null && String(found.value) === value) {
      evidence[name] = found.evidence;
      notes[name] = { tone: "found", note: <><Check size={13} aria-hidden /> From “{found.evidence}”</> };
    } else {
      notes[name] = { tone: "", note: <><PenLine size={13} aria-hidden /> Entered by you</> };
    }
  }

  return (
    <Card
      id="understand"
      step="1"
      title="Understand"
      description="Paste the customer's message, then check the details found in it."
      action={
        <button className="quiet" onClick={onReset}>
          <RotateCcw size={15} aria-hidden /> Start over
        </button>
      }
    >
      <div className="samples">
        {config.samples.map((item) => (
          <button key={item.name} aria-pressed={sample === item.name} onClick={() => onSample(item)}>
            <span>Saved sample</span>
            {item.name}
          </button>
        ))}
      </div>

      <div className="message-box">
        <label htmlFor="message">Customer message</label>
        <textarea
          id="message"
          rows={4}
          maxLength={5000}
          value={message}
          onChange={(event) => onMessage(event.target.value)}
          placeholder="Hi, need 50 pcs of this in black PLA, by Friday. What will it cost?"
        />
        <div className="message-actions">
          <p>{config.ai_ready ? "Sent to Groq when you extract. Leave out personal data." : "No Groq key is set up. Use a sample or type the details below."}</p>
          <button className="primary" onClick={onExtract} disabled={busy || !message.trim()}>
            {busy ? <LoaderCircle size={16} className="spin" aria-hidden /> : <Sparkles size={16} aria-hidden />}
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

      <div className="field-grid">
        {Object.entries(FIELDS).map(([name, label]) =>
          name === "quantity" ? (
            <NumberInput
              key={name}
              label={label}
              min="1"
              inputMode="numeric"
              value={fields[name]}
              onChange={(value) => onField(name, value)}
              {...notes[name]}
            />
          ) : (
            <Input
              key={name}
              label={label}
              maxLength={100}
              value={fields[name]}
              onChange={(event) => onField(name, event.target.value)}
              {...notes[name]}
            />
          ),
        )}
      </div>
    </Card>
  );
}
