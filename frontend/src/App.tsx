import React, { useState } from 'react';
import CameraView from './components/CameraView';

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [lastImage, setLastImage] = useState(null);

  const send = async () => {
    if (!input.trim()) return;
    const userMsg = { role: 'user', text: input };
    setMessages(m => [...m, userMsg]);

    const res = await fetch('http://localhost:8000/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: input,
        image_base64: lastImage
      })
    });
    const data = await res.json();
    setMessages(m => [...m, { role: 'assistant', text: data.response }]);
    setInput('');
    setLastImage(null);
  };

  return (
    <div style={{ fontFamily: 'sans-serif', maxWidth: 600, margin: '20px auto', color: '#0ff', background: '#111', minHeight: '100vh', padding: 20 }}>
      <h1>Vision-Jarvis</h1>
      <CameraView onCapture={setLastImage} />
      <div style={{ marginTop: 20, minHeight: 200, border: '1px solid #333', padding: 10 }}>
        {messages.map((m, i) => (
          <div key={i} style={{ margin: '8px 0', textAlign: m.role === 'user' ? 'right' : 'left' }}>
            <strong>{m.role === 'user' ? 'Você' : 'Vision-Jarvis'}:</strong> {m.text}
          </div>
        ))}
      </div>
      <div style={{ marginTop: 10, display: 'flex', gap: 8 }}>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && send()}
          placeholder="Fale com o Vision-Jarvis..."
          style={{ flex: 1, padding: 8 }}
        />
        <button onClick={send}>Enviar</button>
      </div>
      {lastImage && <small style={{ color: '#0f0' }}>Imagem pronta para análise</small>}
    </div>
  );
}
