import { Image } from "lucide-react";

export function MediaPreview({ file, url }) {
  const isVideo = file?.type?.startsWith("video/");

  return (
    <div className="preview-frame">
      {!url && (
        <div className="empty-preview">
          <Image size={34} />
          <span>Preview will appear here</span>
        </div>
      )}

      {url && !isVideo && <img src={url} alt="Selected media preview" />}
      {url && isVideo && <video src={url} controls />}
    </div>
  );
}
