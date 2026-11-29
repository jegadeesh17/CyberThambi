import { useState, type FormEvent, type MouseEvent } from "react";
import { normalizeIndianMobile } from "../lib/phone";
import { saveFamily, type Family } from "../lib/storage";
import {
  FAMILY_CLOSE,
  FAMILY_HELP,
  FAMILY_NAME,
  FAMILY_NAME_ERROR,
  FAMILY_NUMBER,
  FAMILY_NUMBER_ERROR,
  FAMILY_NUMBER_HINT,
  FAMILY_SAVE,
  FAMILY_STORE_ERROR,
  FAMILY_TITLE,
} from "../texts";
import { Modal } from "./Modal";

interface Props {
  initial: Family | null;
  onSaved: (family: Family) => void;
  onClose: () => void;
}

export function FamilySetup({ initial, onSaved, onClose }: Props) {
  const [name, setName] = useState(initial?.name ?? "");
  const [number, setNumber] = useState(initial?.number ?? "");
  const [nameError, setNameError] = useState<string | null>(null);
  const [numberError, setNumberError] = useState<string | null>(null);
  const [storeError, setStoreError] = useState<string | null>(null);

  const validateName = (value: string) => {
    const error = value.trim() === "" ? FAMILY_NAME_ERROR : null;
    setNameError(error);
    return error === null;
  };
  const validateNumber = (value: string) => {
    const error = normalizeIndianMobile(value) === null ? FAMILY_NUMBER_ERROR : null;
    setNumberError(error);
    return error === null;
  };

  // Pressing a button must not blur the focused field first: blur validation
  // can add or remove an error line, which moves the button before the click lands.
  const keepFieldFocus = (event: MouseEvent) => event.preventDefault();

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const nameOk = validateName(name);
    const numberOk = validateNumber(number);
    const normalized = normalizeIndianMobile(number);
    if (!nameOk || !numberOk || normalized === null) return;
    const family = { name: name.trim(), number: normalized };
    if (!saveFamily(family)) {
      setStoreError(FAMILY_STORE_ERROR);
      return;
    }
    onSaved(family);
  };

  return (
    <Modal titleId="family-title" onClose={onClose}>
      <h2 id="family-title" className="modal__title">
        {FAMILY_TITLE}
      </h2>
      <p className="modal__help">{FAMILY_HELP}</p>
      <form onSubmit={submit} noValidate className="form">
        <div className="field">
          <label htmlFor="family-name">{FAMILY_NAME}</label>
          <input
            id="family-name"
            type="text"
            autoComplete="off"
            value={name}
            aria-invalid={nameError !== null}
            aria-describedby={nameError ? "family-name-error" : undefined}
            onChange={(event) => setName(event.target.value)}
            onBlur={(event) => validateName(event.target.value)}
            data-autofocus
          />
          {nameError && (
            <p id="family-name-error" className="field__error">
              {nameError}
            </p>
          )}
        </div>
        <div className="field">
          <label htmlFor="family-number">{FAMILY_NUMBER}</label>
          <input
            id="family-number"
            type="tel"
            inputMode="tel"
            autoComplete="off"
            value={number}
            aria-invalid={numberError !== null}
            aria-describedby={
              numberError ? "family-number-hint family-number-error" : "family-number-hint"
            }
            onChange={(event) => setNumber(event.target.value)}
            onBlur={(event) => validateNumber(event.target.value)}
          />
          <p id="family-number-hint" className="field__hint">
            {FAMILY_NUMBER_HINT}
          </p>
          {numberError && (
            <p id="family-number-error" className="field__error">
              {numberError}
            </p>
          )}
        </div>
        {storeError && <p className="field__error">{storeError}</p>}
        <div className="form__actions">
          <button type="submit" className="btn btn--primary" onMouseDown={keepFieldFocus}>
            {FAMILY_SAVE}
          </button>
          <button
            type="button"
            className="btn btn--secondary"
            onMouseDown={keepFieldFocus}
            onClick={onClose}
          >
            {FAMILY_CLOSE}
          </button>
        </div>
      </form>
    </Modal>
  );
}
