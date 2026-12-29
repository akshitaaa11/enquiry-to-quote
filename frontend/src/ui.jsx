import { CircleAlert, Info } from "lucide-react";
import { useId } from "react";

export function Card({ id, step, title, description, action, className = "card", children }) {
  return (
    <section className={className} id={id} aria-labelledby={`${id}-title`}>
      <header className="card-head">
        {step && <span className="step-number">{step}</span>}
        <div>
          <h2 id={`${id}-title`}>{title}</h2>
          {description && <p>{description}</p>}
        </div>
        {action}
      </header>
      {children}
    </section>
  );
}

export function Input({ label, unit, note, tone, ...props }) {
  const id = useId();
  return (
    <div className={`input ${tone ?? ""}`}>
      <label htmlFor={id}>{label}</label>
      <div className="input-box">
        <input id={id} autoComplete="off" aria-describedby={note ? `${id}-note` : undefined} {...props} />
        {unit && <span className="unit">{unit}</span>}
      </div>
      {note && (
        <div className="input-note" id={`${id}-note`}>
          {note}
        </div>
      )}
    </div>
  );
}

export function NumberInput({ onChange, ...props }) {
  return (
    <Input
      type="number"
      min="0"
      step="any"
      inputMode="decimal"
      onWheel={(event) => event.currentTarget.blur()} // scrolling must not change a price
      onChange={(event) => onChange(event.target.value)}
      {...props}
    />
  );
}

export function Notice({ tone = "info", children }) {
  const Icon = tone === "info" ? Info : CircleAlert;
  return (
    <div className={`notice ${tone}`} role={tone === "info" ? undefined : "status"}>
      <Icon size={17} aria-hidden />
      <div>{children}</div>
    </div>
  );
}
