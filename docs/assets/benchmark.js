"use strict";

const element = (id) => document.getElementById(id);
const editor = element("prompt-editor");
const fields = [...editor.querySelectorAll("[data-field]")];
const source = element("prompt-source");
const original = source.defaultValue;
const permission = element("publish");
const repository = element("repository");
const finish = element("finish");
const statusLine = element("prompt-status");
const copyButton = element("copy-prompt");
const saveButton = element("download-prompt");
const preview = element("prompt-preview");

function validRepository(value) {
  return /^[a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?\/[a-z0-9_.-]{1,100}$/i.test(value)
    && !/\/\.{1,2}$|\.git$/i.test(value);
}

function renderPrompt() {
  const publish = permission.checked;
  const repo = repository.value.trim();
  repository.disabled = !publish;
  const invalid = publish && !validRepository(repo);
  repository.setAttribute("aria-invalid", String(invalid));
  copyButton.disabled = saveButton.disabled = invalid;
  const values = new Map(fields.map((input) => [input.dataset.field, input.value.trim()]));
  values.set("Finish", finish.value);
  if (publish && !invalid) {
    values.set("Repository", repo);
    values.set("Publication", "PUBLIC");
  }
  source.value = original.replace(/^- ([A-Za-z]+) = .+$/gm, (line, field) =>
    values.get(field) ? "- " + field + " = " + values.get(field) : line);
  if (invalid) {
    statusLine.textContent = "Enter the approved owner/repository or uncheck publication. The preview stays local.";
  } else {
    statusLine.textContent = publish
      ? "The prompt authorizes public posting to " + repo + ". Review before sending."
      : "Local only. No content is published from this page.";
  }
  return !invalid;
}

function resetPrompt() {
  for (const input of fields) input.value = "";
  permission.checked = false;
  repository.value = "";
  finish.value = "";
  preview.open = false;
  renderPrompt();
}

for (const input of [...fields, repository, permission, finish]) {
  input.addEventListener("input", renderPrompt);
  input.addEventListener("change", renderPrompt);
}
element("clear-prompt").addEventListener("click", resetPrompt);
copyButton.addEventListener("click", async () => {
  if (!renderPrompt()) return;
  const contents = source.value;
  try {
    await navigator.clipboard.writeText(contents);
    if (source.value === contents) statusLine.textContent = "Copied. Paste the complete prompt into Astra-6.3 Persistent.";
  } catch {
    preview.open = true;
    source.focus();
    source.select();
    statusLine.textContent = "The full prompt is selected. Use your browser’s Copy command or save the TXT.";
  }
});
saveButton.addEventListener("click", () => {
  if (!renderPrompt()) return;
  const url = URL.createObjectURL(new Blob([source.value], {type: "text/plain;charset=utf-8"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "graphics-benchmark-prompt.txt";
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
resetPrompt();
editor.hidden = false;
