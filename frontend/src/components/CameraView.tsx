import React, { useRef, useState } from 'react';

export default function CameraView({ onCapture }) {
  const videoRef = useRef(null);
  const [streaming, setStreaming] = useState(false);

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      videoRef.current.srcObject = stream;
      setStreaming(true);
    } catch (err) {
      alert('Erro ao acessar câmera: ' + err.message);
    }
  };

  const capture = () => {
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;
    canvas.getContext('2d').drawImage(videoRef.current, 0, 0);
    const base64 = canvas.toDataURL('image/jpeg').split(',')[1];
    onCapture(base64);
  };

  return (
    <div style={{ border: '1px solid #0ff', padding: 10, borderRadius: 8 }}>
      <video ref={videoRef} autoPlay playsInline style={{ width: '100%', maxWidth: 400 }} />
      <div style={{ marginTop: 8 }}>
        {!streaming ? (
          <button onClick={startCamera}>Ativar Câmera</button>
        ) : (
          <button onClick={capture}>Capturar e Analisar</button>
        )}
      </div>
    </div>
  );
}
