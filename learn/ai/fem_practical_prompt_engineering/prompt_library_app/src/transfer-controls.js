import {
  commitImport,
  createExport,
  parseImport,
  planMerge,
  readLibrarySnapshot,
  readStoredLibrary,
  resolveMerge,
} from "./library-transfer.js";

function downloadExport(data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `prompt-library-${data.exportedAt.replace(/[:.]/g, "-")}.json`;
  document.body.append(link);
  try {
    link.click();
  } finally {
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}

export function setupTransferControls(onImport) {
  const exportButton = document.querySelector("#export-library");
  const importButton = document.querySelector("#import-library");
  const fileInput = document.querySelector("#import-file");
  const status = document.querySelector("#transfer-status");
  const libraryError = document.querySelector("#library-error");
  const dialog = document.querySelector("#import-dialog");
  const form = document.querySelector("#import-form");
  const summary = document.querySelector("#import-summary");
  const mode = document.querySelector("#import-mode");
  const replaceWarning = document.querySelector("#replace-warning");
  const conflicts = document.querySelector("#import-conflicts");
  const conflictList = document.querySelector("#conflict-list");
  const conflictTemplate = document.querySelector("#import-conflict-template");
  const importError = document.querySelector("#import-error");
  const cancelButton = document.querySelector("#cancel-import");
  const applyButton = document.querySelector("#apply-import");
  let pendingImport = null;

  function updateImportMode() {
    const replacing = mode.value === "replace";
    conflicts.hidden = replacing || conflictList.childElementCount === 0;
    conflicts.disabled = conflicts.hidden;
    replaceWarning.hidden = !replacing;
    importError.textContent = replacing ? "" : pendingImport.mergeError;
    applyButton.disabled = !replacing && !pendingImport.mergePlan;
    applyButton.textContent = replacing ? "Replace library" : "Merge library";
  }

  exportButton.addEventListener("click", () => {
    libraryError.textContent = "";
    status.textContent = "";
    try {
      const data = createExport(readLibrarySnapshot(localStorage));
      downloadExport(data);
      status.textContent = `Export prepared: ${data.prompts.length} prompts and ${data.notes.length} notes.`;
    } catch (error) {
      libraryError.textContent = `Could not export library: ${error.message}`;
    }
  });

  importButton.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", async () => {
    const file = fileInput.files[0];
    fileInput.value = "";
    if (!file) return;

    importButton.disabled = true;
    libraryError.textContent = "";
    status.textContent = "";
    try {
      const incoming = parseImport(await file.text());
      const snapshot = readLibrarySnapshot(localStorage);
      let mergePlan;
      let mergeError = "";
      try {
        mergePlan = planMerge(readStoredLibrary(snapshot), incoming);
      } catch (error) {
        mergeError = `Could not prepare a merge with the stored library: ${error.message} You can choose Replace to recover from the file.`;
      }

      pendingImport = { incoming, snapshot, mergePlan, mergeError };
      conflictList.replaceChildren();
      for (const conflict of mergePlan?.conflicts ?? []) {
        const row = conflictTemplate.content.cloneNode(true);
        const { current, incoming, field } = conflict;
        const label = field === "prompts"
          ? `Prompt: ${current.title} / ${incoming.title} (ID: ${current.id})`
          : `Note ID: ${current.id}`;
        row.querySelector(".conflict-label").textContent = label;
        row.querySelector(".conflict-existing").textContent = JSON.stringify(current, null, 2);
        row.querySelector(".conflict-incoming").textContent = JSON.stringify(incoming, null, 2);
        conflictList.append(row);
      }

      summary.textContent = `${file.name} contains ${incoming.prompts.length} prompts and ${incoming.notes.length} notes.`;
      mode.value = "merge";
      updateImportMode();
      dialog.showModal();
    } catch (error) {
      pendingImport = null;
      libraryError.textContent = `Could not import "${file.name}": ${error.message}`;
    } finally {
      importButton.disabled = false;
    }
  });

  mode.addEventListener("change", updateImportMode);
  cancelButton.addEventListener("click", () => dialog.close());
  dialog.addEventListener("close", () => {
    if (dialog.open) return;
    pendingImport = null;
    conflictList.replaceChildren();
    importButton.focus();
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const { incoming, snapshot, mergePlan } = pendingImport;
    const replacing = mode.value === "replace";
    let library;
    try {
      library = replacing
        ? incoming
        : resolveMerge(mergePlan, [...conflictList.querySelectorAll("select")].map((select) => select.value));
      commitImport(localStorage, snapshot, library);
    } catch (error) {
      importError.textContent = `Import failed: ${error.message}`;
      return;
    }

    dialog.close();
    onImport(library);
    status.textContent = `${replacing ? "Library replaced" : "Library merged"}: ${library.prompts.length} prompts and ${library.notes.length} notes in your library.`;
  });
}
