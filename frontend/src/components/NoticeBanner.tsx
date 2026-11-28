import { noticeText } from "../texts";
import { Icon } from "./Icon";

interface Props {
  notice: string;
}

/** Neutral by design: a notice must never be mistaken for a verdict. */
export function NoticeBanner({ notice }: Props) {
  return (
    <p className="notice" role="status">
      <Icon name="info" />
      <span>{noticeText(notice)}</span>
    </p>
  );
}
