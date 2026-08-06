import { useEffect, useState } from "react";
import ChatList from "./components/ChatList.jsx";
import ChatView from "./components/ChatView.jsx";
import { api } from "./api.js";

const TABS = [
  { key: "", label: "Все" },
  { key: "open", label: "Новые" },
  { key: "in_progress", label: "В работе" },
  { key: "closed", label: "Закрыт" },
];

export default function App() {
  const [tab, setTab] = useState("");
  const [chats, setChats] = useState([]);
  const [openId, setOpenId] = useState(null);
  const [error, setError] = useState(null);

  async function refresh() {
    try {
      setChats(await api.listChats(tab));
      setError(null);
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 3000);
    return () => clearInterval(t);
  }, [tab]);

  if (openId) {
    return (
      <ChatView
        chatId={openId}
        onBack={() => {
          setOpenId(null);
          refresh();
        }}
      />
    );
  }

  return (
    <div className="screen">
      <header>
        <h1>Поддержка</h1>
      </header>
      <nav className="tabs">
        {TABS.map((t) => (
          <button
            key={t.key}
            className={t.key === tab ? "active" : ""}
            onClick={() => setTab(t.key)}
          >
            {t.label}
          </button>
        ))}
      </nav>
      {error && <div className="error">{error}</div>}
      <ChatList chats={chats} onOpen={setOpenId} />
    </div>
  );
}
