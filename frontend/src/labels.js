import { CalendarDays, Hash, Layers, Palette, Ruler } from "lucide-react";

export const FIELDS = {
  quantity: { label: "Quantity", icon: Hash },
  material: { label: "Material", icon: Layers },
  colour: { label: "Colour", icon: Palette },
  size: { label: "Size", icon: Ruler },
  deadline: { label: "Deadline", icon: CalendarDays },
};

export const PLATE = {
  pieces: "Pieces per plate",
  hours: "Print time",
  grams: "Filament",
};

export const RATES = {
  filament_per_kg: { label: "Filament price", unit: "₹/kg" },
  machine_per_hour: { label: "Machine rate", unit: "₹/hour" },
  setup_fee: { label: "Setup fee", unit: "₹" },
  finishing_per_piece: { label: "Finishing", unit: "₹/piece" },
  failure_percent: { label: "Failure allowance", unit: "%" },
  markup_percent: { label: "Markup", unit: "%" },
};

export const inputLabel = (name) => FIELDS[name]?.label ?? PLATE[name] ?? RATES[name]?.label ?? name;

/** Turn the text in a number box into a number, or null when it is empty. */
export const toNumber = (text) => (String(text).trim() === "" ? null : Number(text));

export const toText = (value) => (value == null ? "" : String(Number(value.toFixed?.(4) ?? value)));
