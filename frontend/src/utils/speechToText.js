export const SPEECH_LANGUAGE_OPTIONS = [
  { value: "auto", label: "Auto (English)" },
  { value: "en-US", label: "English (US)" },
  { value: "en-IN", label: "English (India)" },
  { value: "en-GB", label: "English (UK)" },
  { value: "en-AU", label: "English (AU)" },
];

const TECH_TERM_REPLACEMENTS = [
  [/\bmy\s+sequel\b/gi, "MySQL"],
  [/\bpost\s*gres+(?:\s*q\s*l)?\b/gi, "PostgreSQL"],
  [/\bfast\s+api\b/gi, "FastAPI"],
  [/\bpie\s+torch\b/gi, "PyTorch"],
  [/\bnum\s+pie\b/gi, "NumPy"],
  [/\bno\s+sql\b/gi, "NoSQL"],
  [/\bjava\s+script\b/gi, "JavaScript"],
  [/\btype\s+script\b/gi, "TypeScript"],
  [/\breact\s+j\s*s\b/gi, "React.js"],
  [/\bnode\s+j\s*s\b/gi, "Node.js"],
  [/\bnext\s+j\s*s\b/gi, "Next.js"],
  [/\b(?:big\s+)?o\s+of\s+n\s+log\s+n\b/gi, "O(n log n)"],
  [/\b(?:big\s+)?o\s+of\s+1\b/gi, "O(1)"],
  [/\b(?:big\s+)?o\s+of\s+n\b/gi, "O(n)"],
  [/\bb\s+tree\b/gi, "B-Tree"],
  [/\bc\s+i\s+c\s+d\b/gi, "CI/CD"],
  [/\ba\s+p\s+i\b/gi, "API"],
  [/\bh\s+t\s+t\s+p\b/gi, "HTTP"],
  [/\bj\s+s\s+o\s+n\b/gi, "JSON"],
  [/\bs\s+q\s+l\b/gi, "SQL"],
  [/\bl\s+r\s+u\b/gi, "LRU"],
  [/\bc\s+p\s+u\b/gi, "CPU"],
  [/\bg\s+p\s+u\b/gi, "GPU"],
];

/**
 * Resolves the SpeechRecognition BCP-47 language tag.
 * Normalizes bare "en" or non-English browser locales to "en-US" for technical English interviews.
 */
export function resolveSpeechLang(preferred = "auto", navigatorLang = "") {
  if (preferred && preferred !== "auto") {
    return preferred;
  }
  const raw = (navigatorLang || "").trim();
  if (/^en-[A-Za-z]{2,}$/i.test(raw)) {
    const [lang, region] = raw.split("-");
    return `${lang.toLowerCase()}-${region.toUpperCase()}`;
  }
  return "en-US";
}

/**
 * Selects the primary non-empty transcript alternative from a SpeechRecognitionResult.
 * Prefers result[0] (the recognizer's top language-model ranked hypothesis) and falls
 * back to later alternatives only when result[0] is empty.
 */
export function pickBestAlternative(result) {
  if (!result || typeof result.length !== "number" || result.length === 0) {
    return "";
  }

  for (let i = 0; i < result.length; i++) {
    const text = (result[i]?.transcript || "").trim();
    if (text) return text;
  }

  return "";
}

/**
 * Cleans whitespace, punctuation, sentence casing, and common technical terms.
 */
export function formatTranscript(text, { capitalizeStart = true } = {}) {
  if (!text || typeof text !== "string") return "";

  let cleaned = text.replace(/\s+/g, " ").trim();
  if (!cleaned) return "";

  cleaned = cleaned.replace(/\s+([,.;:!?])/g, "$1");

  for (const [pattern, replacement] of TECH_TERM_REPLACEMENTS) {
    cleaned = cleaned.replace(pattern, replacement);
  }

  // Fix standalone lowercase pronoun "i" and contractions like "i'm", "i've".
  cleaned = cleaned.replace(/\bi\b(?='[a-z]+|\s|$|[,.!?])/g, "I");

  // Capitalize the start of the text (when starting a sentence) and letters following sentence-ending punctuation.
  if (capitalizeStart) {
    cleaned = cleaned.replace(/^([a-z])/, (_, ch) => ch.toUpperCase());
  }
  cleaned = cleaned.replace(/([.!?]\s+)([a-z])/g, (_, sep, ch) => `${sep}${ch.toUpperCase()}`);

  return cleaned;
}

/**
 * Extracts cumulative finalized and in-progress interim text from SpeechRecognitionResultList.
 */
export function extractSessionTranscript(results, options = {}) {
  if (!results || typeof results.length !== "number") {
    return { finalText: "", interimText: "" };
  }

  const finalParts = [];
  const interimParts = [];

  for (let i = 0; i < results.length; i++) {
    const res = results[i];
    const best = pickBestAlternative(res);
    if (!best) continue;

    if (res.isFinal) {
      finalParts.push(best);
    } else {
      interimParts.push(best);
    }
  }

  const finalJoined = formatTranscript(finalParts.join(" "), options);
  const interimCapitalize = !finalJoined ? Boolean(options.capitalizeStart ?? true) : /[.!?]\s*$/.test(finalJoined);

  return {
    finalText: finalJoined,
    interimText: formatTranscript(interimParts.join(" "), { capitalizeStart: interimCapitalize }),
  };
}

/**
 * Returns true when newly appended speech begins at a sentence boundary.
 */
export function shouldCapitalizeNext(baseText) {
  const trimmed = (baseText || "").trim();
  if (!trimmed) return true;
  return /[.!?]\s*$/.test(trimmed);
}

/**
 * Safely joins committed answer text with newly recognized final/interim chunks.
 */
export function joinTranscriptParts(...parts) {
  let result = "";

  for (const raw of parts) {
    const chunk = (raw || "").trim();
    if (!chunk) continue;

    if (!result) {
      result = chunk;
    } else if (/^[,.;:!?]/.test(chunk)) {
      result = `${result}${chunk}`;
    } else {
      result = `${result} ${chunk}`;
    }
  }

  return result;
}
