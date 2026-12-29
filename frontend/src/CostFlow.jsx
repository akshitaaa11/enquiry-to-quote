import { useState } from "react";

const PARTS = {
  material: "Material",
  machine: "Machine time",
  labour: "Labour",
  failure_allowance: "Failure allowance",
  markup: "Markup",
};

// The drawing stretches sideways to fit; heights match the rows in styles.css.
const WIDTH = 400;
const ROW = 58;
const HEIGHT = ROW * Object.keys(PARTS).length;
const THICKNESS = 130; // the whole quote

/** One ribbon per cost, as thick as its share of the quote. */
function ribbons(shares) {
  let top = (HEIGHT - THICKNESS) / 2;
  return Object.keys(PARTS).map((name, index) => {
    const size = shares[name] * THICKNESS;
    const left = top;
    top += size;
    const drawn = size > 0 ? Math.max(size, 2) : 0;
    const right = ROW * (index + 0.5) - drawn / 2;
    const bend = WIDTH / 2;
    return {
      name,
      path:
        `M0 ${left} C${bend} ${left} ${bend} ${right} ${WIDTH} ${right} V${right + drawn} ` +
        `C${bend} ${right + drawn} ${bend} ${left + drawn} 0 ${left + drawn} Z`,
    };
  });
}

export default function CostFlow({ quote, pending }) {
  const [active, setActive] = useState(null);
  const { amounts, shares } = quote;
  const hover = (name) => ({ onMouseEnter: () => setActive(name), onMouseLeave: () => setActive(null) });
  const dim = (name) => (active && active !== name ? "dim" : "");

  return (
    <section className={`card flow ${pending ? "pending" : ""}`} aria-labelledby="flow-title">
      <h2 id="flow-title">Cost breakdown</h2>

      <div className="flow-line">
        <p>
          <small>Cost</small>
          {amounts.cost}
        </p>
        <i />
        <p className="gain">
          <small>Markup</small>+{amounts.markup}
        </p>
        <i />
        <p>
          <small>Quote</small>
          {amounts.total}
        </p>
      </div>

      <div className="flow-chart">
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} preserveAspectRatio="none" aria-hidden>
          {ribbons(shares).map(({ name, path }) => (
            <path key={name} d={path} data-part={name} className={dim(name)} {...hover(name)} />
          ))}
        </svg>
        <dl>
          {Object.entries(PARTS).map(([name, label]) => (
            <div key={name} data-part={name} className={dim(name)} {...hover(name)}>
              <dt>{label}</dt>
              <dd>{amounts[name]}</dd>
              <dd className="share">{percent(shares[name])}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}

function percent(share) {
  return share > 0 && share < 0.01 ? "<1%" : `${Math.round(share * 100)}%`;
}
