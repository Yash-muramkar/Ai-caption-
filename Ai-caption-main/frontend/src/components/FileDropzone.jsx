import { ImagePlus, Trash2 } from "lucide-react";
import { useState } from "react";

export function FileDropzone({ file, onFileChange, onClear }) {
  const [isDragging, setIsDragging] = useState(false);

  function handleFile(nextFile) {
    if (nextFile) {
      onFileChange(nextFile);
    }
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Media Input</h2>
      </div>

      <label
        className={`dropzone ${isDragging ? "is-dragging" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setIsDragging(false);
          handleFile(event.dataTransfer.files[0]);
        }}
      >
        <input
          type="file"
          accept="image/*,video/*"
          onChange={(event) => handleFile(event.target.files[0])}
        />
        <ImagePlus size={34} />
        <strong>{file ? "Media selected" : "Choose media"}</strong>
        <span>{file ? file.name : "Drop an image or video, or click to browse."}</span>
      </label>

      <div className="file-row">
        <span>{file ? `${(file.size / 1024 / 1024).toFixed(1)} MB` : "No file selected"}</span>
        <button className="icon-button" type="button" disabled={!file} onClick={onClear} title="Clear file">
          <Trash2 size={18} />
        </button>
      </div>
    </section>
  );
}
