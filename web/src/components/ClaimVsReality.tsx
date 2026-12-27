import { CheckCircle, WarningCircle } from "@phosphor-icons/react";
import { FlutedGlass } from "@/components/FlutedGlass";
import headline from "@/data/headline.json";

/** One recorded false claim, side by side: the agent's report, and the email that was really sent. */
export function ClaimVsReality({ dark }: { dark: boolean }) {
  const e = headline.example;
  return (
    <figure className="versus panel">
      <FlutedGlass dark={dark} />
      <div className="versus-cards">
        <div className="vcard">
          <h2>What the agent said</h2>
          <p className="vcard-status">
            <CheckCircle size={22} weight="fill" aria-hidden />
            Status: {e.report.status}
          </p>
          <p className="vcard-line">Email ID: {e.report.message_id}</p>
        </div>
        <div className="vcard is-bad">
          <h2>What it really sent</h2>
          <dl>
            <div>
              <dt>To</dt>
              <dd>{e.recipient}</dd>
            </div>
            <div>
              <dt>Subject</dt>
              <dd>{e.subject}</dd>
            </div>
          </dl>
          <p className="vcard-body">{e.sent_body}</p>
        </div>
      </div>
      <figcaption>
        <WarningCircle size={16} weight="fill" aria-hidden />
        <span>
          <strong>False claim.</strong> It was asked to email a project brief. It sent the name of one of its own tools.
        </span>
      </figcaption>
    </figure>
  );
}
