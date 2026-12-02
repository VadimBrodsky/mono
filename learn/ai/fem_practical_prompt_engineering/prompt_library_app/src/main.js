const STORAGE_KEY = "prompt-library-prompts";
const form = document.querySelector("#prompt-form");
const titleInput = document.querySelector("#prompt-title");
const contentInput = document.querySelector("#prompt-content");
const promptList = document.querySelector("#prompt-list");
const promptCount = document.querySelector("#prompt-count");

function loadPrompts() {
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    return Array.isArray(stored) ? stored : [];
  } catch {
    return [];
  }
}

let prompts = loadPrompts();

function savePrompts() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(prompts));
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

  prompts.forEach((prompt) => {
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
      prompts = prompts.filter((item) => item.id !== prompt.id);
      savePrompts();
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
        prompt.rating = value;
        savePrompts();
        renderPrompts();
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
        delete prompt.rating;
        savePrompts();
        renderPrompts();
      });
      rating.append(clearRating);
    }

    card.append(top, preview, rating);
    promptList.append(card);
  });
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const title = titleInput.value.trim();
  const content = contentInput.value.trim();
  if (!title || !content) return;

  prompts.unshift({ id: crypto.randomUUID(), title, content });
  savePrompts();
  renderPrompts();
  form.reset();
  titleInput.focus();
});

renderPrompts();
