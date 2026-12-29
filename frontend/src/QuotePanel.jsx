import { useState } from "react";
import { inputLabel } from "./labels.js";
import { Notice } from "./ui.jsx";

const PARTS = {
  material: "Material",
  machine: "Machine time",
  labour: "Labour",
  failure_allowance: "Failure allowance",
  markup: "Markup",
};

export default function QuotePanel({ result, error, pending }) {
  const [active, setActive] = useState(null);
  const quote = result?.quote;

  return (
    <aside className={`quote ${pending ? "pending" : ""}`} aria-label="Quote" aria-busy={pending}>
      <h2>Quote</h2>
      {error && <Notice tone="warning">{error}</Notice>}
      {!error && !quote && (
        <>
          <p className="total empty">₹ —</p>
          {result && (
            <div className="needed">
              <p>Still needed</p>
              <ul>
                {result.needed.map((name) => (
                  <li key={name}>{inputLabel(name)}</li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
      {!error && quote && (
        <>
          <p className="total" data-testid="total" aria-live="polite">
            {quote.amounts.total}
          </p>
          <p className="per-piece">
            <strong>{quote.per_piece}</strong> per piece, {quote.plates} {quote.plates === 1 ? "plate" : "plates"}
          </p>

          <div className="bar" aria-hidden>
            {Object.keys(PARTS).map(
              (name) =>
                quote.shares[name] > 0 && (
                  <span
                    key={name}
                    data-part={name}
                    className={active && active !== name ? "dim" : ""}
                    style={{ flexGrow: quote.shares[name] }}
                    onMouseEnter={() => setActive(name)}
                    onMouseLeave={() => setActive(null)}
                  />
                ),
            )}
          </div>

          <table>
            <caption>Cost breakdown</caption>
            <tbody>
              {Object.entries(PARTS).map(([name, label]) => (
                <Row key={name} name={name} label={label} quote={quote} active={active} onActive={setActive} />
              ))}
            </tbody>
          </table>
          <p className="fine">GST and delivery are not included.</p>
        </>
      )}
    </aside>
  );
}

function Row({ name, label, quote, active, onActive }) {
  const share = quote.shares[name] * 100;
  return (
    <>
      {name === "markup" && (
        <tr className="subtotal">
          <th scope="row">Cost</th>
          <td />
          <td>{quote.amounts.cost}</td>
        </tr>
      )}
      <tr
        className={active === name ? "active" : ""}
        onMouseEnter={() => onActive(name)}
        onMouseLeave={() => onActive(null)}
      >
        <th scope="row">
          <i data-part={name} aria-hidden />
          {label}
        </th>
        <td className="share">{share > 0 && share < 1 ? "<1" : Math.round(share)}%</td>
        <td>{quote.amounts[name]}</td>
      </tr>
    </>
  );
}
