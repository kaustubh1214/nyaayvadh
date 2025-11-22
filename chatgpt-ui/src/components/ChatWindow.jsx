// src/components/ChatWindow.jsx
import { useEffect, useRef, useState } from "react";
import API from "../api";

export default function ChatWindow({ chatId }) {
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [completed, setCompleted] = useState(false);
  const bottomRef = useRef(null);
  const inputRef = useRef(null);   // ⭐ NEW

  async function loadMessages() {
    if (!chatId) return;

    try {
      const res = await API.get(`/chat/messages/${chatId}`);
      setMessages(res.data);
    } catch (err) {
      console.log(err);
    }
  }

  useEffect(() => {
    loadMessages();
    setCompleted(false);

    // ⭐ focus input when switching chats
    inputRef.current?.focus();
  }, [chatId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function sendMessage() {
    if (!text.trim() || loading) return;
    if (!chatId) return;

    setLoading(true);

    try {
      const res = await API.post("/chat/send", {
        chat_id: chatId,
        sender: "user",
        text: text,
      });

      setText("");

      const userMsg = res.data.user_message;
      const botMsg = res.data.bot_message;

      setMessages((prev) => [
        ...prev,
        { id: userMsg.id, sender: "user", text: userMsg.text },
        { id: botMsg.id, sender: "bot", text: botMsg.text },
      ]);

      await loadMessages();

      if (res.data.completed) {
        setCompleted(true);
      }
    } catch (err) {
      console.error("SEND ERROR", err.response?.data || err);
    }

    setLoading(false);

    // ⭐ After sending → auto-focus input
    inputRef.current?.focus();
  }

  function downloadPDF() {
    window.open(`http://localhost:8000/download/${chatId}`, "_blank");
  }

  return (
    <div style={styles.container}>
      <div style={styles.messages}>
        {messages.map((msg, index) => (
          <div
            key={index}
            style={{
              ...styles.msgBubble,
              alignSelf: msg.sender === "user" ? "flex-end" : "flex-start",
              background: msg.sender === "user" ? "#0084ff" : "#e0e0e0",
              color: msg.sender === "user" ? "#fff" : "#000",
            }}
          >
            {msg.text}
          </div>
        ))}

        {loading && (
          <div style={{ alignSelf: "flex-start", opacity: 0.6 }}>
            <div style={styles.typingBubble}>Typing...</div>
          </div>
        )}

        <div ref={bottomRef}></div>
      </div>

      {completed && (
        <div style={styles.pdfBox}>
          <button style={styles.pdfBtn} onClick={downloadPDF}>
            📄 Download Legal PDF Summary
          </button>
        </div>
      )}

      <div style={styles.inputBar}>
        <input
          ref={inputRef}   // ⭐ NEW: input reference
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Type your message..."
          style={styles.input}
          disabled={loading}
          onKeyDown={(e) => e.key === "Enter" && sendMessage()}
        />

        <button onClick={sendMessage} style={styles.sendBtn} disabled={loading}>
          Send
        </button>
      </div>
    </div>
  );
}

const styles = {
  container: {
    flex: 1,
    display: "flex",
    flexDirection: "column",
    background: "#fafafa",
  },
  messages: {
    flex: 1,
    padding: 20,
    overflowY: "auto",
    display: "flex",
    flexDirection: "column",
    gap: 12,
  },
  msgBubble: {
    padding: "10px 14px",
    borderRadius: 10,
    maxWidth: "65%",
    fontSize: 15,
    lineHeight: "20px",
  },
  inputBar: {
    display: "flex",
    padding: 10,
    borderTop: "1px solid #ddd",
    background: "#fff",
  },
  input: {
    flex: 1,
    padding: 12,
    borderRadius: 8,
    border: "1px solid #ccc",
    fontSize: 15,
  },
  sendBtn: {
    marginLeft: 10,
    padding: "12px 18px",
    background: "#0084ff",
    border: "none",
    color: "#fff",
    borderRadius: 8,
    cursor: "pointer",
    fontSize: 14,
  },
  typingBubble: {
    background: "#e0e0e0",
    padding: "8px 12px",
    borderRadius: 10,
    fontStyle: "italic",
  },
  pdfBox: {
    padding: 10,
    background: "#f0f0f0",
    borderTop: "1px solid #ddd",
    textAlign: "center",
  },
  pdfBtn: {
    padding: "10px 16px",
    background: "#00a843",
    color: "#fff",
    borderRadius: 8,
    fontSize: 15,
    cursor: "pointer",
    border: "none",
  },
};
