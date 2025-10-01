
import React, { useState } from "react";
import axios from "axios";


function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  // State for document upload
  const [docContent, setDocContent] = useState("");
  const [docMetadata, setDocMetadata] = useState("");
  const [docEmbedding, setDocEmbedding] = useState("");
  const [uploadStatus, setUploadStatus] = useState("");

  const sendMessage = async () => {
    if (!input.trim()) return;
    setLoading(true);
    setMessages([...messages, { role: "user", content: input }]);
    try {
      const res = await axios.post("http://localhost:8000/chat", { message: input });
      setMessages((msgs) => [...msgs, { role: "bot", content: res.data.response }]);
    } catch (err) {
      setMessages((msgs) => [...msgs, { role: "bot", content: "Error: Could not get response." }]);
    }
    setInput("");
    setLoading(false);
  };
  // Document upload form state and handler
  // Document upload handler
  const uploadDocument = async (e) => {
    e.preventDefault();
    setUploadStatus("");
    let embeddingArr;
    try {
      embeddingArr = JSON.parse(docEmbedding);
      if (!Array.isArray(embeddingArr)) throw new Error();
    } catch {
      setUploadStatus("Embedding must be a JSON array, e.g. [0.1, 0.2, 0.3]");
      return;
    }
    let metadataObj;
    try {
      metadataObj = docMetadata ? JSON.parse(docMetadata) : {};
    } catch {
      setUploadStatus("Metadata must be a valid JSON object, e.g. {\"source\": \"manual\"}");
      return;
    }
    //write suitable comment for error handling
    try {
      await axios.post("http://localhost:8000/document", {
        content: docContent,
        metadata: metadataObj,
        embedding: embeddingArr,
      });
      setUploadStatus("Document uploaded!");
      setDocContent("");
      setDocMetadata("");
      setDocEmbedding("");
    } catch {
      setUploadStatus("Upload failed.");
    }
  };

  return (
    <div style={{ maxWidth: 600, margin: "40px auto", fontFamily: "sans-serif" }}>
      <h2>RAGChatbot</h2>
      <div style={{ border: "1px solid #ccc", padding: 20, minHeight: 300 }}>
        {messages.map((msg, i) => (
          <div key={i} style={{ margin: "10px 0", textAlign: msg.role === "user" ? "right" : "left" }}>
            <b>{msg.role === "user" ? "You" : "Bot"}:</b> {msg.content}
          </div>
        ))}
        {loading && <div>Bot is typing...</div>}
      </div>
      <div style={{ marginTop: 20 }}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          style={{ width: "80%", padding: 8 }}
          placeholder="Type your message..."
          onKeyDown={(e) => e.key === "Enter" && sendMessage()}
        />
        <button onClick={sendMessage} style={{ padding: "8px 16px", marginLeft: 8 }} disabled={loading}>
          Send
        </button>
      </div>

      {/* Document upload form */}
      <form onSubmit={uploadDocument} style={{ marginTop: 40, border: "1px solid #eee", padding: 20 }}>
        <h3>Upload Document & Embedding</h3>
        <div style={{ marginBottom: 10 }}>
          <textarea
            value={docContent}
            onChange={e => setDocContent(e.target.value)}
            placeholder="Document content"
            rows={3}
            style={{ width: "100%" }}
            required
          />
        </div>
        <div style={{ marginBottom: 10 }}>
          <input
            value={docMetadata}
            onChange={e => setDocMetadata(e.target.value)}
            placeholder='Metadata (JSON, e.g. {"source": "manual"})'
            style={{ width: "100%", padding: 8 }}
          />
        </div>
        <div style={{ marginBottom: 10 }}>
          <input
            value={docEmbedding}
            onChange={e => setDocEmbedding(e.target.value)}
            placeholder='Embedding (JSON array, e.g. [0.1, 0.2, 0.3])'
            style={{ width: "100%", padding: 8 }}
            required
          />
        </div>
        <button type="submit" style={{ padding: "8px 16px" }}>Upload</button>
        {uploadStatus && <div style={{ marginTop: 10 }}>{uploadStatus}</div>}
      </form>
    </div>
  );
}

export default App;
