import { S_CONSENT, S_OK } from "../texts";
import { Modal } from "./Modal";

interface Props {
  onAccept: () => void;
}

export function ConsentNotice({ onAccept }: Props) {
  return (
    <Modal titleId="consent-text">
      <p id="consent-text" className="modal__text">
        {S_CONSENT}
      </p>
      <button type="button" className="btn btn--primary btn--block" data-autofocus onClick={onAccept}>
        {S_OK}
      </button>
    </Modal>
  );
}
