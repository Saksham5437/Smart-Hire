export const MIC_STORAGE_KEY = "smarthire_mic_device_id";

export function getSavedMicDeviceId() {
  try {
    return localStorage.getItem(MIC_STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

export function saveMicDeviceId(deviceId) {
  try {
    if (deviceId) {
      localStorage.setItem(MIC_STORAGE_KEY, deviceId);
    } else {
      localStorage.removeItem(MIC_STORAGE_KEY);
    }
  } catch {
    // Ignore storage quota / privacy mode failures.
  }
}

/**
 * Enumerates available audio input devices. Call after getUserMedia permission is granted
 * so device labels are populated by the browser.
 */
export async function listAudioInputDevices() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) {
    return [];
  }
  try {
    const devices = await navigator.mediaDevices.enumerateDevices();
    return devices
      .filter((d) => d.kind === "audioinput")
      .map((d, idx) => ({
        deviceId: d.deviceId,
        label: d.label || `Microphone ${idx + 1}`,
      }));
  } catch {
    return [];
  }
}

/**
 * Attaches a time-domain RMS audio meter to a MediaStream and handles AudioContext autoplay suspension.
 */
export function createAudioLevelMonitor(stream, { onLevel, onStateChange } = {}) {
  const AudioContextClass =
    typeof window !== "undefined" && (window.AudioContext || window.webkitAudioContext);

  if (!AudioContextClass || !stream) {
    return {
      resume: async () => {},
      stop: () => {},
    };
  }

  const audioCtx = new AudioContextClass();
  const analyser = audioCtx.createAnalyser();
  analyser.fftSize = 256;
  analyser.smoothingTimeConstant = 0.45;

  const source = audioCtx.createMediaStreamSource(stream);
  source.connect(analyser);

  const timeData = new Uint8Array(analyser.fftSize);
  let frameId = null;
  let stopped = false;

  const notifyState = () => {
    if (!stopped && onStateChange) {
      onStateChange(audioCtx.state);
    }
  };

  const resumeContext = async () => {
    if (stopped || audioCtx.state === "closed") return;
    if (audioCtx.state === "suspended") {
      try {
        await audioCtx.resume();
      } catch {
        // Browser may still require a user gesture before resuming.
      }
      notifyState();
    }
  };

  const handleUserGesture = () => {
    resumeContext();
  };

  window.addEventListener("pointerdown", handleUserGesture, { passive: true });
  window.addEventListener("keydown", handleUserGesture, { passive: true });
  audioCtx.addEventListener?.("statechange", notifyState);

  resumeContext();
  notifyState();

  const sample = () => {
    if (stopped) return;
    if (audioCtx.state === "running") {
      analyser.getByteTimeDomainData(timeData);
      let sumSq = 0;
      for (let i = 0; i < timeData.length; i++) {
        const centered = (timeData[i] - 128) / 128;
        sumSq += centered * centered;
      }
      const rms = Math.sqrt(sumSq / timeData.length);
      const level = Math.min(100, Math.round(rms * 420));
      if (onLevel) onLevel(level);
    }
    frameId = requestAnimationFrame(sample);
  };

  sample();

  return {
    resume: resumeContext,
    stop: () => {
      stopped = true;
      if (frameId !== null) {
        cancelAnimationFrame(frameId);
        frameId = null;
      }
      window.removeEventListener("pointerdown", handleUserGesture);
      window.removeEventListener("keydown", handleUserGesture);
      audioCtx.removeEventListener?.("statechange", notifyState);
      try {
        source.disconnect();
      } catch {
        // Ignore disconnect failures.
      }
      if (audioCtx.state !== "closed") {
        audioCtx.close().catch(() => {});
      }
    },
  };
}
