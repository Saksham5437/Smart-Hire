import { useState, useRef, useCallback, useEffect } from "react";
import {
  extractSessionTranscript,
  joinTranscriptParts,
  resolveSpeechLang,
  shouldCapitalizeNext,
} from "../utils/speechToText";
import {
  createAudioLevelMonitor,
  getSavedMicDeviceId,
  listAudioInputDevices,
  saveMicDeviceId,
} from "../utils/micMonitor";

const SPEECH_LANG_STORAGE_KEY = "smarthire_speech_lang";

function getSavedSpeechLang() {
  try {
    return localStorage.getItem(SPEECH_LANG_STORAGE_KEY) || "auto";
  } catch {
    return "auto";
  }
}

function getSpeechRecognitionConstructor() {
  if (typeof window === "undefined") return null;
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

export function useSpeechToText({ onTextUpdate }) {
  const [isSupported] = useState(() => Boolean(getSpeechRecognitionConstructor()));
  const [isListening, setIsListening] = useState(false);
  const [interimText, setInterimText] = useState("");
  const [speechError, setSpeechError] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [noSoundWarning, setNoSoundWarning] = useState(false);
  const [soundDetected, setSoundDetected] = useState(false);
  const [language, setLanguageState] = useState(() => getSavedSpeechLang());

  // On-demand microphone test state (runs only when dictation is inactive)
  const [isTestingMic, setIsTestingMic] = useState(false);
  const [micLevel, setMicLevel] = useState(0);
  const [micDevices, setMicDevices] = useState([]);
  const [selectedMicId, setSelectedMicId] = useState(() => getSavedMicDeviceId());
  const [activeMicLabel, setActiveMicLabel] = useState("");
  const [micTestError, setMicTestError] = useState("");

  const onTextUpdateRef = useRef(onTextUpdate);
  onTextUpdateRef.current = onTextUpdate;

  const recognitionRef = useRef(null);
  const wantListeningRef = useRef(false);
  const sessionTokenRef = useRef(0);
  const restartTimerRef = useRef(null);
  const noSoundTimerRef = useRef(null);
  const languageRef = useRef(getSavedSpeechLang());
  const networkRetryRef = useRef(0);
  const hasHeardAudioRef = useRef(false);
  const autoStartAttemptRef = useRef(false);

  const baseTextRef = useRef("");
  const sessionFinalRef = useRef("");
  const sessionInterimRef = useRef("");

  const testStreamRef = useRef(null);
  const testMonitorRef = useRef(null);

  const clearRestartTimer = useCallback(() => {
    if (restartTimerRef.current) {
      window.clearTimeout(restartTimerRef.current);
      restartTimerRef.current = null;
    }
  }, []);

  const clearNoSoundTimer = useCallback(() => {
    if (noSoundTimerRef.current) {
      window.clearTimeout(noSoundTimerRef.current);
      noSoundTimerRef.current = null;
    }
  }, []);

  const stopMicTest = useCallback(() => {
    if (testMonitorRef.current) {
      testMonitorRef.current.stop();
      testMonitorRef.current = null;
    }
    if (testStreamRef.current) {
      testStreamRef.current.getTracks().forEach((track) => track.stop());
      testStreamRef.current = null;
    }
    setIsTestingMic(false);
    setMicLevel(0);
  }, []);

  const startMicTest = useCallback(
    async (overrideDeviceId) => {
      if (wantListeningRef.current) return;
      stopMicTest();
      setMicTestError("");

      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setMicTestError("Microphone API is not supported in this browser.");
        return;
      }

      const desiredId = typeof overrideDeviceId === "string" ? overrideDeviceId : selectedMicId;
      const audioConstraint = desiredId
        ? { deviceId: { exact: desiredId }, echoCancellation: true, noiseSuppression: true, autoGainControl: true }
        : { echoCancellation: true, noiseSuppression: true, autoGainControl: true };

      try {
        let stream;
        try {
          stream = await navigator.mediaDevices.getUserMedia({ audio: audioConstraint, video: false });
        } catch (err) {
          if (desiredId && (err.name === "OverconstrainedError" || err.name === "NotFoundError")) {
            saveMicDeviceId("");
            setSelectedMicId("");
            stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
          } else {
            throw err;
          }
        }

        testStreamRef.current = stream;
        const inputs = await listAudioInputDevices();
        setMicDevices(inputs);

        const track = stream.getAudioTracks()[0];
        if (!track || track.readyState !== "live") {
          stopMicTest();
          setMicTestError("Microphone track is not active.");
          return;
        }

        setActiveMicLabel(track.label || "Default Microphone");
        const resolvedId = track.getSettings?.().deviceId || "";
        if (resolvedId && !desiredId) {
          setSelectedMicId(resolvedId);
          saveMicDeviceId(resolvedId);
        }

        if (track.muted) {
          setMicTestError("Selected microphone is muted in Windows or hardware.");
        }

        setIsTestingMic(true);
        testMonitorRef.current = createAudioLevelMonitor(stream, {
          onLevel: (lvl) => setMicLevel(lvl),
        });
      } catch (err) {
        if (err.name === "NotAllowedError" || err.name === "PermissionDeniedError") {
          setMicTestError("Microphone permission denied. Allow microphone access in the browser address bar.");
        } else if (err.name === "NotFoundError" || err.name === "DevicesNotFoundError") {
          setMicTestError("No microphone found on this device.");
        } else {
          setMicTestError(err.message || "Could not access microphone.");
        }
      }
    },
    [selectedMicId, stopMicTest]
  );

  const selectMicDevice = useCallback(
    (deviceId) => {
      setSelectedMicId(deviceId);
      saveMicDeviceId(deviceId);
      if (isTestingMic) {
        startMicTest(deviceId);
      }
    },
    [isTestingMic, startMicTest]
  );

  const stopActiveRecognitionInstance = useCallback((abort = false) => {
    const rec = recognitionRef.current;
    recognitionRef.current = null;
    if (!rec) return;
    try {
      rec.onresult = null;
      rec.onerror = null;
      rec.onend = null;
      rec.onaudiostart = null;
      rec.onsoundstart = null;
      rec.onspeechstart = null;
      rec.onspeechend = null;
      rec.onnomatch = null;
      if (abort) {
        rec.abort();
      } else {
        rec.stop();
      }
    } catch {
      // Ignore already-stopped recognition instance errors.
    }
  }, []);

  const commitPendingSessionToBase = useCallback(() => {
    const combined = joinTranscriptParts(
      baseTextRef.current,
      sessionFinalRef.current,
      sessionInterimRef.current
    );
    baseTextRef.current = combined;
    sessionFinalRef.current = "";
    sessionInterimRef.current = "";
    setInterimText("");
    if (onTextUpdateRef.current) {
      onTextUpdateRef.current(combined);
    }
    return combined;
  }, []);

  const spawnRecognitionSession = useCallback(
    (langOverride = null) => {
      const SpeechRecognition = getSpeechRecognitionConstructor();
      if (!SpeechRecognition || !wantListeningRef.current) return;

      clearRestartTimer();
      clearNoSoundTimer();
      stopActiveRecognitionInstance(true);

      const token = ++sessionTokenRef.current;
      const recognition = new SpeechRecognition();
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.maxAlternatives = 3;
      recognition.lang = langOverride || resolveSpeechLang(languageRef.current, navigator.language);

      recognition.onaudiostart = () => {
        if (token !== sessionTokenRef.current) return;
        setStatusMessage("Listening — speak clearly into your microphone...");
        clearNoSoundTimer();
        if (!hasHeardAudioRef.current) {
          noSoundTimerRef.current = window.setTimeout(() => {
            if (token === sessionTokenRef.current && wantListeningRef.current && !hasHeardAudioRef.current) {
              setNoSoundWarning(true);
              setStatusMessage(
                "Microphone is open, but no voice is reaching browser speech recognition. Check your mic mute switch or default input device."
              );
            }
          }, 5000);
        }
      };

      recognition.onsoundstart = () => {
        if (token !== sessionTokenRef.current) return;
        hasHeardAudioRef.current = true;
        setSoundDetected(true);
        setNoSoundWarning(false);
        clearNoSoundTimer();
        setStatusMessage("Sound detected — listening for speech...");
      };

      recognition.onspeechstart = () => {
        if (token !== sessionTokenRef.current) return;
        hasHeardAudioRef.current = true;
        networkRetryRef.current = 0;
        setSoundDetected(true);
        setNoSoundWarning(false);
        clearNoSoundTimer();
        setSpeechError("");
        setStatusMessage("Speech detected — transcribing in real time...");
      };

      recognition.onspeechend = () => {
        if (token !== sessionTokenRef.current) return;
        if (wantListeningRef.current) {
          setStatusMessage("Listening — continue speaking or click Stop...");
        }
      };

      recognition.onnomatch = () => {
        if (token !== sessionTokenRef.current) return;
        setStatusMessage("Could not recognize phrase clearly — please speak slightly louder or clearer.");
      };

      recognition.onresult = (event) => {
        if (token !== sessionTokenRef.current) return;
        hasHeardAudioRef.current = true;
        networkRetryRef.current = 0;
        setSoundDetected(true);
        setNoSoundWarning(false);
        clearNoSoundTimer();
        setSpeechError("");
        setStatusMessage("Speech detected — transcribing in real time...");

        const { finalText, interimText: nextInterim } = extractSessionTranscript(event.results, {
          capitalizeStart: shouldCapitalizeNext(baseTextRef.current),
        });

        sessionFinalRef.current = finalText;
        sessionInterimRef.current = nextInterim;
        setInterimText(nextInterim);

        const combined = joinTranscriptParts(baseTextRef.current, finalText, nextInterim);
        if (onTextUpdateRef.current) {
          onTextUpdateRef.current(combined);
        }
      };

      recognition.onerror = (event) => {
        if (token !== sessionTokenRef.current) return;
        const code = event?.error || "unknown";

        if (code === "no-speech") {
          setNoSoundWarning(true);
          setStatusMessage(
            "No speech detected yet — check that your mic isn't muted and speak clearly."
          );
          return;
        }

        if (code === "aborted") {
          return;
        }

        if (code === "not-allowed" || code === "service-not-allowed") {
          wantListeningRef.current = false;
          clearNoSoundTimer();
          setIsListening(false);
          setStatusMessage("");
          setSpeechError(
            "Microphone or speech service permission was denied. Allow microphone access in your browser and try again."
          );
          return;
        }

        if (code === "audio-capture") {
          wantListeningRef.current = false;
          clearNoSoundTimer();
          setIsListening(false);
          setStatusMessage("");
          setSpeechError(
            "No working microphone was detected. Make sure no other app has locked your microphone and check your Windows/browser input device."
          );
          return;
        }

        if (code === "language-not-supported") {
          if (recognition.lang !== "en-US") {
            languageRef.current = "en-US";
            setLanguageState("en-US");
            setStatusMessage("Switched dictation language to English (US)...");
            return;
          }
          wantListeningRef.current = false;
          clearNoSoundTimer();
          setIsListening(false);
          setStatusMessage("");
          setSpeechError("Selected speech language is not supported by this browser.");
          return;
        }

        if (code === "network") {
          if (networkRetryRef.current < 1) {
            networkRetryRef.current += 1;
            setStatusMessage("Reconnecting to speech recognition service...");
            return;
          }
          wantListeningRef.current = false;
          clearNoSoundTimer();
          setIsListening(false);
          setStatusMessage("");
          setSpeechError(
            "Speech recognition service is unreachable (network error). Ensure internet access or use Chrome/Edge for live voice dictation, or type your answer."
          );
          return;
        }

        setSpeechError(`Speech recognition error (${code}). Please try again.`);
      };

      recognition.onend = () => {
        if (token !== sessionTokenRef.current) return;
        recognitionRef.current = null;
        clearNoSoundTimer();

        commitPendingSessionToBase();

        if (wantListeningRef.current) {
          clearRestartTimer();
          restartTimerRef.current = window.setTimeout(() => {
            if (token === sessionTokenRef.current && wantListeningRef.current) {
              spawnRecognitionSession();
            }
          }, 40);
        } else {
          setIsListening(false);
          setStatusMessage("");
        }
      };

      recognitionRef.current = recognition;
      try {
        recognition.start();
      } catch {
        if (token === sessionTokenRef.current) {
          wantListeningRef.current = false;
          clearNoSoundTimer();
          setIsListening(false);
          if (autoStartAttemptRef.current) {
            setStatusMessage("Click anywhere or press Speech-to-Text to activate live voice dictation.");
          } else {
            setStatusMessage("");
            setSpeechError("Could not start speech recognition. Please try clicking Speech-to-Text again.");
          }
        }
      }
    },
    [clearNoSoundTimer, clearRestartTimer, commitPendingSessionToBase, stopActiveRecognitionInstance]
  );

  const start = useCallback(
    (initialText = "", { auto = false } = {}) => {
      if (!isSupported) {
        if (!auto) {
          setSpeechError(
            "Live speech recognition is not supported in this browser. Please use Chrome or Edge, or type your answer."
          );
        }
        return;
      }

      autoStartAttemptRef.current = Boolean(auto);
      // Stop any open Mic Test stream synchronously so SpeechRecognition gets exclusive/uncontested mic access
      stopMicTest();
      clearRestartTimer();
      clearNoSoundTimer();
      networkRetryRef.current = 0;
      hasHeardAudioRef.current = false;

      baseTextRef.current = initialText || "";
      sessionFinalRef.current = "";
      sessionInterimRef.current = "";
      setInterimText("");
      setSpeechError("");
      setNoSoundWarning(false);
      setSoundDetected(false);
      wantListeningRef.current = true;
      setIsListening(true);
      setStatusMessage("Listening — speak your answer clearly...");

      // Start SpeechRecognition synchronously within the user click gesture
      spawnRecognitionSession();
    },
    [clearNoSoundTimer, clearRestartTimer, isSupported, spawnRecognitionSession, stopMicTest]
  );

  const stopAndCommit = useCallback(() => {
    wantListeningRef.current = false;
    sessionTokenRef.current += 1;
    clearRestartTimer();
    clearNoSoundTimer();
    stopActiveRecognitionInstance(false);
    const committed = commitPendingSessionToBase();
    setIsListening(false);
    setStatusMessage("");
    setNoSoundWarning(false);
    return committed;
  }, [clearNoSoundTimer, clearRestartTimer, commitPendingSessionToBase, stopActiveRecognitionInstance]);

  const toggle = useCallback(
    (currentText = "") => {
      if (wantListeningRef.current || isListening) {
        return stopAndCommit();
      }
      start(currentText);
      return currentText;
    },
    [isListening, start, stopAndCommit]
  );

  const syncManualEdit = useCallback(
    (nextText) => {
      baseTextRef.current = nextText || "";
      sessionFinalRef.current = "";
      sessionInterimRef.current = "";
      setInterimText("");

      if (wantListeningRef.current) {
        clearRestartTimer();
        stopActiveRecognitionInstance(true);
        restartTimerRef.current = window.setTimeout(() => {
          if (wantListeningRef.current) {
            spawnRecognitionSession();
          }
        }, 120);
      }
    },
    [clearRestartTimer, spawnRecognitionSession, stopActiveRecognitionInstance]
  );

  const setLanguage = useCallback(
    (nextLang) => {
      languageRef.current = nextLang;
      setLanguageState(nextLang);
      try {
        localStorage.setItem(SPEECH_LANG_STORAGE_KEY, nextLang);
      } catch {
        // Ignore storage errors.
      }
      if (wantListeningRef.current) {
        commitPendingSessionToBase();
        clearRestartTimer();
        stopActiveRecognitionInstance(true);
        restartTimerRef.current = window.setTimeout(() => {
          if (wantListeningRef.current) {
            spawnRecognitionSession(resolveSpeechLang(nextLang, navigator.language));
          }
        }, 60);
      }
    },
    [clearRestartTimer, commitPendingSessionToBase, spawnRecognitionSession, stopActiveRecognitionInstance]
  );

  const resetForNewQuestion = useCallback(
    (initialText = "") => {
      wantListeningRef.current = false;
      sessionTokenRef.current += 1;
      clearRestartTimer();
      clearNoSoundTimer();
      stopActiveRecognitionInstance(true);
      stopMicTest();
      baseTextRef.current = initialText || "";
      sessionFinalRef.current = "";
      sessionInterimRef.current = "";
      setInterimText("");
      setSpeechError("");
      setStatusMessage("");
      setNoSoundWarning(false);
      setSoundDetected(false);
      setIsListening(false);
    },
    [clearNoSoundTimer, clearRestartTimer, stopActiveRecognitionInstance, stopMicTest]
  );

  useEffect(() => {
    return () => {
      wantListeningRef.current = false;
      sessionTokenRef.current += 1;
      clearRestartTimer();
      clearNoSoundTimer();
      stopActiveRecognitionInstance(true);
      stopMicTest();
    };
  }, [clearNoSoundTimer, clearRestartTimer, stopActiveRecognitionInstance, stopMicTest]);

  return {
    isSupported,
    isListening,
    interimText,
    speechError,
    statusMessage,
    noSoundWarning,
    soundDetected,
    language,
    setLanguage,
    start,
    stopAndCommit,
    toggle,
    syncManualEdit,
    resetForNewQuestion,
    // On-demand mic tester
    isTestingMic,
    micLevel,
    micDevices,
    selectedMicId,
    activeMicLabel,
    micTestError,
    startMicTest,
    stopMicTest,
    selectMicDevice,
  };
}
