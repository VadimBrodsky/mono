const ISO_TIMESTAMP = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/;

function validateModelName(modelName) {
  if (typeof modelName !== "string" || !modelName.trim()) {
    throw new TypeError("Model name must be a non-empty string.");
  }
  if (modelName.length > 100) {
    throw new RangeError("Model name must be at most 100 characters.");
  }
}

export function validateTimestamp(timestamp, field) {
  if (
    typeof timestamp !== "string" ||
    !ISO_TIMESTAMP.test(timestamp) ||
    !Number.isFinite(Date.parse(timestamp)) ||
    new Date(timestamp).toISOString() !== timestamp
  ) {
    throw new TypeError(`${field} must be a valid ISO 8601 timestamp (YYYY-MM-DDTHH:mm:ss.sssZ).`);
  }
}

export function estimateTokens(text, isCode) {
  if (typeof text !== "string") {
    throw new TypeError("Text for the token estimate must be a string.");
  }
  if (typeof isCode !== "boolean") {
    throw new TypeError("isCode must be a boolean.");
  }

  const wordCount = text.match(/\S+/g)?.length ?? 0;
  const multiplier = isCode ? 1.3 : 1;
  const min = 0.75 * wordCount * multiplier;
  const max = 0.25 * text.length * multiplier;
  // The formulas can cross for short words; base confidence on the larger estimate.
  const upperEstimate = Math.max(min, max);
  const confidence = upperEstimate < 1000 ? "high" : upperEstimate <= 5000 ? "medium" : "low";

  return { min, max, confidence };
}

export function trackModel(modelName, content) {
  validateModelName(modelName);
  const tokenEstimate = estimateTokens(content, false);
  const createdAt = new Date().toISOString();
  validateTimestamp(createdAt, "createdAt");

  return { model: modelName, createdAt, updatedAt: createdAt, tokenEstimate };
}

export function validateMetadata(metadata) {
  if (!metadata || typeof metadata !== "object" || Array.isArray(metadata)) {
    throw new TypeError("Metadata must be an object.");
  }
  validateModelName(metadata.model);
  validateTimestamp(metadata.createdAt, "createdAt");
  validateTimestamp(metadata.updatedAt, "updatedAt");
  if (metadata.updatedAt < metadata.createdAt) {
    throw new RangeError("updatedAt must be at or after createdAt.");
  }

  const { tokenEstimate } = metadata;
  if (
    !tokenEstimate ||
    !Number.isFinite(tokenEstimate.min) || tokenEstimate.min < 0 ||
    !Number.isFinite(tokenEstimate.max) || tokenEstimate.max < 0 ||
    !["high", "medium", "low"].includes(tokenEstimate.confidence)
  ) {
    throw new TypeError("Token estimate must have non-negative numeric min and max values and a valid confidence.");
  }
}

export function updateTimestamps(metadata) {
  validateMetadata(metadata);
  const updatedAt = new Date().toISOString();
  validateTimestamp(updatedAt, "updatedAt");
  if (updatedAt < metadata.createdAt) {
    throw new RangeError("The current time is earlier than createdAt.");
  }

  return { ...metadata, updatedAt };
}
