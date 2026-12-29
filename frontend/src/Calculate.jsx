import { FileCheck2, Upload } from "lucide-react";
import { useState } from "react";
import { PLATE, RATES } from "./labels.js";
import { Card, Notice, NumberInput } from "./ui.jsx";

const formatHours = (hours) => {
  const minutes = Math.round(hours * 60);
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`;
};

export default function Calculate({ order, rates, onFile, onPlate, onConversion, onRate }) {
  const [dragging, setDragging] = useState(false);
  const { gcode, fileName, plate, conversion } = order;

  const found = [];
  if (gcode?.hours) found.push(formatHours(gcode.hours));
  if (gcode?.grams) found.push(`${gcode.grams} g`);
  if (gcode?.filament_metres) found.push(`${gcode.filament_metres} m of filament`);

  return (
    <Card
      id="calculate"
      step="2"
      title="Calculate"
      description="Add the sliced file and your rates. The quote updates as you type."
    >
      <label
        className={`drop ${dragging ? "dragging" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          if (event.dataTransfer.files[0]) onFile(event.dataTransfer.files[0]);
        }}
      >
        <input
          type="file"
          accept=".gcode,.gco,.g,.bgcode"
          onChange={(event) => {
            if (event.target.files[0]) onFile(event.target.files[0]);
            event.target.value = ""; // allow choosing the same file again
          }}
        />
        {found.length ? <FileCheck2 size={22} aria-hidden /> : <Upload size={22} aria-hidden />}
        <span>
          <strong>{found.length ? found.join(" · ") : "Drop a G-code file, or click to choose"}</strong>
          <small>{gcode ? `${gcode.slicer ?? "Unknown slicer"}, ${fileName}` : "PrusaSlicer or Cura, up to 100 MB"}</small>
        </span>
      </label>

      {gcode?.notes.map((note) => (
        <Notice key={note} tone="warning">
          {note}
        </Notice>
      ))}

      {gcode?.filament_metres && (
        <div className="conversion">
          <p>Cura gives filament length. Check these two values, which convert it to grams.</p>
          <div className="pair">
            <NumberInput
              label="Filament diameter"
              unit="mm"
              value={conversion.diameter}
              onChange={(value) => onConversion("diameter", value)}
            />
            <NumberInput
              label="Density"
              unit="g/cm³"
              value={conversion.density}
              onChange={(value) => onConversion("density", value)}
              tone={conversion.density ? "" : "missing"}
              note={conversion.density ? null : "Enter a density, or a known material in step 1"}
            />
          </div>
        </div>
      )}

      <h3>One plate</h3>
      <div className="trio">
        <NumberInput
          label={PLATE.pieces}
          min="1"
          inputMode="numeric"
          value={plate.pieces}
          onChange={(value) => onPlate("pieces", value)}
        />
        <NumberInput label={PLATE.hours} unit="hours" value={plate.hours} onChange={(value) => onPlate("hours", value)} />
        <NumberInput label={PLATE.grams} unit="g" value={plate.grams} onChange={(value) => onPlate("grams", value)} />
      </div>

      <h3>
        Shop rates <small>These start as sample values. Replace them with your own.</small>
      </h3>
      <div className="trio">
        {Object.entries(RATES).map(([name, { label, unit }]) => (
          <NumberInput key={name} label={label} unit={unit} value={rates[name]} onChange={(value) => onRate(name, value)} />
        ))}
      </div>
    </Card>
  );
}
