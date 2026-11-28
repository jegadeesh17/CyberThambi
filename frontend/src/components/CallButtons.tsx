import type { Family } from "../lib/storage";
import { FAMILY_SETUP_FIRST, S_CALL_1930, S_CALL_FAMILY } from "../texts";
import { Icon } from "./Icon";

interface Props {
  family: Family | null;
  onSetupFamily: () => void;
}

export function CallButtons({ family, onSetupFamily }: Props) {
  return (
    <div className="actions">
      {family ? (
        <a className="btn btn--primary btn--stack" href={`tel:${family.number}`}>
          <span className="btn__row">
            <Icon name="phone" />
            {S_CALL_FAMILY}
          </span>
          <span className="btn__sub">{family.name}</span>
        </a>
      ) : (
        <button type="button" className="btn btn--primary btn--stack" onClick={onSetupFamily}>
          <span className="btn__row">
            <Icon name="phone" />
            {S_CALL_FAMILY}
          </span>
          <span className="btn__sub">{FAMILY_SETUP_FIRST}</span>
        </button>
      )}
      <a className="btn btn--secondary btn--stack" href="tel:1930">
        <span className="btn__row">
          <Icon name="phone" />
          {S_CALL_1930}
        </span>
      </a>
    </div>
  );
}
