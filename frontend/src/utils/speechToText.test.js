import test from "node:test";
import assert from "node:assert/strict";
import {
  resolveSpeechLang,
  pickBestAlternative,
  formatTranscript,
  extractSessionTranscript,
  joinTranscriptParts,
  shouldCapitalizeNext,
} from "./speechToText.js";

test("resolveSpeechLang normalizes bare and non-English locales", () => {
  assert.equal(resolveSpeechLang("auto", "en-IN"), "en-IN");
  assert.equal(resolveSpeechLang("auto", "en-gb"), "en-GB");
  assert.equal(resolveSpeechLang("auto", "en"), "en-US");
  assert.equal(resolveSpeechLang("auto", "fr-FR"), "en-US");
  assert.equal(resolveSpeechLang("en-GB", "en-US"), "en-GB");
});

test("pickBestAlternative prefers primary non-empty ranked hypothesis", () => {
  const result = [
    { transcript: "   ", confidence: 0.9 },
    { transcript: "garbage collection", confidence: 0.92 },
    { transcript: "garbage collector", confidence: 0.94 },
  ];
  assert.equal(pickBestAlternative(result), "garbage collection");

  const primaryFirst = [
    { transcript: "live interim phrase", confidence: 0 },
    { transcript: "other", confidence: 0.9 },
  ];
  assert.equal(pickBestAlternative(primaryFirst), "live interim phrase");
});

test("formatTranscript normalizes spacing, punctuation, casing, and tech terms", () => {
  assert.equal(
    formatTranscript("  i use fast api with post gres and my sequel , achieving big o of 1 lookup . next i scale horizontally "),
    "I use FastAPI with PostgreSQL and MySQL, achieving O(1) lookup. Next I scale horizontally"
  );
  assert.equal(
    formatTranscript("we use pie torch and b tree indexes", { capitalizeStart: false }),
    "we use PyTorch and B-Tree indexes"
  );
});

test("extractSessionTranscript separates final and interim results without dropping words", () => {
  const mkRes = (text, isFinal, confidence = 0.9) => {
    const arr = [{ transcript: text, confidence }];
    arr.isFinal = isFinal;
    return arr;
  };

  const results = [
    mkRes("garbage collection reclaims memory.", true),
    mkRes("we use l r u cache", false, 0),
  ];

  const extracted = extractSessionTranscript(results, { capitalizeStart: true });
  assert.equal(extracted.finalText, "Garbage collection reclaims memory.");
  assert.equal(extracted.interimText, "We use LRU cache");
});

test("joinTranscriptParts joins base, final, and interim segments cleanly", () => {
  assert.equal(
    joinTranscriptParts("Memory leaks happen", "when references stay alive", "in closures"),
    "Memory leaks happen when references stay alive in closures"
  );
  assert.equal(joinTranscriptParts("First sentence", ".", "Second"), "First sentence. Second");
  assert.equal(joinTranscriptParts("", "Only interim"), "Only interim");
});

test("shouldCapitalizeNext detects sentence boundaries accurately", () => {
  assert.equal(shouldCapitalizeNext(""), true);
  assert.equal(shouldCapitalizeNext("First sentence."), true);
  assert.equal(shouldCapitalizeNext("Middle of a sentence"), false);
});
