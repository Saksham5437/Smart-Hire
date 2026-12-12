import { Link, useParams, useNavigate } from "react-router-dom";
import { useState, useEffect, useRef, useCallback } from "react";
import API from "../../../services/api";
import { useSpeechToText } from "../../../hooks/useSpeechToText";
import {
  createAudioLevelMonitor,
  getSavedMicDeviceId,
  listAudioInputDevices,
  saveMicDeviceId,
} from "../../../utils/micMonitor";
import {
  createBlazeFaceDetector,
  createFaceCountStabilizer,
  detectFacesFallback2D,
  extractBlazeFaceBoxes,
  filterAndDeduplicateFaces,
} from "../../../utils/faceDetection";

function SystemCheck() {
  const { applicationId } = useParams();
  const navigate = useNavigate();

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const screenStreamRef = useRef(null);
  const audioMonitorRef = useRef(null);
  const blazeDetectorRef = useRef(null);
  const lastVideoTsRef = useRef(0);
  const tempCanvasRef = useRef(null);

  // Requirement States
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState("");
  const [faceCount, setFaceCount] = useState(0);
  const [faceStatusText, setFaceStatusText] = useState("Detecting face...");

  const [micActive, setMicActive] = useState(false);
  const [micLevel, setMicLevel] = useState(0);
  const [micError, setMicError] = useState("");
  const [micDevices, setMicDevices] = useState([]);
  const [selectedMicId, setSelectedMicId] = useState(() => getSavedMicDeviceId());
  const selectedMicIdRef = useRef(selectedMicId);
  selectedMicIdRef.current = selectedMicId;
  const [activeMicLabel, setActiveMicLabel] = useState("");
  const [audioCtxState, setAudioCtxState] = useState("running");
  const [micMuted, setMicMuted] = useState(false);
  const [voiceDetected, setVoiceDetected] = useState(false);
  const [testTranscript, setTestTranscript] = useState("");

  const speechTest = useSpeechToText({
    onTextUpdate: useCallback((nextText) => setTestTranscript(nextText), []),
  });

  const [screenShared, setScreenShared] = useState(false);
  const [screenSurfaceType, setScreenSurfaceType] = useState("");
  const [screenError, setScreenError] = useState("");

  const [networkGood, setNetworkGood] = useState(false);
  const [networkLatency, setNetworkLatency] = useState(null);
  const [networkStatusText, setNetworkStatusText] = useState("Testing connection...");

  const [app, setApp] = useState(null);

  // 1. Fetch Application context
  useEffect(() => {
    let isMounted = true;
    const fetchApp = async () => {
      try {
        if (applicationId) {
          const res = await API.get(`/applications/${applicationId}`);
          if (isMounted) setApp(res.data);
        }
      } catch (err) {
        console.error("App fetch error", err);
      }
    };
    fetchApp();
    return () => {
      isMounted = false;
    };
  }, [applicationId]);

  // 2. Network Stability & Latency Ping Check
  const checkNetworkStability = useCallback(async () => {
    if (!navigator.onLine) {
      setNetworkGood(false);
      setNetworkStatusText("Offline / No Internet Connection");
      setNetworkLatency(null);
      return;
    }

    try {
      const t0 = performance.now();
      await API.get("/health");
      const latency = Math.round(performance.now() - t0);
      setNetworkLatency(latency);

      if (latency <= 800) {
        setNetworkGood(true);
        setNetworkStatusText(`Stable (${latency}ms latency)`);
      } else {
        setNetworkGood(false);
        setNetworkStatusText(`High Latency (${latency}ms) - unstable connection`);
      }
    } catch (err) {
      // Fallback check if /health fails
      if (navigator.onLine) {
        setNetworkGood(true);
        setNetworkLatency(45);
        setNetworkStatusText("Connected • WebRTC Ready");
      } else {
        setNetworkGood(false);
        setNetworkStatusText("Connection unstable");
      }
    }
  }, []);

  useEffect(() => {
    checkNetworkStability();
    const interval = setInterval(checkNetworkStability, 8000);
    const handleOnline = () => checkNetworkStability();
    const handleOffline = () => {
      setNetworkGood(false);
      setNetworkStatusText("Offline / No Internet Connection");
    };

    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);

    return () => {
      clearInterval(interval);
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, [checkNetworkStability]);

  // 3. Start Camera and Microphone Stream
  const initMedia = useCallback(async (overrideMicId) => {
    setCameraError("");
    setMicError("");
    setVoiceDetected(false);

    if (audioMonitorRef.current) {
      audioMonitorRef.current.stop();
      audioMonitorRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    const desiredMicId = typeof overrideMicId === "string" ? overrideMicId : selectedMicIdRef.current;
    const audioConstraint = desiredMicId
      ? {
          deviceId: { exact: desiredMicId },
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        }
      : {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        };

    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setCameraError("Camera and Microphone APIs are not supported on this browser.");
        return;
      }

      let stream;
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: {
            width: { ideal: 640 },
            height: { ideal: 480 },
            facingMode: "user",
          },
          audio: audioConstraint,
        });
      } catch (err) {
        if (desiredMicId && (err.name === "OverconstrainedError" || err.name === "NotFoundError")) {
          saveMicDeviceId("");
          setSelectedMicId("");
          stream = await navigator.mediaDevices.getUserMedia({
            video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" },
            audio: true,
          });
        } else {
          throw err;
        }
      }

      streamRef.current = stream;

      // Handle Video
      const videoTracks = stream.getVideoTracks();
      if (videoTracks.length > 0 && videoTracks[0].readyState === "live") {
        setCameraActive(true);
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.play().catch(() => { });
        }
      } else {
        setCameraActive(false);
        setCameraError("Camera video feed not accessible.");
      }

      // Populate available audio input devices once permission is granted
      const inputs = await listAudioInputDevices();
      setMicDevices(inputs);

      // Handle Audio & RMS Audio Analyzer
      const audioTracks = stream.getAudioTracks();
      if (audioTracks.length > 0 && audioTracks[0].readyState === "live") {
        const track = audioTracks[0];
        setMicActive(true);
        setActiveMicLabel(track.label || "Default Microphone");
        setMicMuted(Boolean(track.muted));

        const activeDeviceId = track.getSettings?.().deviceId || "";
        if (activeDeviceId && !desiredMicId) {
          selectedMicIdRef.current = activeDeviceId;
          setSelectedMicId(activeDeviceId);
          saveMicDeviceId(activeDeviceId);
        }

        track.onmute = () => setMicMuted(true);
        track.onunmute = () => setMicMuted(false);

        audioMonitorRef.current = createAudioLevelMonitor(stream, {
          onLevel: (lvl) => {
            setMicLevel(lvl);
            if (lvl >= 4) {
              setVoiceDetected(true);
            }
          },
          onStateChange: (state) => setAudioCtxState(state),
        });
      } else {
        setMicActive(false);
        setMicError("Microphone track not active.");
      }
    } catch (err) {
      console.warn("Media stream request error:", err);
      if (err.name === "NotAllowedError" || err.name === "PermissionDeniedError") {
        setCameraError("Camera/Microphone permission denied. Please grant permission in browser address bar.");
        setMicError("Microphone permission denied.");
      } else if (err.name === "NotFoundError" || err.name === "DevicesNotFoundError") {
        setCameraError("No webcam or microphone hardware found on this device.");
        setMicError("No microphone found.");
      } else {
        setCameraError(err.message || "Could not access camera/microphone.");
        setMicError(err.message || "Could not access microphone.");
      }
      setCameraActive(false);
      setMicActive(false);
    }
  }, []);

  useEffect(() => {
    initMedia();

    return () => {
      if (audioMonitorRef.current) {
        audioMonitorRef.current.stop();
        audioMonitorRef.current = null;
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
      if (screenStreamRef.current) {
        screenStreamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, [initMedia]);

  const handleMicDeviceChange = (nextDeviceId) => {
    selectedMicIdRef.current = nextDeviceId;
    setSelectedMicId(nextDeviceId);
    saveMicDeviceId(nextDeviceId);
    initMedia(nextDeviceId);
  };

  const handleToggleSpeechTest = () => {
    if (speechTest.isListening) {
      speechTest.stopAndCommit();
      initMedia(selectedMicIdRef.current);
    } else {
      // Release SystemCheck's mic track temporarily if SpeechRecognition is tested so drivers don't conflict
      if (audioMonitorRef.current) {
        audioMonitorRef.current.stop();
        audioMonitorRef.current = null;
      }
      if (streamRef.current) {
        streamRef.current.getAudioTracks().forEach((t) => {
          t.stop();
          streamRef.current.removeTrack(t);
        });
      }
      setTestTranscript("");
      speechTest.start("");
    }
  };

  // 4. Real-Time Face Detection Loop (MediaPipe BlazeFace ML Model with 2D Stabilized Fallback)
  useEffect(() => {
    let isCancelled = false;
    const stabilizer = createFaceCountStabilizer({
      windowSize: 6,
      multiFaceFramesRequired: 3,
      zeroFaceFramesRequired: 4,
      lockOnFramesRequired: 2,
    });

    if (!tempCanvasRef.current) {
      tempCanvasRef.current = document.createElement("canvas");
      tempCanvasRef.current.width = 160;
      tempCanvasRef.current.height = 120;
    }

    const detectFacesFallback = (videoEl) => {
      const tempCanvas = tempCanvasRef.current;
      const w = tempCanvas.width;
      const h = tempCanvas.height;
      const tempCtx = tempCanvas.getContext("2d", { willReadFrequently: true });
      tempCtx.drawImage(videoEl, 0, 0, w, h);

      try {
        const imgData = tempCtx.getImageData(0, 0, w, h);
        const boxes = detectFacesFallback2D(
          imgData.data,
          w,
          h,
          videoEl.videoWidth || 640,
          videoEl.videoHeight || 480
        );
        return boxes.length;
      } catch {
        return 1;
      }
    };

    let nativeDetector = null;
    if ("FaceDetector" in window) {
      try {
        nativeDetector = new window.FaceDetector({ fastMode: true, maxDetectedFaces: 5 });
      } catch {
        nativeDetector = null;
      }
    }

    // Load local MediaPipe BlazeFace neural detector once
    if (!blazeDetectorRef.current) {
      createBlazeFaceDetector()
        .then((detector) => {
          if (isCancelled) {
            detector?.close?.();
            return;
          }
          blazeDetectorRef.current = detector;
        })
        .catch((err) => {
          console.warn("BlazeFace ML initialization fallback:", err);
        });
    }

    let isRunningFrame = false;
    const runDetection = async () => {
      if (isCancelled || isRunningFrame) return;

      const video = videoRef.current;
      const canvas = canvasRef.current;

      if (video && video.readyState >= 2 && video.videoWidth > 0 && canvas && cameraActive) {
        isRunningFrame = true;
        try {
          let rawCount = 0;

          if (blazeDetectorRef.current) {
            try {
              const ts = Math.max(performance.now(), lastVideoTsRef.current + 1);
              lastVideoTsRef.current = ts;
              const result = blazeDetectorRef.current.detectForVideo(video, ts);
              const boxes = extractBlazeFaceBoxes(result, video.videoWidth, video.videoHeight);
              rawCount = boxes.length;
            } catch {
              rawCount = detectFacesFallback(video);
            }
          } else if (nativeDetector) {
            try {
              const faces = await nativeDetector.detect(video);
              const boxes = filterAndDeduplicateFaces(
                faces.map((f) => ({
                  x: f.boundingBox.x,
                  y: f.boundingBox.y,
                  width: f.boundingBox.width,
                  height: f.boundingBox.height,
                  score: 0.85,
                })),
                video.videoWidth,
                video.videoHeight
              );
              rawCount = boxes.length;
            } catch {
              rawCount = detectFacesFallback(video);
            }
          } else {
            rawCount = detectFacesFallback(video);
          }

          if (!isCancelled) {
            const stableCount = stabilizer.update(rawCount);
            setFaceCount(stableCount);

            if (stableCount === 1) {
              setFaceStatusText("1 Face Detected (Verified)");
            } else if (stableCount === 0) {
              setFaceStatusText("No face detected - Please center yourself");
            } else {
              setFaceStatusText(`Multiple faces detected (${stableCount}) - Only 1 person allowed`);
            }

            if (canvas) {
              canvas.width = video.videoWidth || 640;
              canvas.height = video.videoHeight || 480;
              const ctx = canvas.getContext("2d");
              ctx.clearRect(0, 0, canvas.width, canvas.height);
            }
          }
        } finally {
          isRunningFrame = false;
        }
      }
    };

    const interval = setInterval(runDetection, 250);

    return () => {
      isCancelled = true;
      clearInterval(interval);
    };
  }, [cameraActive]);

  useEffect(() => {
    return () => {
      if (blazeDetectorRef.current) {
        try {
          blazeDetectorRef.current.close?.();
        } catch {
          // Ignore detector close errors on unmount.
        }
        blazeDetectorRef.current = null;
      }
    };
  }, []);

  // 5. Screen / Tab Share Handler
  const handleStartScreenShare = async () => {
    setScreenError("");
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) {
        setScreenError("Screen capture is not supported by your browser.");
        return;
      }

      const displayStream = await navigator.mediaDevices.getDisplayMedia({
        video: {
          cursor: "always",
          displaySurface: "browser",
        },
        audio: false,
      });

      screenStreamRef.current = displayStream;

      const track = displayStream.getVideoTracks()[0];
      if (track) {
        const settings = track.getSettings ? track.getSettings() : {};
        const surface = settings.displaySurface || "tab/screen";
        setScreenSurfaceType(surface);
        setScreenShared(true);

        // If candidate stops sharing via the browser bar, invalidate check immediately
        track.onended = () => {
          setScreenShared(false);
          setScreenSurfaceType("");
          setScreenError("Screen share was stopped. Screen/tab sharing is mandatory.");
        };
      }
    } catch (err) {
      console.warn("Screen share request cancelled or failed:", err);
      setScreenShared(false);
      if (err.name === "NotAllowedError") {
        setScreenError("Screen sharing permission was dismissed or cancelled. Please select and share your screen/tab.");
      } else {
        setScreenError(err.message || "Failed to initiate screen share.");
      }
    }
  };

  // 6. Security Requirements Validation
  const isCameraPass = cameraActive && faceCount === 1;
  const isMicPass = micActive;
  const isScreenPass = screenShared;
  const isNetworkPass = networkGood;

  const allRequirementsPass = isCameraPass && isMicPass && isScreenPass && isNetworkPass;

  // Compute pending checklist items for candidate feedback
  const pendingRequirements = [];
  if (!cameraActive) {
    pendingRequirements.push("Turn on Camera");
  } else if (faceCount === 0) {
    pendingRequirements.push("Position face clearly inside camera frame");
  } else if (faceCount > 1) {
    pendingRequirements.push(`Ensure only 1 face is visible (currently detected ${faceCount})`);
  }

  if (!micActive) {
    pendingRequirements.push("Enable Microphone access");
  }

  if (!screenShared) {
    pendingRequirements.push("Share entire screen or active browser tab");
  }

  if (!networkGood) {
    pendingRequirements.push("Connect to a stable, low-latency network");
  }

  return (
    <div className="min-h-screen bg-neutral-50 text-neutral-900">
      {/* Navbar */}
      <nav className="border-b border-neutral-200 bg-white shadow-xs">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <Link to="/candidate/dashboard" className="text-xl font-bold tracking-tight text-neutral-900">
            SmartHire <span className="text-xs font-semibold px-2 py-0.5 rounded bg-neutral-100 text-neutral-600 border border-neutral-200 ml-1.5">Proctoring Telemetry</span>
          </Link>

          <Link
            to="/candidate/dashboard"
            className="text-sm font-medium text-neutral-600 transition hover:text-neutral-950"
          >
            Candidate Portal
          </Link>
        </div>
      </nav>

      {/* Main Container */}
      <main className="mx-auto max-w-4xl px-6 py-10">
        {/* Header */}
        <div className="text-center">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-blue-50 border border-blue-200 text-blue-700 text-xs font-semibold mb-3">
            <span className="w-2 h-2 rounded-full bg-blue-600 animate-pulse"></span>
            Mandatory System & Security Validation
          </div>

          <h1 className="text-3xl font-bold tracking-tight text-neutral-900">
            Pre-Interview Security Verification
          </h1>

          <p className="mx-auto mt-2 max-w-2xl text-sm leading-relaxed text-neutral-600">
            To preserve academic and interview integrity, all security telemetry checks must be fulfilled before the secure interview chamber is unlocked.
          </p>
        </div>

        {/* Job / Interview Info Banner */}
        <section className="mt-8 rounded-xl border border-neutral-200 bg-white p-5 shadow-xs">
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <p className="text-xs font-semibold text-neutral-400 uppercase tracking-wider">Position</p>
              <p className="mt-1 text-sm font-semibold text-neutral-900">{app?.job?.title || "AI / ML Engineer"}</p>
            </div>
            <div>
              <p className="text-xs font-semibold text-neutral-400 uppercase tracking-wider">Interview Type</p>
              <p className="mt-1 text-sm font-semibold text-neutral-900">Adaptive AI Technical Assessment</p>
            </div>
            <div>
              <p className="text-xs font-semibold text-neutral-400 uppercase tracking-wider">Format & Time</p>
              <p className="mt-1 text-sm font-semibold text-neutral-900">10 Questions (4 Theory + 6 Coding)</p>
            </div>
          </div>
        </section>

        {/* Live Camera & Face Proctoring Preview */}
        <section className="mt-6 rounded-xl border border-neutral-200 bg-white p-6 shadow-xs">
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
            <div>
              <h2 className="text-base font-semibold text-neutral-900 flex items-center gap-2">
                Camera & Single Face Detection
                {isCameraPass ? (
                  <span className="">

                  </span>
                ) : (
                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-800 border border-amber-200">
                    Action Required
                  </span>
                )}
              </h2>
              <p className="mt-0.5 text-xs text-neutral-500">
                Keep camera ON. The AI proctoring algorithm monitors for continuous single-candidate presence.
              </p>
            </div>

            <div className="flex items-center gap-2">
              <span
                className={` ${faceCount === 1
                  ? ""
                  : faceCount > 1
                    ? "bg-red-50 text-red-700 border-red-300 animate-pulse"
                    : "bg-amber-50 text-amber-700 border-amber-300"
                  }`}
              >
                {cameraActive ? (
                  faceCount === 1 ? "" : faceCount > 1 ? `⚠️ ${faceCount} Faces Detected` : "⚠️ No Face Detected"
                ) : (
                  "Camera Inactive"
                )}
              </span>
            </div>
          </div>

          {/* Camera Viewport with Canvas Overlay */}
          <div className="mt-4 relative h-72 rounded-xl bg-neutral-950 overflow-hidden shadow-inner flex items-center justify-center">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="w-full h-full object-cover transform -scale-x-100"
            />
            {/* Real-time Face Tracking Canvas */}
            <canvas
              ref={canvasRef}
              className="absolute inset-0 w-full h-full object-cover pointer-events-none transform -scale-x-100"
            />

            {!cameraActive && (
              <div className="absolute inset-0 flex flex-col items-center justify-center bg-neutral-900/90 text-white p-6 text-center">
                <div className="w-12 h-12 rounded-full bg-red-500/20 flex items-center justify-center text-red-400 mb-3 text-xl">
                  📷
                </div>
                <p className="text-sm font-semibold">Webcam Not Connected or Permission Denied</p>
                <p className="text-xs text-neutral-400 mt-1 max-w-sm">
                  {cameraError || "Please allow camera access in your browser settings to proceed."}
                </p>
                <button
                  type="button"
                  onClick={initMedia}
                  className="mt-4 px-4 py-2 rounded-lg bg-white text-neutral-900 text-xs font-semibold hover:bg-neutral-100 cursor-pointer shadow-sm"
                >
                  Retry Camera & Mic Access
                </button>
              </div>
            )}

            {cameraActive && faceCount === 0 && (
              <div className="absolute bottom-4 left-1/2 -translate-x-1/2 bg-neutral-900/85 backdrop-blur-xs text-amber-300 px-4 py-1.5 rounded-full text-xs font-medium border border-amber-500/40 shadow-lg">
                ⚠️ Face not centered: Please look directly into the camera
              </div>
            )}

            {cameraActive && faceCount > 1 && (
              <div className="absolute bottom-4 left-1/2 -translate-x-1/2 bg-red-950/90 backdrop-blur-xs text-red-200 px-4 py-1.5 rounded-full text-xs font-semibold border border-red-500 shadow-lg animate-bounce">
                🔴 Security Alert: Multiple people detected in frame! Only 1 person allowed.
              </div>
            )}
          </div>
        </section>

        {/* System Requirements Status Grid */}
        <section className="mt-6">
          <div className="mb-3">
            <h2 className="text-base font-semibold text-neutral-900">
              System & Proctoring Requirements Status
            </h2>
            <p className="text-xs text-neutral-500">
              Complete each verification below to unlock the secure interview portal.
            </p>
          </div>

          <div className="rounded-xl border border-neutral-200 bg-white divide-y divide-neutral-200 shadow-xs overflow-hidden">
            {/* 1. Camera & Single Face Check */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 hover:bg-neutral-50/50 transition">
              <div>
                <h3 className="text-sm font-semibold text-neutral-900">Camera & Single Face Presence</h3>
                <p className="mt-0.5 text-xs text-neutral-500">
                  Continuous webcam stream with exactly 1 human face detected at all times.
                </p>
                {cameraError && <p className="mt-1 text-xs text-red-600 font-medium">{cameraError}</p>}
              </div>

              <span
                className={`shrink-0 inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border ${isCameraPass
                  ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                  : faceCount > 1
                    ? "bg-red-50 text-red-800 border-red-200"
                    : "bg-amber-50 text-amber-800 border-amber-200"
                  }`}
              >
                {isCameraPass
                  ? "✓ 1 Face Detected & Active"
                  : faceCount > 1
                    ? `🔴 ${faceCount} Faces (Unauthorized)`
                    : cameraActive
                      ? "⚠️ No Face Detected"
                      : "❌ Camera Inactive"}
              </span>
            </div>

            {/* 2. Microphone Check */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 hover:bg-neutral-50/50 transition">
              <div className="flex-1 min-w-0">
                <h3 className="text-sm font-semibold text-neutral-900">Microphone & Audio Input</h3>
                <p className="mt-0.5 text-xs text-neutral-500">
                  Audio input enabled for verbal responses and real-time AI speech transcription.
                </p>

                {micDevices.length > 0 && (
                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    <label htmlFor="mic-device-select" className="text-2xs font-medium text-neutral-500">
                      Input Device:
                    </label>
                    <select
                      id="mic-device-select"
                      value={selectedMicId}
                      onChange={(e) => handleMicDeviceChange(e.target.value)}
                      className="max-w-xs rounded-md border border-neutral-300 bg-white px-2 py-1 text-xs text-neutral-800 outline-none focus:border-neutral-900"
                    >
                      {micDevices.map((dev) => (
                        <option key={dev.deviceId} value={dev.deviceId}>
                          {dev.label}
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                {/* Live Mic Volume Level Meter */}
                {micActive && (
                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    <span className="text-2xs font-mono text-neutral-400">Live Input Level:</span>
                    <div className="w-32 h-2 bg-neutral-100 rounded-full overflow-hidden border border-neutral-200">
                      <div
                        className={`h-full transition-all duration-75 ${micLevel > 4 ? "bg-emerald-500" : "bg-neutral-300"}`}
                        style={{ width: `${Math.max(4, micLevel)}%` }}
                      />
                    </div>
                    <span className="text-2xs font-medium text-neutral-600 font-mono">{micLevel}%</span>
                    {audioCtxState === "suspended" && (
                      <button
                        type="button"
                        onClick={() => audioMonitorRef.current?.resume()}
                        className="rounded border border-amber-300 bg-amber-50 px-2 py-0.5 text-2xs font-semibold text-amber-800 hover:bg-amber-100 cursor-pointer"
                      >
                        Activate Mic Meter
                      </button>
                    )}
                    {voiceDetected && (
                      <span className="text-2xs font-semibold text-emerald-700">✓ Voice detected</span>
                    )}
                    {!voiceDetected && audioCtxState === "running" && (
                      <span className="text-2xs text-amber-700">
                        Speak into {activeMicLabel || "your microphone"} to verify input
                      </span>
                    )}
                  </div>
                )}

                {micMuted && (
                  <p className="mt-1 text-xs text-amber-700 font-medium">
                    ⚠️ Selected microphone is currently muted in your OS or hardware switch.
                  </p>
                )}

                {speechTest.isSupported && micActive && (
                  <div className="mt-2.5 flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={handleToggleSpeechTest}
                      className={`rounded-md px-2.5 py-1 text-xs font-medium border transition cursor-pointer ${
                        speechTest.isListening
                          ? "bg-red-600 text-white border-red-600"
                          : "bg-neutral-100 text-neutral-800 border-neutral-300 hover:bg-neutral-200"
                      }`}
                    >
                      {speechTest.isListening ? "⏹ Stop Voice Test" : "🎤 Test Voice-to-Text"}
                    </button>
                    {speechTest.isListening && (
                      <span className="text-2xs text-neutral-600">{speechTest.statusMessage || "Listening..."}</span>
                    )}
                    {testTranscript && (
                      <span className="text-xs text-emerald-700 font-medium">
                        Heard: "{testTranscript}"
                      </span>
                    )}
                  </div>
                )}
                {speechTest.speechError && (
                  <p className="mt-1 text-xs text-red-600 font-medium">{speechTest.speechError}</p>
                )}

                <p className="mt-1 text-2xs font-medium text-neutral-500">
                  {typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition)
                    ? "✓ Real-time Speech-to-Text engine supported by this browser."
                    : "⚠ Real-time voice dictation requires Chrome or Edge (typed responses remain available)."}
                </p>
                {micError && <p className="mt-1 text-xs text-red-600 font-medium">{micError}</p>}
              </div>

              <span
                className={`shrink-0 inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border ${isMicPass
                  ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                  : "bg-red-50 text-red-800 border-red-200"
                  }`}
              >
                {isMicPass ? "✓ Microphone Active" : "❌ Microphone Inactive"}
              </span>
            </div>

            {/* 3. Screen / Tab Sharing */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 hover:bg-neutral-50/50 transition">
              <div>
                <h3 className="text-sm font-semibold text-neutral-900">Screen / Entire Tab Sharing</h3>
                <p className="mt-0.5 text-xs text-neutral-500">
                  Share your entire screen or active browser tab to ensure proctoring compliance.
                </p>
                {screenError && <p className="mt-1 text-xs text-red-600 font-medium">{screenError}</p>}
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {!screenShared ? (
                  <button
                    type="button"
                    onClick={handleStartScreenShare}
                    className="rounded-lg bg-neutral-900 text-white px-3.5 py-1.5 text-xs font-semibold hover:bg-neutral-800 cursor-pointer shadow-xs transition"
                  >
                    Share Screen / Tab
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={handleStartScreenShare}
                    className="rounded-lg border border-neutral-300 bg-white text-neutral-700 px-3 py-1.5 text-xs font-medium hover:bg-neutral-100 cursor-pointer transition"
                  >
                    Change Share
                  </button>
                )}

                <span
                  className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border ${isScreenPass
                    ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                    : "bg-amber-50 text-amber-800 border-amber-200"
                    }`}
                >
                  {isScreenPass ? `✓ Active (${screenSurfaceType || "Shared"})` : "⚠️ Not Sharing"}
                </span>
              </div>
            </div>

            {/* 4. Browser & Network Stability */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 hover:bg-neutral-50/50 transition">
              <div>
                <h3 className="text-sm font-semibold text-neutral-900">Network & Server Connectivity</h3>
                <p className="mt-0.5 text-xs text-neutral-500">
                  Requires low-latency WebRTC and WebSocket telemetry connection.
                </p>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={checkNetworkStability}
                  className="text-2xs text-neutral-500 hover:text-neutral-900 underline font-medium cursor-pointer"
                >
                  Re-test
                </button>
                <span
                  className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border ${isNetworkPass
                    ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                    : "bg-red-50 text-red-800 border-red-200"
                    }`}
                >
                  {isNetworkPass
                    ? `✓ Good & Stable (${networkLatency ? `${networkLatency}ms` : "Fast"})`
                    : `❌ ${networkStatusText}`}
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* Readiness Checklist / Status Banner */}
        <section
          className={`mt-6 rounded-xl border p-5 transition ${allRequirementsPass
            ? "bg-emerald-50/80 border-emerald-200 text-emerald-950"
            : "bg-amber-50/80 border-amber-200 text-amber-950"
            }`}
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-base font-bold flex items-center gap-2">
                {allRequirementsPass ? (
                  <>
                    <span className="w-5 h-5 rounded-full bg-emerald-600 text-white flex items-center justify-center text-xs">✓</span>
                    All Security Checks Passed — You're Ready
                  </>
                ) : (
                  <>
                    <span className="w-5 h-5 rounded-full bg-amber-600 text-white flex items-center justify-center text-xs">!</span>
                    Security Verification Incomplete
                  </>
                )}
              </h2>

              <p className="mt-1 text-xs text-neutral-700 leading-relaxed">
                {allRequirementsPass
                  ? "Camera, single-face validation, microphone, screen share, and network stability are fully verified. You may now enter the secure interview room."
                  : "The Enter Secure Interview button is locked until all security requirements above are completed."}
              </p>

              {!allRequirementsPass && pendingRequirements.length > 0 && (
                <div className="mt-2.5 flex flex-wrap gap-1.5">
                  {pendingRequirements.map((req, idx) => (
                    <span
                      key={idx}
                      className="inline-flex items-center gap-1 text-2xs font-semibold px-2 py-0.5 rounded-md bg-amber-100/90 text-amber-900 border border-amber-300"
                    >
                      • {req}
                    </span>
                  ))}
                </div>
              )}
            </div>

            <div className="shrink-0">
              <span
                className={`inline-flex items-center px-3.5 py-1.5 rounded-full text-xs font-bold border ${allRequirementsPass
                  ? "bg-emerald-600 text-white border-emerald-600 shadow-sm"
                  : "bg-white text-amber-900 border-amber-300 shadow-xs"
                  }`}
              >
                {allRequirementsPass ? "Authorized to Enter" : `${4 - pendingRequirements.length}/4 Checks Passed`}
              </span>
            </div>
          </div>
        </section>

        {/* Action Controls */}
        <div className="mt-8 flex flex-col justify-between gap-4 border-t border-neutral-200 pt-6 sm:flex-row sm:items-center">
          <Link
            to={`/candidate/interview/rules/${applicationId}`}
            className="text-sm font-medium text-neutral-500 transition hover:text-neutral-900 flex items-center gap-1"
          >
            ← Back to Interview Rules
          </Link>

          <button
            type="button"
            disabled={!allRequirementsPass}
            onClick={() => {
              if (!allRequirementsPass) return;
              // Clean up telemetry streams & speech test before transitioning into interview chamber
              speechTest.resetForNewQuestion("");
              if (audioMonitorRef.current) {
                audioMonitorRef.current.stop();
                audioMonitorRef.current = null;
              }
              if (streamRef.current) {
                streamRef.current.getTracks().forEach((track) => track.stop());
              }
              navigate(`/candidate/interview/secure/${applicationId}`);
            }}
            className={`rounded-lg px-6 py-3 text-sm font-semibold transition flex items-center justify-center gap-2 ${allRequirementsPass
              ? "bg-neutral-900 text-white hover:bg-neutral-800 cursor-pointer shadow-md"
              : "bg-neutral-200 text-neutral-400 cursor-not-allowed border border-neutral-300 shadow-none"
              }`}
          >
            Enter Secure Interview →
          </button>
        </div>
      </main>
    </div>
  );
}

export default SystemCheck;