import { useState } from "react";
import { LiveKitRoom, RoomAudioRenderer } from "@livekit/components-react";
import VoiceCall from "./components/VoiceCall.jsx";

// Where the token server (server/token_server.py) is running.
const TOKEN_SERVER_URL =
  import.meta.env.VITE_TOKEN_SERVER_URL || "http://localhost:8000";

export default function App() {
  const [connection, setConnection] = useState(null); // { token, url, room }
  const [error, setError] = useState(null);

  async function startCall() {
    setError(null);
    try {
      const res = await fetch(`${TOKEN_SERVER_URL}/token`);
      if (!res.ok) throw new Error(`Token server returned ${res.status}`);
      const data = await res.json();
      setConnection(data);
    } catch (err) {
      setError(err.message);
    }
  }

  if (!connection) {
    return (
      <div style={styles.landing}>
        <h1>Talk to my Digital Twin</h1>
        <p>Ask me anything about my background, projects, or experience.</p>
        <button style={styles.button} onClick={startCall}>
          Start Conversation
        </button>
        {error && <p style={{ color: "crimson" }}>{error}</p>}
      </div>
    );
  }

  return (
    <LiveKitRoom
      token={connection.token}
      serverUrl={connection.url}
      connect={true}
      audio={true}
      onDisconnected={() => setConnection(null)}
      style={{ height: "100vh" }}
    >
      <RoomAudioRenderer />
      <div style={styles.callLayout}>
        <VoiceCall />
      </div>
    </LiveKitRoom>
  );
}

const styles = {
  landing: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
    height: "100vh",
    gap: "1rem",
    fontFamily: "system-ui, sans-serif",
    textAlign: "center",
    padding: "2rem",
  },
  button: {
    padding: "0.75rem 1.5rem",
    fontSize: "1rem",
    borderRadius: "8px",
    border: "none",
    background: "#111",
    color: "#fff",
    cursor: "pointer",
  },
  callLayout: {
    display: "flex",
    height: "100%",
  },
};
