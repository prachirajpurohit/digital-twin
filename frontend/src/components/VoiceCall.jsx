import { useState, useEffect, useRef } from "react";
import {
  useLocalParticipant,
  useConnectionState,
  useRoomContext,
  useVoiceAssistant,
} from "@livekit/components-react";
import { ConnectionState, RoomEvent } from "livekit-client";

export default function VoiceCall() {
  const { localParticipant } = useLocalParticipant();
  const { state: agentState } = useVoiceAssistant();
  const connectionState = useConnectionState();
  const room = useRoomContext();
  const [captions, setCaptions] = useState([]); // [{id, speaker, text}]
  const segmentsRef = useRef(new Map()); // id -> {speaker, text} for live-updating in-progress lines

  const isConnected = connectionState === ConnectionState.Connected;

  useEffect(() => {
    if (!room) return;

    function handleTranscription(segments, participant) {
      const speaker = participant?.isLocal ? "You" : "Twin";
      segments.forEach((seg) => {
        segmentsRef.current.set(seg.id, { speaker, text: seg.text });
      });
      // Rebuild a flat, ordered list from the map (keeps last 6 lines on screen)
      const all = Array.from(segmentsRef.current.entries()).map(([id, v]) => ({
        id,
        ...v,
      }));
      setCaptions(all.slice(-6));
    }

    room.on(RoomEvent.TranscriptionReceived, handleTranscription);
    return () => room.off(RoomEvent.TranscriptionReceived, handleTranscription);
  }, [room]);

  return (
    <div style={styles.wrap}>
      <div style={styles.status}>
        {isConnected
          ? "🎙️ Listening — go ahead and ask a question"
          : "Connecting…"}
      </div>

      <div style={styles.subStatus}>
        {agentState === "thinking" && "🤔 Thinking…"}
      </div>

      <div style={styles.captions}>
        {captions.length === 0 && (
          <p style={styles.captionsEmpty}>Live captions will show up here.</p>
        )}
        {captions.map((c) => (
          <p key={c.id} style={styles.captionLine}>
            <strong>{c.speaker}:</strong> {c.text}
          </p>
        ))}
      </div>
      <button
        style={styles.muteBtn}
        onClick={() =>
          localParticipant?.setMicrophoneEnabled(
            !localParticipant.isMicrophoneEnabled,
          )
        }
      >
        {localParticipant?.isMicrophoneEnabled ? "Mute" : "Unmute"}
      </button>
    </div>
  );
}

const styles = {
  wrap: {
    flex: 1,
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
    gap: "1.5rem",
    fontFamily: "system-ui, sans-serif",
    padding: "2rem",
  },
  status: { fontSize: "1.1rem" },
  captions: {
    width: "100%",
    maxWidth: "500px",
    minHeight: "160px",
    display: "flex",
    flexDirection: "column",
    gap: "0.4rem",
    fontSize: "0.95rem",
  },
  captionsEmpty: { color: "#aaa", fontSize: "0.9rem", textAlign: "center" },
  captionLine: { margin: 0, lineHeight: 1.4 },
  muteBtn: {
    padding: "0.6rem 1.2rem",
    borderRadius: "8px",
    border: "1px solid #ccc",
    background: "#fff",
    cursor: "pointer",
  },
  subStatus: {
    fontSize: "0.85rem",
    color: "#888",
    minHeight: "1.2rem",
  },
};
