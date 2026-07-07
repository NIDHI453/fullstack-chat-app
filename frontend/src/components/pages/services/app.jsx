import { useEffect, useMemo, useRef, useState } from 'react';

const API_BASE = import.meta.env.VITE_API_BASE || '/api';
const WS_BASE = import.meta.env.VITE_WS_BASE || null;

function App() {
  const [mode, setMode] = useState('login');
  const [user, setUser] = useState(() => JSON.parse(localStorage.getItem('chat-user') || 'null'));
  const [token, setToken] = useState(() => localStorage.getItem('chat-token'));
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [users, setUsers] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [activeConversation, setActiveConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState('');
  const [search, setSearch] = useState('');
  const [games, setGames] = useState([]);
  const [showGames, setShowGames] = useState(false);
  const [loading, setLoading] = useState(false);
  const wsRef = useRef(null);

  const currentUserId = useMemo(() => user?.id ?? null, [user]);
  const authHeaders = useMemo(() => {
    const headers = {};
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
    return headers;
  }, [token]);

  useEffect(() => {
    if (!user) return;
    fetchUsers();
    fetchConversations();
    fetchGames();
  }, [user]);

  useEffect(() => {
    if (!activeConversation || !token) {
      return;
    }

    if (wsRef.current) {
      wsRef.current.close();
    }

    const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
    const host = window.location.host;
    const wsUrl = `${protocol}://${host}/ws/${activeConversation.id}?token=${encodeURIComponent(token)}`;
    const socket = new WebSocket(wsUrl);
    wsRef.current = socket;

    socket.onmessage = (event) => {
      const message = JSON.parse(event.data);
      setMessages((prev) => [...prev, message]);
    };

    socket.onclose = () => {
      wsRef.current = null;
    };

    socket.onerror = () => {
      console.error('WebSocket error');
    };

    return () => {
      socket.close();
      wsRef.current = null;
    };
  }, [activeConversation?.id, token]);

  async function fetchUsers() {
    const res = await fetch(`${API_BASE}/users`, { headers: authHeaders });
    const data = await res.json();
    setUsers(data);
  }

  async function fetchConversations() {
    const res = await fetch(`${API_BASE}/conversations`, { headers: authHeaders });
    const data = await res.json();
    setConversations(data);
  }

  async function fetchGames() {
    const res = await fetch(`${API_BASE}/games`);
    const data = await res.json();
    setGames(data);
  }

  async function loadMessages(conversationId) {
    const res = await fetch(`${API_BASE}/messages/conversations/${conversationId}`, { headers: authHeaders });
    const data = await res.json();
    setMessages(data);
  }

  async function handleAuth(e) {
    e.preventDefault();
    setLoading(true);
    const endpoint = mode === 'login' ? '/login' : '/register';
    const res = await fetch(`${API_BASE}${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    const data = await res.json();
    setLoading(false);
    if (!res.ok) {
      alert(data.detail || 'Authentication failed');
      return;
    }
    localStorage.setItem('chat-user', JSON.stringify(data.user));
    localStorage.setItem('chat-token', data.access_token);
    setUser(data.user);
    setToken(data.access_token);
    setPassword('');
  }

  async function handleSearch(e) {
    const value = e.target.value;
    setSearch(value);
    if (!value) {
      fetchUsers();
      return;
    }
    const res = await fetch(`${API_BASE}/users/search?username=${encodeURIComponent(value)}`, { headers: authHeaders });
    const data = await res.json();
    setUsers(data);
  }

  async function openConversation(targetUserId) {
    const res = await fetch(`${API_BASE}/conversations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders },
      body: JSON.stringify({ target_user_id: targetUserId }),
    });
    const conversation = await res.json();
    setActiveConversation(conversation);
    await loadMessages(conversation.id);
    fetchConversations();
  }

  function sendText() {
    if (!draft.trim() || !activeConversation) return;
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ conversation_id: activeConversation.id, message: draft, type: 'text' }));
      setDraft('');
      return;
    }
    alert('WebSocket is not connected');
  }

  function shareGame(game) {
    if (!activeConversation) return;
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ conversation_id: activeConversation.id, game_id: game.id, type: 'game' }));
      setShowGames(false);
      return;
    }
    alert('WebSocket is not connected');
  }

  function logout() {
    localStorage.removeItem('chat-user');
    localStorage.removeItem('chat-token');
    setUser(null);
    setToken(null);
    setActiveConversation(null);
    setMessages([]);
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
  }

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-100 p-6">
        <div className="w-full max-w-md rounded-2xl bg-white p-8 shadow-lg">
          <h1 className="text-2xl font-bold mb-6 text-center">1:1 Chat App</h1>
          <div className="flex gap-2 mb-6">
            <button className={`flex-1 rounded-lg px-3 py-2 ${mode === 'login' ? 'bg-slate-900 text-white' : 'bg-slate-100'}`} onClick={() => setMode('login')}>Login</button>
            <button className={`flex-1 rounded-lg px-3 py-2 ${mode === 'register' ? 'bg-slate-900 text-white' : 'bg-slate-100'}`} onClick={() => setMode('register')}>Register</button>
          </div>
          <form onSubmit={handleAuth} className="space-y-4">
            <input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="Username" className="w-full rounded-lg border px-3 py-2" required />
            <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" placeholder="Password" className="w-full rounded-lg border px-3 py-2" required />
            <button className="w-full rounded-lg bg-slate-900 px-3 py-2 text-white" disabled={loading}>{loading ? 'Please wait...' : mode === 'login' ? 'Login' : 'Register'}</button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-100 p-4 md:p-6">
      <div className="mx-auto flex h-[90vh] max-w-6xl flex-col overflow-hidden rounded-2xl bg-white shadow-xl md:flex-row">
        <aside className="w-full border-b bg-slate-50 p-4 md:w-80 md:border-b-0 md:border-r">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <p className="text-sm text-slate-500">Signed in as</p>
              <p className="font-semibold">{user.username}</p>
            </div>
            <button className="rounded-lg border px-3 py-2 text-sm" onClick={logout}>Logout</button>
          </div>
          <input value={search} onChange={handleSearch} placeholder="Search users" className="mb-4 w-full rounded-lg border px-3 py-2" />
          <div className="mb-6">
            <h3 className="mb-2 text-sm font-semibold text-slate-500">Users</h3>
            <div className="space-y-2">
              {users.map((u) => (
                <button key={u.id} onClick={() => openConversation(u.id)} className="flex w-full items-center rounded-lg border bg-white px-3 py-2 text-left hover:bg-slate-100">
                  <span className="font-medium">{u.username}</span>
                </button>
              ))}
            </div>
          </div>
          <div>
            <h3 className="mb-2 text-sm font-semibold text-slate-500">Conversations</h3>
            <div className="space-y-2">
              {conversations.map((c) => (
                <button key={c.id} onClick={() => {
                  setActiveConversation({ id: c.id });
                  loadMessages(c.id);
                }} className="flex w-full items-center rounded-lg border bg-white px-3 py-2 text-left hover:bg-slate-100">
                  <span className="font-medium">{c.other_username}</span>
                </button>
              ))}
            </div>
          </div>
        </aside>

        <main className="flex flex-1 flex-col">
          {activeConversation ? (
            <>
              <div className="border-b p-4">
                <h2 className="text-lg font-semibold">Conversation</h2>
              </div>
              <div className="flex-1 space-y-3 overflow-y-auto p-4">
                {messages.map((m) => (
                  <div key={m.id} className={`flex ${m.sender_id === currentUserId ? 'justify-end' : 'justify-start'}`}>
                    {m.type === 'game' ? (
                      <div className="max-w-sm rounded-xl border bg-slate-50 p-3">
                        <img src={games.find((g) => g.id === m.game_id)?.image_url} alt="game" className="h-32 w-full rounded-lg object-cover" />
                        <p className="mt-2 font-semibold">{games.find((g) => g.id === m.game_id)?.name}</p>
                        <p className="text-sm text-slate-500">{games.find((g) => g.id === m.game_id)?.genre}</p>
                        <p className="text-sm">{games.find((g) => g.id === m.game_id)?.description}</p>
                      </div>
                    ) : (
                      <div className={`max-w-md rounded-2xl px-4 py-2 ${m.sender_id === currentUserId ? 'bg-slate-900 text-white' : 'bg-slate-100 text-slate-800'}`}>
                        {m.message}
                      </div>
                    )}
                  </div>
                ))}
              </div>
              <div className="border-t p-4">
                <div className="mb-2 flex gap-2">
                  <button onClick={() => setShowGames(true)} className="rounded-lg border px-3 py-2 text-sm">Share Game</button>
                </div>
                <div className="flex gap-2">
                  <input value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="Type a message" className="flex-1 rounded-lg border px-3 py-2" />
                  <button onClick={sendText} className="rounded-lg bg-slate-900 px-4 py-2 text-white">Send</button>
                </div>
              </div>
            </>
          ) : (
            <div className="flex flex-1 items-center justify-center text-slate-500">Select a user to start chatting.</div>
          )}
        </main>
      </div>

      {showGames && (
        <div className="fixed inset-0 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-2xl rounded-2xl bg-white p-6 shadow-xl">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-lg font-semibold">Available Games</h3>
              <button onClick={() => setShowGames(false)} className="rounded-lg border px-3 py-2">Close</button>
            </div>
            <div className="grid gap-4 md:grid-cols-2">
              {games.map((game) => (
                <button key={game.id} onClick={() => shareGame(game)} className="rounded-xl border p-3 text-left hover:bg-slate-50">
                  <img src={game.image_url} alt={game.name} className="mb-3 h-28 w-full rounded-lg object-cover" />
                  <p className="font-semibold">{game.name}</p>
                  <p className="text-sm text-slate-500">{game.genre}</p>
                  <p className="mt-2 text-sm">{game.description}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
