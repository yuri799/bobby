const form = document.querySelector("#generate-form");
const editor = document.querySelector("#editor");
const preview = document.querySelector("#preview");
const status = document.querySelector("#status");
const exportStatus = document.querySelector("#export-status");
const count = document.querySelector("#count");
const generateButton = document.querySelector("#generate");
const imageResults = document.querySelector("#image-results");
const imageList = document.querySelector("#image-list");
let exportsReady = {};

function words(text) {
  return (text.trim().match(/\b[\w'-]+\b/g) || []).length;
}

function updateCount() {
  count.textContent = `${words(editor.value)} words`;
}

function message(element, text, kind = "") {
  element.textContent = text;
  element.className = `status ${kind}`;
}

async function readJson(response) {
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}

editor.addEventListener("input", updateCount);

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    topic: document.querySelector("#topic").value.trim(),
    brief: document.querySelector("#brief").value.trim(),
    keyword: document.querySelector("#keyword").value.trim(),
    format: document.querySelector('input[name="format"]:checked').value,
    image_count: Number(document.querySelector("#image-count").value),
    word_count: Number(document.querySelector("#word-count").value)
  };
  generateButton.disabled = true;
  const imageText = payload.image_count ? ` and ${payload.image_count} image${payload.image_count === 1 ? "" : "s"}` : "";
  message(status, `Creating the draft${imageText}...`, "working");
  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload)
    });
    const data = await readJson(response);
    editor.value = data.article_md;
    exportsReady = data;
    updateCount();
    renderImages(data.images || []);
    message(status, `Draft ready${data.images?.length ? ` with ${data.images.length} generated images` : ""}. Shape it until it sounds right.`, "done");
  } catch (error) {
    message(status, error.message, "error");
  } finally {
    generateButton.disabled = false;
  }
});

function renderImages(images) {
  imageList.innerHTML = "";
  imageResults.hidden = !images.length;
  images.forEach((image, index) => {
    const link = document.createElement("a");
    link.className = "image-link";
    link.href = image.url;
    link.download = image.filename || `article-image-${index + 1}.png`;
    link.title = "Download image";
    const img = document.createElement("img");
    img.src = image.url;
    img.alt = image.alt || `Generated article image ${index + 1}`;
    link.appendChild(img);
    imageList.appendChild(link);
  });
}

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
    tab.classList.add("active");
    const showPreview = tab.dataset.view === "preview";
    editor.hidden = showPreview;
    preview.hidden = !showPreview;
    if (showPreview) preview.innerHTML = marked.parse(editor.value);
  });
});

document.querySelector("#prepare").addEventListener("click", async () => {
  message(exportStatus, "Preparing formats...", "working");
  try {
    const response = await fetch("/api/export", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({article_md: editor.value})
    });
    exportsReady = await readJson(response);
    document.querySelectorAll(".export-card button").forEach((button) => button.disabled = false);
    message(exportStatus, "All three formats are ready.", "done");
  } catch (error) {
    message(exportStatus, error.message, "error");
  }
});

async function copyValue(key, button) {
  await navigator.clipboard.writeText(exportsReady[key] || "");
  const original = button.textContent;
  button.textContent = "Copied";
  setTimeout(() => button.textContent = original, 1400);
}

document.querySelector("#copy-gutenberg").addEventListener("click", (event) => copyValue("gutenberg", event.currentTarget));
document.querySelector("#copy-substack").addEventListener("click", (event) => copyValue("substack", event.currentTarget));
document.querySelector("#copy-markdown").addEventListener("click", (event) => copyValue("article_md", event.currentTarget));
