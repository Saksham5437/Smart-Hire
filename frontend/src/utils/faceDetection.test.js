import test from "node:test";
import assert from "node:assert/strict";
import {
  filterAndDeduplicateFaces,
  extractBlazeFaceBoxes,
  createFaceCountStabilizer,
  detectFacesFallback2D,
} from "./faceDetection.js";

test("filterAndDeduplicateFaces merges overlapping boxes and drops tiny/low-score noise", () => {
  const detections = [
    { x: 200, y: 100, width: 180, height: 220, score: 0.94 }, // Primary real face
    { x: 215, y: 115, width: 140, height: 180, score: 0.78 }, // Contained duplicate
    { x: 50, y: 50, width: 18, height: 22, score: 0.9 },     // Too tiny (<7% width)
    { x: 450, y: 120, width: 120, height: 150, score: 0.42 }, // Low confidence
  ];

  const kept = filterAndDeduplicateFaces(detections, 640, 480);
  assert.equal(kept.length, 1);
  assert.equal(kept[0].x, 200);
});

test("filterAndDeduplicateFaces preserves two genuinely distinct faces", () => {
  const detections = [
    { x: 80, y: 100, width: 150, height: 190, score: 0.95 },
    { x: 380, y: 110, width: 145, height: 185, score: 0.91 },
  ];

  const kept = filterAndDeduplicateFaces(detections, 640, 480);
  assert.equal(kept.length, 2);
});

test("extractBlazeFaceBoxes enforces high confidence and deduplication", () => {
  const result = {
    detections: [
      { boundingBox: { originX: 180, originY: 90, width: 180, height: 200 }, categories: [{ score: 0.93 }] },
      { boundingBox: { originX: 460, originY: 120, width: 110, height: 130 }, categories: [{ score: 0.63 }] },
    ],
  };

  const kept = extractBlazeFaceBoxes(result, 640, 480);
  assert.equal(kept.length, 1);
  assert.equal(kept[0].score, 0.93);
});

test("createFaceCountStabilizer ignores transient 1-2 frame multi-face glitches", () => {
  const stabilizer = createFaceCountStabilizer();

  // Lock onto 1 face
  assert.equal(stabilizer.update(1), 0);
  assert.equal(stabilizer.update(1), 1);

  // Brief 2-frame glitch reporting 2 faces must stay at 1
  assert.equal(stabilizer.update(2), 1);
  assert.equal(stabilizer.update(2), 1);

  // Returns to 1 cleanly
  assert.equal(stabilizer.update(1), 1);

  // Sustained 3+ frames with 2 faces genuinely switches to 2
  assert.equal(stabilizer.update(2), 1);
  assert.equal(stabilizer.update(2), 1);
  assert.equal(stabilizer.update(2), 2);

  // Recovers back to 1 after 2 frames of 1 face
  assert.equal(stabilizer.update(1), 2);
  assert.equal(stabilizer.update(1), 1);
});

test("detectFacesFallback2D bridges narrow shadow gap on a single face and separates two faces", () => {
  const w = 160;
  const h = 120;
  const makeFrame = (rects) => {
    const buf = new Uint8ClampedArray(w * h * 4);
    for (const [rx, ry, rw, rh] of rects) {
      for (let y = ry; y < ry + rh; y++) {
        for (let x = rx; x < rx + rw; x++) {
          const i = (y * w + x) * 4;
          buf[i] = 210;
          buf[i + 1] = 155;
          buf[i + 2] = 125;
          buf[i + 3] = 255;
        }
      }
    }
    return buf;
  };

  // Single face split by a 2px vertical glasses/shadow gap -> should stay 1 face
  const singleWithShadowGap = makeFrame([
    [55, 25, 22, 55],
    [79, 25, 22, 55],
  ]);
  const singleBoxes = detectFacesFallback2D(singleWithShadowGap, w, h, 640, 480);
  assert.equal(singleBoxes.length, 1);

  // Two separated faces -> should detect 2 faces
  const twoFaces = makeFrame([
    [15, 25, 32, 55],
    [110, 25, 32, 55],
  ]);
  const twoBoxes = detectFacesFallback2D(twoFaces, w, h, 640, 480);
  assert.equal(twoBoxes.length, 2);
});
