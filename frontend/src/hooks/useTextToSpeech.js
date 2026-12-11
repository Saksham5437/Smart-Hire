import { useState, useEffect, useRef, useCallback } from "react";
import { pickPreferredVoice } from "../utils/textToSpeech";

function isSpeechSynthesisSupported() {
  return (
    typeof window !== "undefined" &&
    "speechSynthesis" in window &&
    typeof window.SpeechSynthesisUtterance === "function"
  );
}

export function useTextToSpeech({ onStart, onEnd } = {}) {
  const [isSupported] = useState(() => isSpeechSynthesisSupported());
  const [isSpeaking, setIsSpeaking] = useState(false);

  const voicesRef = useRef([]);
  const tokenRef = useRef(0);
  const keepAliveRef = useRef(null);
  const onStartRef = useRef(onStart);
  const onEndRef = useRef(onEnd);
  onStartRef.current = onStart;
  onEndRef.current = onEnd;

  const clearKeepAlive = useCallback(() => {
    if (keepAliveRef.current) {
      window.clearInterval(keepAliveRef.current);
      keepAliveRef.current = null;
    }
  }, []);

  useEffect(() => {
    if (!isSupported) return;

    const loadVoices = () => {
      try {
        voicesRef.current = window.speechSynthesis.getVoices() || [];
      } catch {
        voicesRef.current = [];
      }
    };

    loadVoices();
    window.speechSynthesis.addEventListener?.("voiceschanged", loadVoices);
    return () => {
      window.speechSynthesis.removeEventListener?.("voiceschanged", loadVoices);
    };
  }, [isSupported]);

  const stop = useCallback(
    ({ notifyEnd = false } = {}) => {
      tokenRef.current += 1;
      clearKeepAlive();
      if (isSupported) {
        try {
          window.speechSynthesis.cancel();
        } catch {
          // Ignore synthesis cancel failures.
        }
      }
      setIsSpeaking(false);
      if (notifyEnd && onEndRef.current) {
        onEndRef.current();
      }
    },
    [clearKeepAlive, isSupported]
  );

  const speak = useCallback(
    (text, { lang = "en-US", rate = 0.98, pitch = 1.0 } = {}) => {
      const clean = (text || "").trim();
      if (!isSupported || !clean) return false;

      tokenRef.current += 1;
      const activeToken = tokenRef.current;
      clearKeepAlive();

      try {
        window.speechSynthesis.cancel();
      } catch {
        // Ignore cancel errors before starting fresh utterance.
      }

      if (onStartRef.current) {
        onStartRef.current();
      }

      const utterance = new window.SpeechSynthesisUtterance(clean);
      const voices = voicesRef.current.length
        ? voicesRef.current
        : window.speechSynthesis.getVoices?.() || [];
      const voice = pickPreferredVoice(voices, lang);
      if (voice) {
        utterance.voice = voice;
        utterance.lang = voice.lang || lang;
      } else {
        utterance.lang = lang;
      }
      utterance.rate = rate;
      utterance.pitch = pitch;
      utterance.volume = 1.0;

      utterance.onstart = () => {
        if (tokenRef.current !== activeToken) return;
        setIsSpeaking(true);
      };

      const finish = () => {
        if (tokenRef.current !== activeToken) return;
        clearKeepAlive();
        setIsSpeaking(false);
        if (onEndRef.current) {
          onEndRef.current();
        }
      };

      utterance.onend = finish;
      utterance.onerror = finish;

      setIsSpeaking(true);
      window.speechSynthesis.speak(utterance);

      // Work around Chromium's ~15s speechSynthesis pause bug on longer questions.
      keepAliveRef.current = window.setInterval(() => {
        if (tokenRef.current !== activeToken) {
          clearKeepAlive();
          return;
        }
        if (window.speechSynthesis.paused) {
          window.speechSynthesis.resume();
        }
      }, 4000);

      return true;
    },
    [clearKeepAlive, isSupported]
  );

  useEffect(() => {
    return () => {
      tokenRef.current += 1;
      clearKeepAlive();
      if (isSupported) {
        try {
          window.speechSynthesis.cancel();
        } catch {
          // Ignore unmount cancel errors.
        }
      }
    };
  }, [clearKeepAlive, isSupported]);

  return {
    isSupported,
    isSpeaking,
    speak,
    stop,
  };
}
