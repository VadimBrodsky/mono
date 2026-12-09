# Prompt Library Application

Using prompts to build the app

## 1. Standard Prompt

```
Create a prompt library application that lets users save and delete prompts.

Users should be able to:
- Enter a title and content for their prompt
- Save it to localStorage
- See all their saved prompts displayed on the page
- Delete prompts they no longer need

Make it look clean and professional with HTML, CSS, and JavaScript.
```

## 2. Zero shot prompt

```
Create a prompt library application in HTML, CSS, and JavaScript.

Create an HTML page with a form containing fields for the prompt title and content

Add a save prompt button that saves to localStorage

Display saved prompts in cards

Each prompt card should show the title, a content preview of a few words, and a delete button

Deleting should remove the prompt from localStorage and update the display

Style it with CSS to look clean and modern with a developer theme

Include all HTML structure, CSS styling, and JavaScript functionality in their own files, but that can be run immediately and includes no other features.
```

## Library export and import

Use **Export JSON** to download a timestamped copy of your prompts and notes.
Use **Import JSON** to merge a file into your library or replace the library with
the file's contents. When merging, identical records are skipped. For each
matching ID with different data, choose **Keep existing** or **Use imported**.

An empty version 1 export looks like this:

```json
{
  "version": 1,
  "exportedAt": "2026-12-09T12:00:00.000Z",
  "statistics": {
    "totalPrompts": 0,
    "averageRating": null,
    "mostUsedModel": null
  },
  "prompts": [],
  "notes": []
}
```

- Each prompt has an `id`, `title`, and `content`. When present, `rating` is an
  integer from 1 to 5 and `metadata` includes `model`, `createdAt`, `updatedAt`,
  and `tokenEstimate` (`min`, `max`, and `confidence`). Older prompts can omit
  their rating and metadata.
- Each note has an `id`, `promptId`, and `content`. IDs must be unique within each
  array, and a note must reference a prompt in the file. Imports that omit
  `notes` treat it as an empty array.
- `averageRating` counts rated prompts only. `mostUsedModel` counts prompts
  with model metadata and breaks ties by model name in lexicographic order.
  Each is `null` if there is no applicable data.

Before changing the library, import saves the raw previous prompt and note
records in local storage under `prompt-library-import-backup`. If a write fails,
import rolls back any writes it already made. If the backup cannot be saved,
the import stops before changing the library.
