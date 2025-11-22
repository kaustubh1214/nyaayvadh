// src/pages/ChatPage.jsx
import { useEffect, useState } from "react";
import Sidebar from "../components/Sidebar";
import ChatWindow from "../components/ChatWindow";

export default function ChatPage() {
  const [user, setUser] = useState(null);
  const [selectedChat, setSelectedChat] = useState(null);

  useEffect(() => {
    const u = localStorage.getItem("user");
    if (!u) window.location.href = "/";
    else setUser(JSON.parse(u));
  }, []);

  if (!user) return <div>Loading...</div>;

  return (
    <div style={{ display: "flex" }}>
      <Sidebar
        user={user}
        selectedChat={selectedChat}
        setSelectedChat={setSelectedChat}
      />
      <ChatWindow chatId={selectedChat} />
    </div>
  );
}
