/**
 * Prepares technical interview question text for natural text-to-speech playback.
 */
export function prepareQuestionSpeechText(questionText, { questionNumber, isProgramming = false } = {}) {
  const raw = (questionText || "").trim();
  if (!raw) return "";

  let spoken = raw
    .replace(/`/g, "")
    .replace(/@([a-zA-Z0-9_]+)/g, "$1")
    .replace(/_/g, " ")
    .replace(/\bCI\/CD\b/gi, "C I C D")
    .replace(/\bUI\/UX\b/gi, "U I U X")
    .replace(/\bAI\/ML\b/gi, "A I M L")
    .replace(/\bO\(1\)/g, "O of 1")
    .replace(/\bO\(n\s*log\s*n\)/gi, "O of n log n")
    .replace(/\bO\(n\)/gi, "O of n")
    .replace(/\s+/g, " ")
    .trim();

  if (questionNumber) {
    const prefix = isProgramming
      ? `Question ${questionNumber}, coding challenge.`
      : `Question ${questionNumber}.`;
    spoken = `${prefix} ${spoken}`;
  }

  return spoken;
}

const PREFERRED_VOICE_PATTERNS = [
  /microsoft.*online.*natural/i,
  /google us english/i,
  /google uk english/i,
  /microsoft (aria|jenny|guy|zira|david|mark|ravi|heera)/i,
  /samantha|daniel|karen|alex/i,
];

/**
 * Selects the clearest available English voice from SpeechSynthesisVoice[].
 */
export function pickPreferredVoice(voices = [], preferredLang = "en-US") {
  if (!Array.isArray(voices) || voices.length === 0) return null;

  const englishVoices = voices.filter((v) => /^en([-_]|$)/i.test(v?.lang || ""));
  const pool = englishVoices.length > 0 ? englishVoices : voices;

  for (const pattern of PREFERRED_VOICE_PATTERNS) {
    const match = pool.find((v) => pattern.test(v?.name || ""));
    if (match) return match;
  }

  const normalizedLang = (preferredLang || "en-US").toLowerCase();
  const exactLang = pool.find((v) => (v?.lang || "").toLowerCase() === normalizedLang);
  if (exactLang) return exactLang;

  return pool.find((v) => !v?.localService) || pool[0] || null;
}
