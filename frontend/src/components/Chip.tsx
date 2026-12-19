import { CHIP_CLASS, DOT_CLASS, type DesignStatus } from "../lib/status";
import { useT } from "../i18n";

// A status chip: the word and a coloured dot, so colour is never the only cue.
export default function Chip({ status }: { status: DesignStatus }) {
  const { t } = useT();
  return (
    <span className={`inline-flex shrink-0 items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-bold ${CHIP_CLASS[status]}`}>
      <span className={`size-1.5 rounded-full ${DOT_CLASS[status]}`} />
      {t(`status.${status}`)}
    </span>
  );
}
