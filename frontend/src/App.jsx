import { Calculator, MessageSquareText, RotateCcw, Send } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "./api.js";
import Calculate from "./Calculate.jsx";
import { FIELDS, inputLabel, toNumber, toText } from "./labels.js";
import CostFlow from "./CostFlow.jsx";
import QuotePanel from "./QuotePanel.jsx";
import Reply from "./Reply.jsx";
import { Notice } from "./ui.jsx";
import Understand from "./Understand.jsx";

const NO_PLATE = { gcode: null, fileName: "", conversion: { diameter: "", density: "" } };
const EMPTY_ORDER = {
  message: "",
  analysed: null, // the message the current details came from
  extracted: {},
  sample: null,
  notice: null,
  fields: { quantity: "", material: "", colour: "", size: "", deadline: "" },
  plate: { pieces: "", hours: "", grams: "" },
  ...NO_PLATE,
};

const fieldTexts = (extracted) =>
  Object.fromEntries(Object.keys(FIELDS).map((name) => [name, String(extracted[name].value ?? "")]));

const numbers = (texts) => Object.fromEntries(Object.entries(texts).map(([name, text]) => [name, toNumber(text)]));

export default function App() {
  const [config, setConfig] = useState(null);
  const [failure, setFailure] = useState(null);

  useEffect(() => {
    api("config").then(setConfig, (error) => setFailure(error.message));
  }, []);

  if (failure) {
    return (
      <main className="loading">
        <Notice tone="warning">{failure}</Notice>
        <button className="primary" onClick={() => window.location.reload()}>
          Try again
        </button>
      </main>
    );
  }
  return config ? <Dashboard config={config} /> : <main className="loading">Loading…</main>;
}

function Dashboard({ config }) {
  const [order, setOrder] = useState(EMPTY_ORDER);
  const [rates, setRates] = useState(() =>
    Object.fromEntries(Object.entries(config.rates).map(([name, value]) => [name, toText(value)])),
  );
  const [busy, setBusy] = useState(false);
  const [quoteState, setQuoteState] = useState({ request: null, result: null, error: null });
  // Raised whenever the order is replaced, so a late answer for the old one is ignored.
  const orderId = useRef(0);

  const patch = (changes) => setOrder((current) => ({ ...current, ...changes }));
  const densityFor = (material) => toText(config.densities[material.trim().toUpperCase()]);

  // ---------- Quote ----------

  const request = JSON.stringify({
    fields: { ...order.fields, quantity: toNumber(order.fields.quantity) },
    plate: numbers(order.plate),
    rates: numbers(rates),
  });
  const pending = quoteState.request !== request;

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(() => {
      api("quote", JSON.parse(request), controller.signal).then(
        (result) => setQuoteState({ request, result, error: null }),
        (error) => {
          if (error.name === "AbortError") return;
          const message = error.inputs
            ? `Check this value: ${error.inputs.map(inputLabel).join(", ")}.`
            : error.message;
          setQuoteState({ request, result: null, error: message });
        },
      );
    }, 120);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [request]);

  // ---------- Cura length to grams ----------

  const metres = order.gcode?.filament_metres;
  const { diameter, density } = order.conversion;
  useEffect(() => {
    if (!metres) return;
    const setGrams = (grams) => setOrder((current) => ({ ...current, plate: { ...current.plate, grams } }));
    setGrams("");
    if (!(Number(diameter) > 0 && Number(density) > 0)) return;
    const controller = new AbortController();
    api("convert", { metres, diameter: Number(diameter), density: Number(density) }, controller.signal).then(
      (result) => setGrams(toText(result.grams)),
      () => {}, // filament stays empty, and the quote panel says it is needed
    );
    return () => controller.abort();
  }, [metres, diameter, density, order.gcode]);

  // ---------- Actions ----------

  const plateFrom = (gcode, fileName, pieces, material) => ({
    gcode,
    fileName,
    plate: { pieces, hours: toText(gcode.hours), grams: toText(gcode.grams) },
    conversion: { diameter: toText(config.diameter), density: densityFor(material) },
  });

  const loadSample = (sample) => {
    orderId.current += 1;
    setBusy(false);
    const fields = fieldTexts(sample.fields);
    setOrder({
      ...EMPTY_ORDER,
      message: sample.message,
      analysed: sample.message,
      sample: sample.name,
      extracted: sample.fields,
      fields,
      ...plateFrom(sample.gcode, "sample file", String(sample.pieces), fields.material),
    });
  };

  const reset = () => {
    orderId.current += 1;
    setBusy(false);
    setOrder(EMPTY_ORDER);
  };

  const setMaterialDensity = (current, fields) =>
    fields.material === current.fields.material
      ? current.conversion
      : { ...current.conversion, density: densityFor(fields.material) };

  const extract = async () => {
    const { message } = order;
    const id = ++orderId.current;
    // Details from a sample or an earlier customer must not leak into this one.
    const isNew = order.sample || (order.analysed !== null && order.analysed !== message);
    if (isNew) setOrder({ ...EMPTY_ORDER, message });
    else patch({ notice: null });
    setBusy(true);

    const { fields: extracted, error } = await api("extract", { message }).catch((problem) => ({
      error: problem.message,
    }));
    if (id !== orderId.current) return;
    setBusy(false);
    setOrder((current) => {
      if (error) {
        return { ...current, analysed: message, notice: `${error} You can fill in the details by hand.` };
      }
      const fields = fieldTexts(extracted);
      return { ...current, analysed: message, extracted, fields, conversion: setMaterialDensity(current, fields) };
    });
  };

  const readFile = async (file) => {
    const id = orderId.current;
    const form = new FormData();
    form.append("file", file);
    const gcode = await api("gcode", form).catch((error) => ({
      slicer: null,
      hours: null,
      grams: null,
      filament_metres: null,
      notes: [error.message],
    }));
    if (id !== orderId.current) return;
    setOrder((current) => ({ ...current, ...plateFrom(gcode, file.name, current.plate.pieces, current.fields.material) }));
  };

  const setField = (name, value) =>
    setOrder((current) => {
      const fields = { ...current.fields, [name]: value };
      return { ...current, fields, conversion: setMaterialDensity(current, fields) };
    });

  const { result, error } = quoteState;
  const hasFields = Object.values(order.fields).some((value) => value.trim());
  const steps = [
    {
      id: "understand",
      name: "Understand",
      icon: MessageSquareText,
      done: Boolean(order.fields.quantity && order.fields.material.trim()),
    },
    { id: "calculate", name: "Calculate", icon: Calculator, done: Boolean(result?.quote) },
    { id: "reply", name: "Reply", icon: Send, done: false },
  ];
  const current = steps.find((step) => !step.done).id;

  return (
    <div className="shell">
      <nav className="rail" aria-label="Steps">
        <img src="/favicon.svg" alt="" width="50" height="50" />
        <ol>
          {steps.map(({ id, name, icon: Icon }) => (
            <li key={id}>
              <a href={`#${id}`} aria-current={id === current ? "step" : undefined}>
                <span>
                  <Icon size={21} aria-hidden />
                </span>
                {name}
              </a>
            </li>
          ))}
        </ol>
      </nav>

      <div className="stage">
        <main className="work">
          <header className="top">
            <h1>Enquiry to Quote</h1>
            <p className={`key-state ${config.ai_ready ? "on" : ""}`}>
              {config.ai_ready ? "Groq key set" : "Manual mode, no key"}
            </p>
            <button className="round" onClick={reset}>
              <RotateCcw size={18} aria-hidden /> Start over
            </button>
          </header>

          <div className="samples">
            {config.samples.map((sample) => (
              <button key={sample.name} aria-pressed={order.sample === sample.name} onClick={() => loadSample(sample)}>
                <span>
                  <small>Saved sample</small>
                  {sample.name}
                </span>
                <b>{order.sample === sample.name ? "Open" : "Try"}</b>
              </button>
            ))}
          </div>

          <Understand
            config={config}
            order={order}
            busy={busy}
            onMessage={(message) => patch({ message })}
            onExtract={extract}
            onField={setField}
          />
          <Calculate
            order={order}
            rates={rates}
            onFile={readFile}
            onPlate={(name, value) => setOrder((now) => ({ ...now, plate: { ...now.plate, [name]: value } }))}
            onConversion={(name, value) =>
              setOrder((now) => ({ ...now, conversion: { ...now.conversion, [name]: value } }))
            }
            onRate={(name, value) => setRates((now) => ({ ...now, [name]: value }))}
          />
          {!error && result?.quote && <CostFlow quote={result.quote} pending={pending} />}
        </main>

        <aside className="panel">
          <div className="panel-scroll">
            <QuotePanel result={result} error={error} pending={pending} fields={order.fields} />
            <Reply result={result} hasFields={hasFields} pending={pending} />
          </div>
        </aside>
      </div>
    </div>
  );
}
