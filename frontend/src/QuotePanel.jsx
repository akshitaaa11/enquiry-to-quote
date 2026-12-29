import { inputLabel } from "./labels.js";
import { Notice } from "./ui.jsx";

export default function QuotePanel({ result, error, pending, fields }) {
  const quote = result?.quote;
  return (
    <section className={`quote ${pending ? "pending" : ""}`} aria-labelledby="quote-title" aria-busy={pending}>
      <h2 id="quote-title">Quote</h2>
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
            <strong>{quote.per_piece}</strong> per piece
          </p>
          <ul className="facts">
            <li>
              {fields.quantity} {fields.quantity === "1" ? "piece" : "pieces"}
            </li>
            <li>
              {quote.plates} {quote.plates === 1 ? "plate" : "plates"}
            </li>
            <li>{fields.material}</li>
          </ul>
          <p className="fine">GST and delivery are not included.</p>
        </>
      )}
    </section>
  );
}
