import { useState } from "react";
import samples from "../samples.json";
import { S_EXAMPLES } from "../texts";
import { Icon } from "./Icon";

export interface Sample {
  id: string;
  label: string;
  text: string;
}

interface Props {
  disabled: boolean;
  onPick: (sample: Sample) => void;
}

export function Examples({ disabled, onPick }: Props) {
  const [open, setOpen] = useState(false);

  return (
    <section className="examples">
      <button
        type="button"
        className="examples__toggle"
        aria-expanded={open}
        aria-controls="examples-list"
        onClick={() => setOpen((value) => !value)}
      >
        <span>{S_EXAMPLES}</span>
        <Icon name="chevron" />
      </button>
      {open && (
        <ul id="examples-list" className="examples__list">
          {(samples as Sample[]).map((sample) => (
            <li key={sample.id}>
              <button
                type="button"
                className="examples__item"
                disabled={disabled}
                onClick={() => {
                  setOpen(false);
                  onPick(sample);
                }}
              >
                {sample.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
