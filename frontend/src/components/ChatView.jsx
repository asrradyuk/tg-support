import { useEffect, useRef, useState } from "react";
import { api, me } from "../api.js";

export default function ChatView({ chatId, onBack }) {
  const [chat, setChat] = useState(null);
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [error, setError] = useState(null);
  const lastId = useRef(0);
  const bottom = useRef(null);

  async function poll() {
    try {
      const data = await api.getChat(chatId, lastId.current);
      setChat({
        id: data.id,
        status: data.status,
        assigned_operator_id: data.assigned_operator_id,
        user_name: data.user_name,
      });
      if (data.messages.length) {
        setMessages((prev) => [...prev, ...data.messages]);
        lastId.current = data.messages[data.messages.length - 1].id;
      }
      setError(null);
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    poll();
    const t = setInterval(poll, 2000);
    return () => clearInterval(t);
  }, [chatId]);

  useEffect(() => {
    bottom.current?.scrollIntoView();
  }, [messages]);

  async function act(fn) {
    try {
      await fn();
      await poll();
    } catch (e) {
      setError(e.message);
    }
  }

  async function onSend() {
    const t = text.trim();
    if (!t) return;
    setText("");
    await act(() => api.send(chatId, t));
  }

  if (!chat) return <div className="screen">Загрузка…</div>;

  const mine = chat.assigned_operator_id === me();
  const takenByOther = chat.assigned_operator_id != null && !mine;
  const closed = chat.status === "closed";

  return (
    <div className="screen chat-view">
      <header>
        <button className="link" onClick={onBack}>← назад</button>
        <h1>{chat.user_name}</h1>
      </header>

      <div className="messages">
        {messages.map((m) => (
          <div key={m.id} className={`bubble ${m.sender}`}>
            {m.text}
          </div>
        ))}
        <div ref={bottom} />
      </div>

      {error && <div className="error">{error}</div>}

      <div className="composer">
        {closed ? (
          <div className="notice">Обращение закрыто</div>
        ) : takenByOther ? (
          <div className="notice">Ведёт оператор {chat.assigned_operator_id}</div>
        ) : !mine ? (
          <button className="primary" onClick={() => act(() => api.claim(chatId))}>
            Взять в работу
          </button>
        ) : (
          <>
            <textarea
              rows={2}
              value={text}
              placeholder="Ответ оператора…"
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  onSend();
                }
              }}
            />
            <div className="actions">
              <button className="primary" onClick={onSend}>Отправить</button>
              <button onClick={() => act(() => api.release(chatId))}>Отпустить</button>
              <button className="danger" onClick={() => act(() => api.close(chatId))}>
                Закрыть
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
