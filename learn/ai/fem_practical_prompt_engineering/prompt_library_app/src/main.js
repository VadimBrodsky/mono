import { estimateTokens, trackModel, updateTimestamps } from "./metadata.js";
import { NOTES_STORAGE_KEY, STORAGE_KEY } from "./library-transfer.js";
import { setupTransferControls } from "./transfer-controls.js";

const form = document.querySelector("#prompt-form");
const titleInput = document.querySelector("#prompt-title");
const contentInput = document.querySelector("#prompt-content");
const promptList = document.querySelector("#prompt-list");
const promptCount = document.querySelector("#prompt-count");
const promptError = document.querySelector("#prompt-error");
const libraryError = document.querySelector("#library-error");
const metadataTemplate = document.querySelector("#add-metadata-template");
const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "medium" });
const tokenFormat = new Intl.NumberFormat(undefined, { maximumFractionDigits: 3 });

function loadPrompts() {
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    return Array.isArray(stored) ? stored : [];
  } catch {
    return [];
  }
}

let prompts = loadPrompts();

function loadNotes() {
  try {
    const stored = JSON.parse(localStorage.getItem(NOTES_STORAGE_KEY) || "[]");
    return Array.isArray(stored)
      ? stored.filter((note) =>
        note &&
        typeof note.id === "string" &&
        typeof note.promptId === "string" &&
        typeof note.content === "string"
      )
      : [];
  } catch {
    return [];
  }
}

let notes = loadNotes();

function savePrompts(nextPrompts) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(nextPrompts));
  prompts = nextPrompts;
}

function saveNotes() {
  localStorage.setItem(NOTES_STORAGE_KEY, JSON.stringify(notes));
}

function createPromptMetadata(metadataForm, content) {
  const metadata = trackModel(metadataForm.elements.model.value, content);
  if (metadataForm.elements.isCode.checked) {
    metadata.tokenEstimate = estimateTokens(content, true);
  }
  return metadata;
}

function savePromptChange(prompt, errorOutput, applyChange) {
  errorOutput.textContent = "";
  try {
    const updatedPrompt = { ...prompt };
    applyChange(updatedPrompt);
    if (prompt.metadata) updatedPrompt.metadata = updateTimestamps(updatedPrompt.metadata);
    savePrompts(prompts.map((item) => item === prompt ? updatedPrompt : item));
  } catch (error) {
    errorOutput.textContent = `Could not save prompt: ${error.message}`;
    return;
  }
  renderPrompts();
}

function renderMetadata(prompt) {
  if (!prompt.metadata) {
    const addForm = metadataTemplate.content.firstElementChild.cloneNode(true);
    const errorOutput = addForm.querySelector(".form-error");
    addForm.addEventListener("submit", (event) => {
      event.preventDefault();
      savePromptChange(prompt, errorOutput, (updatedPrompt) => {
        updatedPrompt.metadata = createPromptMetadata(addForm, prompt.content);
      });
    });
    return addForm;
  }

  const { model, createdAt, updatedAt, tokenEstimate } = prompt.metadata;
  const details = document.createElement("dl");
  details.className = "prompt-metadata";
  const modelName = document.createElement("span");
  modelName.textContent = model;
  const created = document.createElement("time");
  created.dateTime = createdAt;
  created.textContent = dateFormat.format(new Date(createdAt));
  const updated = document.createElement("time");
  updated.dateTime = updatedAt;
  updated.textContent = dateFormat.format(new Date(updatedAt));
  const tokens = document.createElement("span");
  tokens.className = `token-confidence token-confidence-${tokenEstimate.confidence}`;
  const low = tokenFormat.format(Math.min(tokenEstimate.min, tokenEstimate.max));
  const high = tokenFormat.format(Math.max(tokenEstimate.min, tokenEstimate.max));
  const range = low === high ? low : `${low}–${high}`;
  tokens.textContent = `${range} (${tokenEstimate.confidence} confidence)`;

  for (const [label, value] of [
    ["Model", modelName],
    ["Created", created],
    ["Updated", updated],
    ["Estimated tokens", tokens],
  ]) {
    const term = document.createElement("dt");
    term.textContent = label;
    const description = document.createElement("dd");
    description.append(value);
    details.append(term, description);
  }
  return details;
}

function renderPrompts() {
  promptCount.textContent = prompts.length;
  promptList.replaceChildren();

  if (prompts.length === 0) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.innerHTML = '<div><span class="empty-icon">{ }</span><strong>Your library is empty</strong><p>Save a prompt to see it here.</p></div>';
    promptList.append(empty);
    return;
  }

  const sortedPrompts = [...prompts].sort((first, second) => {
    const firstCreated = first.metadata?.createdAt ?? "";
    const secondCreated = second.metadata?.createdAt ?? "";
    return secondCreated.localeCompare(firstCreated);
  });

  sortedPrompts.forEach((prompt) => {
    const card = document.createElement("article");
    card.className = "prompt-card";

    const top = document.createElement("div");
    top.className = "card-top";
    const title = document.createElement("h3");
    title.textContent = prompt.title;
    const remove = document.createElement("button");
    remove.className = "delete-button";
    remove.type = "button";
    remove.textContent = "Delete";
    remove.setAttribute("aria-label", `Delete ${prompt.title}`);
    remove.addEventListener("click", () => {
      savePrompts(prompts.filter((item) => item.id !== prompt.id));
      notes = notes.filter((note) => note.promptId !== prompt.id);
      saveNotes();
      renderPrompts();
    });
    top.append(title, remove);

    const preview = document.createElement("p");
    preview.className = "preview";
    preview.textContent = prompt.content.trim().split(/\s+/).slice(0, 18).join(" ");

    const rating = document.createElement("div");
    rating.className = "prompt-rating";
    rating.setAttribute("role", "group");
    rating.setAttribute("aria-label", `Rate ${prompt.title}`);

    const currentRating = Number.isInteger(prompt.rating) && prompt.rating >= 1 && prompt.rating <= 5
      ? prompt.rating
      : 0;
    for (let value = 1; value <= 5; value += 1) {
      const star = document.createElement("button");
      star.className = "rating-star";
      star.type = "button";
      star.textContent = value <= currentRating ? "★" : "☆";
      star.setAttribute("aria-label", `Rate ${value} out of 5 stars`);
      star.setAttribute("aria-pressed", String(value === currentRating));
      star.addEventListener("click", () => {
        savePromptChange(prompt, libraryError, (updatedPrompt) => {
          updatedPrompt.rating = value;
        });
      });
      rating.append(star);
    }

    if (currentRating > 0) {
      const clearRating = document.createElement("button");
      clearRating.className = "clear-rating";
      clearRating.type = "button";
      clearRating.textContent = "Clear";
      clearRating.setAttribute("aria-label", `Clear rating for ${prompt.title}`);
      clearRating.addEventListener("click", () => {
        savePromptChange(prompt, libraryError, (updatedPrompt) => {
          delete updatedPrompt.rating;
        });
      });
      rating.append(clearRating);
    }

    const notesSection = document.createElement("section");
    notesSection.className = "notes-section";
    notesSection.setAttribute("aria-label", `Notes for ${prompt.title}`);
    const notesHeading = document.createElement("h4");
    notesHeading.textContent = "Notes";
    notesSection.append(notesHeading);

    const promptNotes = notes.filter((note) => note.promptId === prompt.id);
    if (promptNotes.length === 0) {
      const emptyNotes = document.createElement("p");
      emptyNotes.className = "notes-empty";
      emptyNotes.textContent = "No notes yet.";
      notesSection.append(emptyNotes);
    }

    promptNotes.forEach((note) => {
      const noteItem = document.createElement("div");
      noteItem.className = "note-item";
      if (note.id === editingNoteId) {
        const editForm = document.createElement("form");
        editForm.className = "note-form";
        const editInput = document.createElement("textarea");
        editInput.rows = 3;
        editInput.value = note.content;
        editInput.setAttribute("aria-label", `Edit note for ${prompt.title}`);
        editInput.required = true;
        const actions = document.createElement("div");
        actions.className = "note-actions";
        const saveEdit = document.createElement("button");
        saveEdit.className = "note-action note-save";
        saveEdit.type = "submit";
        saveEdit.textContent = "Save";
        const cancelEdit = document.createElement("button");
        cancelEdit.className = "note-action";
        cancelEdit.type = "button";
        cancelEdit.textContent = "Cancel";
        cancelEdit.addEventListener("click", () => {
          editingNoteId = null;
          renderPrompts();
        });
        actions.append(saveEdit, cancelEdit);
        editForm.append(editInput, actions);
        editForm.addEventListener("submit", (event) => {
          event.preventDefault();
          const content = editInput.value.trim();
          if (!content) return;
          note.content = content;
          editingNoteId = null;
          saveNotes();
          renderPrompts();
        });
        noteItem.append(editForm);
      } else {
        const noteText = document.createElement("p");
        noteText.className = "note-content";
        noteText.textContent = note.content;
        const actions = document.createElement("div");
        actions.className = "note-actions";
        const edit = document.createElement("button");
        edit.className = "note-action";
        edit.type = "button";
        edit.textContent = "Edit";
        edit.setAttribute("aria-label", `Edit note for ${prompt.title}`);
        edit.addEventListener("click", () => {
          editingNoteId = note.id;
          renderPrompts();
        });
        const deleteNote = document.createElement("button");
        deleteNote.className = "note-action note-delete";
        deleteNote.type = "button";
        deleteNote.textContent = "Delete";
        deleteNote.setAttribute("aria-label", `Delete note for ${prompt.title}`);
        deleteNote.addEventListener("click", () => {
          notes = notes.filter((item) => item.id !== note.id);
          saveNotes();
          renderPrompts();
        });
        actions.append(edit, deleteNote);
        noteItem.append(noteText, actions);
      }
      notesSection.append(noteItem);
    });

    const addForm = document.createElement("form");
    addForm.className = "note-form add-note-form";
    const noteInput = document.createElement("textarea");
    noteInput.rows = 2;
    noteInput.placeholder = "Write a note...";
    noteInput.setAttribute("aria-label", `New note for ${prompt.title}`);
    noteInput.required = true;
    const addNote = document.createElement("button");
    addNote.className = "note-action note-save";
    addNote.type = "submit";
    addNote.textContent = "Add note";
    addForm.append(noteInput, addNote);
    addForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const content = noteInput.value.trim();
      if (!content) return;
      notes.push({ id: crypto.randomUUID(), promptId: prompt.id, content });
      saveNotes();
      renderPrompts();
    });
    notesSection.append(addForm);

    card.append(top, preview, renderMetadata(prompt), rating, notesSection);
    promptList.append(card);
  });
}

let editingNoteId = null;

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const title = titleInput.value.trim();
  const content = contentInput.value;

  promptError.textContent = "";
  try {
    if (!title || !content.trim()) throw new Error("Enter a prompt title and content.");
    const metadata = createPromptMetadata(form, content);
    savePrompts([{ id: crypto.randomUUID(), title, content, metadata }, ...prompts]);
  } catch (error) {
    promptError.textContent = `Could not save prompt: ${error.message}`;
    return;
  }

  renderPrompts();
  form.reset();
  titleInput.focus();
});

setupTransferControls((library) => {
  prompts = library.prompts;
  notes = library.notes;
  editingNoteId = null;
  renderPrompts();
});

renderPrompts();
