import { validateMetadata, validateTimestamp } from "./metadata.js";

export const STORAGE_KEY = "prompt-library-prompts";
export const NOTES_STORAGE_KEY = "prompt-library-notes";
const BACKUP_KEY = "prompt-library-import-backup";
const VERSION = 1;

function isRecord(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function requireText(value, field) {
  if (typeof value !== "string" || !value.trim()) {
    throw new Error(`${field} must be a non-empty string.`);
  }
}

function validateRecords(records, field, validateRecord) {
  if (!Array.isArray(records)) throw new Error(`${field} must be an array.`);

  const ids = new Set();
  records.forEach((record, index) => {
    const path = `${field}[${index}]`;
    if (!isRecord(record)) throw new Error(`${path} must be an object.`);
    requireText(record.id, `${path}.id`);
    if (ids.has(record.id)) throw new Error(`${path}.id duplicates ID "${record.id}".`);
    ids.add(record.id);
    validateRecord(record, path);
  });
  return ids;
}

function validateLibrary({ prompts, notes }) {
  const promptIds = validateRecords(prompts, "prompts", (prompt, path) => {
    requireText(prompt.title, `${path}.title`);
    requireText(prompt.content, `${path}.content`);
    if (prompt.rating !== undefined &&
        (!Number.isInteger(prompt.rating) || prompt.rating < 1 || prompt.rating > 5)) {
      throw new Error(`${path}.rating must be an integer from 1 to 5 when present.`);
    }
    if (prompt.metadata != null) {
      try {
        validateMetadata(prompt.metadata);
      } catch (error) {
        throw new Error(`${path}.metadata: ${error.message}`);
      }
    }
  });

  validateRecords(notes, "notes", (note, path) => {
    requireText(note.promptId, `${path}.promptId`);
    requireText(note.content, `${path}.content`);
    if (!promptIds.has(note.promptId)) {
      throw new Error(`${path}.promptId refers to missing prompt "${note.promptId}".`);
    }
  });
}

function calculateStatistics(prompts) {
  let ratingTotal = 0;
  let ratedCount = 0;
  const modelCounts = new Map();
  for (const { rating, metadata } of prompts) {
    if (rating !== undefined) {
      ratingTotal += rating;
      ratedCount += 1;
    }
    if (metadata) {
      const { model } = metadata;
      modelCounts.set(model, (modelCounts.get(model) ?? 0) + 1);
    }
  }

  let mostUsedModel = null;
  let highestCount = 0;
  for (const [model, count] of modelCounts) {
    if (count > highestCount || (count === highestCount && model < mostUsedModel)) {
      mostUsedModel = model;
      highestCount = count;
    }
  }

  return {
    totalPrompts: prompts.length,
    averageRating: ratedCount ? ratingTotal / ratedCount : null,
    mostUsedModel,
  };
}

function parseJson(text, label) {
  try {
    return JSON.parse(text, (key, value) => {
      if (typeof value === "number" && !Number.isFinite(value)) {
        throw new Error(`Number at "${key}" is outside the supported range.`);
      }
      return value;
    });
  } catch (error) {
    throw new Error(`${label} could not be read as JSON: ${error.message}`);
  }
}

export function readLibrarySnapshot(storage) {
  return {
    prompts: storage.getItem(STORAGE_KEY),
    notes: storage.getItem(NOTES_STORAGE_KEY),
  };
}

export function readStoredLibrary(snapshot) {
  const library = {
    prompts: parseJson(snapshot.prompts ?? "[]", "Stored prompts"),
    notes: parseJson(snapshot.notes ?? "[]", "Stored notes"),
  };
  validateLibrary(library);
  return library;
}

export function createExport(snapshot) {
  const library = readStoredLibrary(snapshot);
  return {
    version: VERSION,
    exportedAt: new Date().toISOString(),
    statistics: calculateStatistics(library.prompts),
    ...library,
  };
}

export function parseImport(text) {
  const data = parseJson(text, "Import file");
  if (!isRecord(data)) throw new Error("Import file must contain a JSON object.");
  if (!Number.isInteger(data.version)) throw new Error("Version must be an integer.");
  if (data.version !== VERSION) {
    throw new Error(`Unsupported export version ${data.version}. This app supports version ${VERSION}.`);
  }
  validateTimestamp(data.exportedAt, "exportedAt");

  const library = {
    prompts: data.prompts,
    notes: Object.hasOwn(data, "notes") ? data.notes : [],
  };
  validateLibrary(library);
  if (!isRecord(data.statistics)) throw new Error("statistics must be an object.");
  for (const [key, expected] of Object.entries(calculateStatistics(library.prompts))) {
    if (data.statistics[key] !== expected) {
      throw new Error(`statistics.${key} must match the prompts (expected ${JSON.stringify(expected)}).`);
    }
  }
  return library;
}

function sameJson(first, second) {
  if (first === second) return true;
  if (first === null || second === null || typeof first !== "object" || typeof second !== "object" ||
      Array.isArray(first) !== Array.isArray(second)) {
    return false;
  }

  const keys = Object.keys(first);
  return keys.length === Object.keys(second).length &&
    keys.every((key) => Object.hasOwn(second, key) && sameJson(first[key], second[key]));
}

export function planMerge(existing, incoming) {
  const conflicts = [];
  const records = {};
  for (const field of ["prompts", "notes"]) {
    const byId = new Map(existing[field].map((record) => [record.id, record]));
    records[field] = byId;
    for (const record of incoming[field]) {
      const current = byId.get(record.id);
      if (!current) {
        byId.set(record.id, record);
      } else if (!sameJson(current, record)) {
        conflicts.push({ field, current, incoming: record });
      }
    }
  }
  return { records, conflicts };
}

export function resolveMerge(plan, choices) {
  const records = {
    prompts: new Map(plan.records.prompts),
    notes: new Map(plan.records.notes),
  };
  plan.conflicts.forEach(({ field, current, incoming }, index) => {
    const choice = choices[index];
    if (choice !== "existing" && choice !== "incoming") {
      throw new Error(`Choose which version to keep for ${field} ID "${current.id}".`);
    }
    if (choice === "incoming") records[field].set(incoming.id, incoming);
  });
  return { prompts: [...records.prompts.values()], notes: [...records.notes.values()] };
}

export function commitImport(storage, snapshot, library) {
  validateLibrary(library);
  const current = readLibrarySnapshot(storage);
  if (snapshot.prompts !== current.prompts || snapshot.notes !== current.notes) {
    throw new Error("The stored library changed while you were reviewing the import. Close this dialog and select the file again.");
  }

  const updates = [
    { key: STORAGE_KEY, label: "prompts", before: snapshot.prompts, after: JSON.stringify(library.prompts) },
    { key: NOTES_STORAGE_KEY, label: "notes", before: snapshot.notes, after: JSON.stringify(library.notes) },
  ].filter(({ before, after }) => before !== after);
  if (updates.length === 0) return;

  try {
    storage.setItem(BACKUP_KEY, JSON.stringify({ backedUpAt: new Date().toISOString(), ...snapshot }));
  } catch (error) {
    throw new Error(`Could not back up the existing library. No library data was changed: ${error.message}`);
  }

  const written = [];
  for (const update of updates) {
    try {
      storage.setItem(update.key, update.after);
      written.push(update);
    } catch (error) {
      const rollbackErrors = [];
      for (const { key, before, label } of written.reverse()) {
        try {
          if (before === null) storage.removeItem(key);
          else storage.setItem(key, before);
        } catch (rollbackError) {
          rollbackErrors.push(`${label}: ${rollbackError.message}`);
        }
      }
      const recovery = rollbackErrors.length
        ? `Rollback could not restore ${rollbackErrors.join("; ")}. The backup remains in localStorage under "${BACKUP_KEY}".`
        : "The existing library was preserved.";
      throw new Error(`Could not save imported ${update.label}: ${error.message}. ${recovery}`);
    }
  }
}
