import { Check, Copy } from "lucide-react";
import { useState } from "react";
import { Card, Notice } from "./ui.jsx";

/** Rendered with the draft as its key, so a new draft always starts fresh and unapproved. */
function Draft({ draft, isQuote, pending }) {
  const [text, setText] = useState(draft);
  const [approved, setApproved] = useState(null);
  const [copyState, setCopyState] = useState("");
  const isApproved = approved === text;

  const copy = () =>
    navigator.clipboard
      ? navigator.clipboard.writeText(text).then(
          () => setCopyState("copied"),
          () => setCopyState("failed"),
        )
      : setCopyState("failed");

  return (
    <>
      <div className="reply-kind">{isQuote ? "Quote" : "Asking for missing details"}</div>
      <textarea
        aria-label="Draft reply"
        rows={isQuote ? 14 : 10}
        value={text}
        onChange={(event) => {
          setText(event.target.value);
          setCopyState("");
        }}
      />
      <div className="actions">
        <p>Changing the order, plate or rates rebuilds this draft and replaces your edits.</p>
        {isApproved ? (
          <button className="primary approved" onClick={copy} disabled={pending}>
            {copyState === "copied" ? <Check size={16} aria-hidden /> : <Copy size={16} aria-hidden />}
            {copyState === "copied" ? "Copied" : "Copy reply"}
          </button>
        ) : (
          <button className="primary" onClick={() => setApproved(text)} disabled={pending || !text.trim()}>
            <Check size={16} aria-hidden /> Approve reply
          </button>
        )}
      </div>
      {isApproved && <Notice>Approved. Copy the reply and send it yourself.</Notice>}
      {approved !== null && !isApproved && (
        <Notice tone="warning">You edited the reply after approving it. Approve it again to copy it.</Notice>
      )}
      {copyState === "failed" && (
        <Notice tone="warning">Your browser blocked copying. Select the text above and copy it.</Notice>
      )}
    </>
  );
}

export default function Reply({ result, hasFields, pending }) {
  const waiting = hasFields
    ? "Finish step 2 to draft the quote."
    : "The draft appears here once there are order details in step 1.";
  return (
    <Card
      id="reply"
      step="3"
      className="reply"
      title="Reply"
      description="Edit the draft, then approve it. The app never sends anything."
    >
      {result?.draft ? (
        <Draft key={result.draft} draft={result.draft} isQuote={Boolean(result.quote)} pending={pending} />
      ) : (
        <p className="waiting">{waiting}</p>
      )}
    </Card>
  );
}
