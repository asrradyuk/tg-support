import { me } from "../api.js";

const STATUS_LABEL = {
  open: "новый",
  in_progress: "в работе",
  closed: "закрыт",
};

export default function ChatList({ chats, onOpen }) {
  if (!chats.length) return <p className="empty">Пока нет обращений</p>;

  const myId = me();
  return (
    <ul className="chat-list">
      {chats.map((c) => {
        const taken = c.assigned_operator_id != null;
        const mine = c.assigned_operator_id === myId;
        return (
          <li key={c.id} onClick={() => onOpen(c.id)}>
            <div className="row">
              <span className="name">{c.user_name}</span>
              <span className={`badge ${c.status}`}>{STATUS_LABEL[c.status]}</span>
            </div>
            <div className="preview">{c.last_message || "—"}</div>
            {taken && (
              <div className="assignee">{mine ? "у вас" : `занят: ${c.assigned_operator_id}`}</div>
            )}
          </li>
        );
      })}
    </ul>
  );
}
