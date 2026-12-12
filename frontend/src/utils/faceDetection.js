/**
 * Computes Intersection over Union and overlap containment ratio for two bounding boxes.
 */
function boxOverlapMetrics(a, b) {
  const ax2 = a.x + a.width;
  const ay2 = a.y + a.height;
  const bx2 = b.x + b.width;
  const by2 = b.y + b.height;

  const ix1 = Math.max(a.x, b.x);
  const iy1 = Math.max(a.y, b.y);
  const ix2 = Math.min(ax2, bx2);
  const iy2 = Math.min(ay2, by2);

  const iw = Math.max(0, ix2 - ix1);
  const ih = Math.max(0, iy2 - iy1);
  const intersection = iw * ih;

  const areaA = Math.max(1, a.width * a.height);
  const areaB = Math.max(1, b.width * b.height);
  const union = areaA + areaB - intersection;

  return {
    iou: union > 0 ? intersection / union : 0,
    containment: intersection / Math.min(areaA, areaB),
  };
}

/**
 * Filters noisy/background artifacts and merges or suppresses duplicate detections
 * belonging to the same physical face.
 */
export function filterAndDeduplicateFaces(detections, frameWidth, frameHeight, options = {}) {
  const {
    minScore = 0.6,
    minWidthRatio = 0.07,
    minHeightRatio = 0.08,
    minAspect = 0.45,
    maxAspect = 1.85,
  } = options;

  if (!Array.isArray(detections) || detections.length === 0 || !frameWidth || !frameHeight) {
    return [];
  }

  const valid = detections
    .filter((d) => {
      if (!d || d.width <= 0 || d.height <= 0) return false;
      if (typeof d.score === "number" && d.score < minScore) return false;
      if (d.width < frameWidth * minWidthRatio) return false;
      if (d.height < frameHeight * minHeightRatio) return false;
      const aspect = d.width / d.height;
      if (aspect < minAspect || aspect > maxAspect) return false;
      return true;
    })
    .map((d) => ({
      x: d.x,
      y: d.y,
      width: d.width,
      height: d.height,
      score: typeof d.score === "number" ? d.score : 0.75,
    }))
    .sort((a, b) => b.score * b.width * b.height - a.score * a.width * a.height);

  const kept = [];

  for (const candidate of valid) {
    const cx = candidate.x + candidate.width / 2;
    const cy = candidate.y + candidate.height / 2;

    const isDuplicate = kept.some((existing) => {
      const { iou, containment } = boxOverlapMetrics(candidate, existing);
      if (iou >= 0.25 || containment >= 0.45) return true;

      const ex = existing.x + existing.width / 2;
      const ey = existing.y + existing.height / 2;
      const dx = Math.abs(cx - ex);
      const dy = Math.abs(cy - ey);
      const closeX = dx < 0.55 * Math.max(candidate.width, existing.width);
      const closeY = dy < 0.55 * Math.max(candidate.height, existing.height);
      return closeX && closeY;
    });

    if (!isDuplicate) {
      kept.push(candidate);
    }
  }

  return kept;
}

/**
 * Temporal hysteresis stabilizer preventing single-frame false splits (1 -> 2) or drops (1 -> 0).
 */
export function createFaceCountStabilizer({
  windowSize = 6,
  multiFaceFramesRequired = 3,
  zeroFaceFramesRequired = 4,
  lockOnFramesRequired = 2,
} = {}) {
  const history = [];
  let stableCount = 0;

  return {
    update(rawCount) {
      const normalized = Math.max(0, Math.round(rawCount || 0));
      history.push(normalized);
      if (history.length > windowSize) {
        history.shift();
      }

      if (stableCount === 0) {
        const recent = history.slice(-lockOnFramesRequired);
        if (recent.length >= lockOnFramesRequired && recent.every((c) => c === 1)) {
          stableCount = 1;
        } else if (recent.length >= multiFaceFramesRequired && recent.every((c) => c > 1)) {
          stableCount = recent[recent.length - 1];
        }
        return stableCount;
      }

      if (stableCount === 1) {
        // Require sustained multi-face consensus before flagging multiple faces
        const multiCount = history.filter((c) => c > 1).length;
        const recentMulti = history.slice(-multiFaceFramesRequired);
        if (
          recentMulti.length >= multiFaceFramesRequired &&
          recentMulti.every((c) => c > 1) &&
          multiCount >= multiFaceFramesRequired
        ) {
          stableCount = Math.max(...recentMulti);
          return stableCount;
        }

        // Require sustained absence before dropping from 1 to 0
        const zeroCount = history.slice(-zeroFaceFramesRequired).filter((c) => c === 0).length;
        if (
          history.length >= zeroFaceFramesRequired &&
          zeroCount >= zeroFaceFramesRequired
        ) {
          stableCount = 0;
        }
        return stableCount;
      }

      // Recover cleanly from >1 back to 1 or 0
      const recentOne = history.slice(-lockOnFramesRequired);
      if (recentOne.length >= lockOnFramesRequired && recentOne.every((c) => c === 1)) {
        stableCount = 1;
        return stableCount;
      }
      const recentZero = history.slice(-zeroFaceFramesRequired);
      if (recentZero.length >= zeroFaceFramesRequired && recentZero.every((c) => c === 0)) {
        stableCount = 0;
        return stableCount;
      }

      return stableCount;
    },
    reset() {
      history.length = 0;
      stableCount = 0;
    },
    getStableCount() {
      return stableCount;
    },
  };
}

/**
 * 2D connected-component skin-blob face detector fallback with morphological bridge closing.
 * Bridges narrow shadows/glasses gaps so one face does not split into two peaks.
 */
export function detectFacesFallback2D(rgbaData, w, h, targetWidth, targetHeight) {
  if (!rgbaData || w <= 0 || h <= 0) return [];

  const rawSkin = new Uint8Array(w * h);
  let totalSkin = 0;

  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const idx = (y * w + x) * 4;
      const r = rgbaData[idx];
      const g = rgbaData[idx + 1];
      const b = rgbaData[idx + 2];

      const yVal = 0.299 * r + 0.587 * g + 0.114 * b;
      const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b;
      const cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;

      const isSkin =
        r > 55 &&
        g > 35 &&
        b > 18 &&
        r > g &&
        r > b &&
        Math.abs(r - g) >= 12 &&
        cb >= 75 &&
        cb <= 132 &&
        cr >= 132 &&
        cr <= 178 &&
        yVal > 40 &&
        yVal < 245;

      if (isSkin) {
        rawSkin[y * w + x] = 1;
        totalSkin++;
      }
    }
  }

  if (totalSkin < w * h * 0.03) return [];

  // Morphological dilation (radius 2) to bridge glasses frames, eyebrows, and shadows
  const closed = new Uint8Array(w * h);
  const radius = 2;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (rawSkin[y * w + x]) {
        closed[y * w + x] = 1;
        continue;
      }
      let neighbors = 0;
      for (let dy = -radius; dy <= radius && neighbors < 3; dy++) {
        const ny = y + dy;
        if (ny < 0 || ny >= h) continue;
        for (let dx = -radius; dx <= radius; dx++) {
          const nx = x + dx;
          if (nx < 0 || nx >= w) continue;
          if (rawSkin[ny * w + nx]) neighbors++;
        }
      }
      if (neighbors >= 3) {
        closed[y * w + x] = 1;
      }
    }
  }

  // BFS 8-connected components
  const visited = new Uint8Array(w * h);
  const queue = new Int32Array(w * h);
  const rawBoxes = [];
  const minBlobPixels = w * h * 0.02;

  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const startIdx = y * w + x;
      if (!closed[startIdx] || visited[startIdx]) continue;

      let head = 0;
      let tail = 0;
      queue[tail++] = startIdx;
      visited[startIdx] = 1;

      let minX = x;
      let maxX = x;
      let minY = y;
      let maxY = y;
      let pixelCount = 0;

      while (head < tail) {
        const curr = queue[head++];
        const cx = curr % w;
        const cy = (curr - cx) / w;
        pixelCount++;

        if (cx < minX) minX = cx;
        if (cx > maxX) maxX = cx;
        if (cy < minY) minY = cy;
        if (cy > maxY) maxY = cy;

        for (let dy = -1; dy <= 1; dy++) {
          const ny = cy + dy;
          if (ny < 0 || ny >= h) continue;
          for (let dx = -1; dx <= 1; dx++) {
            const nx = cx + dx;
            if (nx < 0 || nx >= w) continue;
            const nIdx = ny * w + nx;
            if (closed[nIdx] && !visited[nIdx]) {
              visited[nIdx] = 1;
              queue[tail++] = nIdx;
            }
          }
        }
      }

      if (pixelCount >= minBlobPixels) {
        const boxW = maxX - minX + 1;
        const boxH = maxY - minY + 1;
        const fillRatio = pixelCount / Math.max(1, boxW * boxH);
        if (fillRatio >= 0.35) {
          rawBoxes.push({
            x: (minX / w) * targetWidth,
            y: (minY / h) * targetHeight,
            width: (boxW / w) * targetWidth,
            height: (boxH / h) * targetHeight,
            score: Math.min(0.95, 0.55 + fillRatio * 0.4),
          });
        }
      }
    }
  }

  return filterAndDeduplicateFaces(rawBoxes, targetWidth, targetHeight);
}

/**
 * Converts MediaPipe BlazeFace DetectionResult entries into normalized box objects.
 */
export function extractBlazeFaceBoxes(result, frameWidth, frameHeight) {
  const raw = (result?.detections || [])
    .filter((d) => d?.boundingBox)
    .map((d) => ({
      x: d.boundingBox.originX,
      y: d.boundingBox.originY,
      width: d.boundingBox.width,
      height: d.boundingBox.height,
      score: typeof d.categories?.[0]?.score === "number" ? d.categories[0].score : 0.85,
    }));

  return filterAndDeduplicateFaces(raw, frameWidth, frameHeight, { minScore: 0.7 });
}

/**
 * Loads the local MediaPipe BlazeFace neural network model for high-accuracy webcam face detection.
 */
export async function createBlazeFaceDetector() {
  const { FilesetResolver, FaceDetector } = await import("@mediapipe/tasks-vision");
  const vision = await FilesetResolver.forVisionTasks("/mediapipe/wasm");

  const baseOptions = {
    modelAssetPath: "/mediapipe/blaze_face_short_range.tflite",
  };

  try {
    return await FaceDetector.createFromOptions(vision, {
      baseOptions: { ...baseOptions, delegate: "GPU" },
      runningMode: "VIDEO",
      minDetectionConfidence: 0.7,
      minSuppressionThreshold: 0.3,
    });
  } catch {
    return await FaceDetector.createFromOptions(vision, {
      baseOptions: { ...baseOptions, delegate: "CPU" },
      runningMode: "VIDEO",
      minDetectionConfidence: 0.7,
      minSuppressionThreshold: 0.3,
    });
  }
}
