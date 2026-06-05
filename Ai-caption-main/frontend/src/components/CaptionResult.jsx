import { Check, Copy } from "lucide-react";
import { useState } from "react";

export function CaptionResult({ caption, onCaptionChange }) {
  const [copied, setCopied] = useState(false);

  async function copyCaption() {
    if (!caption) {
      return;
    }

    await navigator.clipboard.writeText(caption);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1200);
  }

  return (
    <section className="caption-result">
      <div className="caption-header">
        <h2>Generated Caption</h2>
        <button className="icon-button" type="button" disabled={!caption} onClick={copyCaption} title="Copy caption">
          {copied ? <Check size={18} /> : <Copy size={18} />}
        </button>
      </div>

      <textarea
        value={caption}
        onChange={(event) => onCaptionChange(event.target.value)}
        placeholder="Your generated caption will appear here."
      />
    </section>
  );
}
