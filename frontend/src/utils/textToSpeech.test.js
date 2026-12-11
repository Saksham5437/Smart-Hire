import test from "node:test";
import assert from "node:assert/strict";
import { prepareQuestionSpeechText, pickPreferredVoice } from "./textToSpeech.js";

test("prepareQuestionSpeechText cleans symbols and prefixes question number", () => {
  assert.equal(
    prepareQuestionSpeechText("Explain `CI/CD` with O(1) lookup.", { questionNumber: 1 }),
    "Question 1. Explain C I C D with O of 1 lookup."
  );
  assert.equal(
    prepareQuestionSpeechText("Write `@retry_with_backoff` for tasks.", {
      questionNumber: 6,
      isProgramming: true,
    }),
    "Question 6, coding challenge. Write retry with backoff for tasks."
  );
});

test("pickPreferredVoice selects natural English voice when available", () => {
  const voices = [
    { name: "French Voice", lang: "fr-FR", localService: true },
    { name: "Microsoft David - English (United States)", lang: "en-US", localService: true },
    { name: "Microsoft Aria Online (Natural) - English (United States)", lang: "en-US", localService: false },
  ];
  const chosen = pickPreferredVoice(voices, "en-US");
  assert.equal(chosen.name, "Microsoft Aria Online (Natural) - English (United States)");
});

test("pickPreferredVoice falls back cleanly on empty or mismatched voices", () => {
  assert.equal(pickPreferredVoice([], "en-US"), null);
  const voices = [{ name: "Custom English", lang: "en-GB", localService: true }];
  assert.equal(pickPreferredVoice(voices, "en-US").name, "Custom English");
});
