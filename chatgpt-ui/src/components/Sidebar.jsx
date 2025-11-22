// src/components/Sidebar.jsx
import { useEffect, useState } from "react";
import API from "../api";

export default function Sidebar({ user, selectedChat, setSelectedChat }) {
  const [chats, setChats] = useState([]);

  async function loadChats() {
    const res = await API.get(`/chat/list/${user.id}`);
    setChats(res.data);
  }

  useEffect(() => {
    loadChats();
  }, []);

  async function createNewChat() {
    const res = await API.post("/chat/new", {
      user_id: user.id,
      title: "New Chat",
    });

    await loadChats();
    setSelectedChat(res.data.chat_id);
  }

  async function deleteChat(chatId, e) {
    e.stopPropagation(); // prevent selecting chat on delete click
    await API.delete(`/chat/${chatId}`);
    await loadChats();

    if (selectedChat === chatId) {
      setSelectedChat(null);
    }
  }

  return (
    <div style={styles.sidebar}>
      {/* New Chat Button */}
      <button onClick={createNewChat} style={styles.newChatBtn}>
        + New Chat
      </button>

      {/* Chat List */}
      <div style={styles.chatList}>
        {chats.length === 0 && (
          <div style={styles.empty}>No chats yet. Create one.</div>
        )}

        {chats.map((chat) => (
          <div
            key={chat.id}
            style={{
              ...styles.chatItem,
              background:
                selectedChat === chat.id ? "rgba(0,0,0,0.08)" : "#ffffff",
            }}
            onClick={() => setSelectedChat(chat.id)}
          >
            <div style={styles.chatTitle}>
              {chat.title.length > 20
                ? chat.title.substring(0, 20) + "..."
                : chat.title}
            </div>

            <div style={styles.actionRow}>
              {/* Completed icon */}
              {chat.completed && (
                <span style={styles.doneMark}>✔</span>
              )}

              {/* Delete button */}
              <button
                style={styles.deleteBtn}
                onClick={(e) => deleteChat(chat.id, e)}
              >
                🗑
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// --------------------- STYLES ----------------------

const styles = {
  sidebar: {
    width: 260,
    background: "#f7f7f8",
    borderRight: "1px solid #ddd",
    padding: "10px 8px",
    height: "100vh",
    display: "flex",
    flexDirection: "column",
  },
  newChatBtn: {
    width: "100%",
    padding: "10px",
    marginBottom: 12,
    fontSize: 15,
    background: "#0084ff",
    color: "white",
    border: "none",
    borderRadius: 8,
    cursor: "pointer",
  },
  chatList: {
    overflowY: "auto",
    flex: 1,
  },
  chatItem: {
    padding: "12px 10px",
    borderRadius: 8,
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 8,
    border: "1px solid #e0e0e0",
    cursor: "pointer",
    transition: "0.2s",
  },
  chatTitle: {
    fontSize: 14,
    fontWeight: 500,
  },
  actionRow: {
    display: "flex",
    alignItems: "center",
    gap: 6,
  },
  deleteBtn: {
    border: "none",
    background: "transparent",
    cursor: "pointer",
    fontSize: 16,
  },
  doneMark: {
    color: "#00a843",
    fontWeight: "bold",
    fontSize: 16,
  },
  empty: {
    textAlign: "center",
    paddingTop: 20,
    color: "#777",
    fontStyle: "italic",
  },
};
