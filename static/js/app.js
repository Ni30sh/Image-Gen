const initializeBtn = document.getElementById("initializeBtn");
const form = document.getElementById("generationForm");
const submitBtn = form?.querySelector("button[type='submit']");
const statusPanel = document.getElementById("statusPanel");
const statusText = statusPanel?.querySelector(".status-text");
const progressBar = statusPanel?.querySelector(".progress");
const estimateText = statusPanel?.querySelector(".estimate");
const jobIdText = document.getElementById("jobIdText");
const enhancedPromptBlock = document.getElementById("enhancedPrompt");
const enhancedPre = enhancedPromptBlock?.querySelector("pre");
const resultsGrid = document.getElementById("resultsGrid");
const deviceInfoContainer = document.getElementById("deviceInfo");
const storageStatsContainer = document.getElementById("storageStats");
const recentImagesContainer = document.getElementById("recentImages");

const headers = { "Content-Type": "application/json" };

let currentJobId = null;
let pollHandle = null;
let cachedRecentImages = Array.isArray(initialRecentImages) ? [...initialRecentImages] : [];
let storageStats = initialStorageStats || null;
let currentDeviceInfo = initialDeviceInfo || null;

function updateDeviceInfo(device) {
    if (!deviceInfoContainer) return;
    if (!device) {
        deviceInfoContainer.innerHTML =
            "<p>No device info yet. Initialize the model to view hardware details.</p>";
        return;
    }
    currentDeviceInfo = device;
    const gpu = device.cuda_available
        ? `<span class="status success">GPU: ${device.cuda_device}</span>`
        : `<span class="status warning">CPU mode (slower)</span>`;
    deviceInfoContainer.innerHTML = `
        <h3>Device</h3>
        <p>Mode: <strong>${device.device.toUpperCase()}</strong></p>
        <p>${gpu}</p>
        ${device.cuda_memory ? `<p>Memory: ${device.cuda_memory}</p>` : ""}
    `;
}

function updateStorageStats(stats) {
    if (!storageStatsContainer) return;
    storageStats = stats;
    if (!stats) {
        storageStatsContainer.innerHTML = "<p>No storage stats available.</p>";
        return;
    }
    storageStatsContainer.innerHTML = `
        <h3>Storage</h3>
        <p>Total Images: <strong>${stats.total_images}</strong></p>
        <p>Total Size: <strong>${stats.total_size_mb} MB</strong></p>
    `;
}

function renderRecentImages(images = cachedRecentImages) {
    if (!recentImagesContainer) return;
    if (!images?.length) {
        recentImagesContainer.innerHTML = "<p>No recent images yet.</p>";
        return;
    }
    recentImagesContainer.innerHTML = images
        .map(
            (img) => `
        <div class="recent-item">
            <img src="${img.download_path ? `/download/${img.download_path}` : ""}" alt="${img.filename}">
            <small>${img.filename}</small>
            <small>${(img.timestamp || "").replace("T", " ").split(".")[0]}</small>
            ${
                img.download_path
                    ? `<a class="download-link" href="/download/${img.download_path}" download>Download</a>`
                    : ""
            }
        </div>
    `
        )
        .join("");
}

function setProgress(value) {
    if (!progressBar) return;
    const clamped = Math.max(0, Math.min(100, value));
    progressBar.style.width = `${clamped}%`;
}

function toggleStatusPanel(show, text = "", estimate = "") {
    if (!statusPanel) return;
    statusPanel.classList.toggle("hidden", !show);
    if (statusText) statusText.textContent = text;
    if (estimateText) estimateText.textContent = estimate;
}

function setFormDisabled(disabled) {
    if (!form) return;
    const fields = form.querySelectorAll("input, textarea, select, button");
    fields.forEach((field) => {
        field.disabled = disabled;
    });
}

function normalizeDownloadPath(url = "") {
    return url.replace(window.location.origin, "").replace(/^\/download\//, "");
}

function appendRecentImagesFromResult(images) {
    if (!images?.length) return;
    const timestamp = new Date().toISOString();
    const fresh = images.map((img) => ({
        filename: img.filename,
        timestamp,
        download_path: normalizeDownloadPath(img.download_url),
    }));
    cachedRecentImages = [...fresh, ...cachedRecentImages].slice(0, 8);
    renderRecentImages();
}

function incrementStorageStats(count) {
    if (!storageStats || !count) return;
    storageStats = {
        ...storageStats,
        total_images: (storageStats.total_images || 0) + count,
    };
    updateStorageStats(storageStats);
}

function startJob(jobId, estimatedTime) {
    currentJobId = jobId;
    if (jobIdText) {
        jobIdText.textContent = `Job ${jobId.slice(0, 8)}…`;
    }
    toggleStatusPanel(true, "Job queued...", estimatedTime ? `Estimated time: ${estimatedTime}s` : "");
    setProgress(5);
    pollHandle = setTimeout(() => pollJob(jobId), 800);
}

async function pollJob(jobId) {
    try {
        const response = await fetch(`/progress/${jobId}`);
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || "Unable to fetch progress.");

        setProgress(data.progress ?? 0);
        if (statusText) statusText.textContent = data.message || data.status;
        if (data.estimated_time && estimateText) {
            estimateText.textContent = `Estimated time: ${data.estimated_time}s`;
        }

        if (data.status === "completed") {
            await fetchJobResult(jobId);
            return;
        }
        if (data.status === "failed") {
            toggleStatusPanel(false);
            alert(data.error || "Generation failed.");
            finishJob();
            return;
        }
        pollHandle = setTimeout(() => pollJob(jobId), 1200);
    } catch (error) {
        toggleStatusPanel(false);
        alert(error.message || "Progress polling failed.");
        finishJob();
    }
}

async function fetchJobResult(jobId) {
    try {
        const response = await fetch(`/result/${jobId}`);
        const data = await response.json();

        if (response.status === 202) {
            pollHandle = setTimeout(() => fetchJobResult(jobId), 1000);
            return;
        }

        if (data.status === "completed") {
            toggleStatusPanel(false);
            enhancedPromptBlock?.classList.remove("hidden");
            if (enhancedPre) {
                enhancedPre.textContent = data.enhanced_prompt || "";
            }
            displayResults(data);
            if (data.device) {
                updateDeviceInfo(data.device);
            }
            if (typeof data.generation_time === "number" && estimateText) {
                estimateText.textContent = `Completed in ${data.generation_time.toFixed(2)}s`;
            }
            appendRecentImagesFromResult(data.images);
            incrementStorageStats(data.images?.length || 0);
            finishJob();
            return;
        }

        if (data.status === "failed") {
            toggleStatusPanel(false);
            alert(data.error || "Generation failed.");
            finishJob();
            return;
        }

        pollHandle = setTimeout(() => fetchJobResult(jobId), 1000);
    } catch (error) {
        toggleStatusPanel(false);
        alert(error.message || "Failed to fetch job result.");
        finishJob();
    }
}

function finishJob() {
    if (pollHandle) {
        clearTimeout(pollHandle);
        pollHandle = null;
    }
    currentJobId = null;
    setFormDisabled(false);
    setProgress(0);
    if (jobIdText) jobIdText.textContent = "";
}

async function initializeModel() {
    if (!initializeBtn) return;
    initializeBtn.disabled = true;
    initializeBtn.textContent = "Loading...";
    try {
        const response = await fetch("/initialize", { method: "POST" });
        const data = await response.json();
        if (data.status === "success") {
            updateDeviceInfo(data.device);
            alert("Model initialized successfully!");
        } else {
            alert(data.message || "Initialization failed.");
        }
    } catch (error) {
        alert(error.message || "Unexpected error during initialization.");
    } finally {
        initializeBtn.disabled = false;
        initializeBtn.textContent = "Initialize Model";
    }
}

function displayResults(payload) {
    if (!resultsGrid) return;
    if (!payload?.images?.length) {
        resultsGrid.classList.add("empty");
        resultsGrid.innerHTML = "<p>No images generated.</p>";
        return;
    }
    resultsGrid.classList.remove("empty");
    resultsGrid.innerHTML = payload.images
        .map(
            (img) => `
        <div class="result-card">
            <img src="${img.preview}" alt="${img.filename}">
            <p>${img.filename}</p>
            <a class="download-link" href="${img.download_url}" download>Download</a>
        </div>
    `
        )
        .join("");
}

function buildPayload(formData) {
    const payload = Object.fromEntries(formData.entries());
    payload.add_watermark = formData.get("add_watermark") !== null;
    return payload;
}

async function handleSubmit(event) {
    event.preventDefault();
    if (currentJobId) {
        alert("Please wait for the current job to finish.");
        return;
    }

    const formData = new FormData(form);
    const payload = buildPayload(formData);
    setFormDisabled(true);
    enhancedPromptBlock?.classList.add("hidden");
    toggleStatusPanel(true, "Preparing job...");
    setProgress(5);

    try {
        const response = await fetch("/generate", {
            method: "POST",
            headers,
            body: JSON.stringify(payload),
        });
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Unable to queue generation.");
        }

        if (data.status === "queued") {
            startJob(data.job_id, data.estimated_time);
            return;
        }

        // Handle synchronous success response (no job queue)
        if (data.status === "success") {
            // Hide status panel and show results immediately
            toggleStatusPanel(false);
            enhancedPromptBlock?.classList.remove("hidden");
            if (enhancedPre) {
                enhancedPre.textContent = data.enhanced_prompt || "";
            }
            displayResults(data);
            if (data.device) {
                updateDeviceInfo(data.device);
            }
            if (typeof data.generation_time === "number" && estimateText) {
                estimateText.textContent = `Completed in ${data.generation_time.toFixed(2)}s`;
            }
            appendRecentImagesFromResult(data.images);
            incrementStorageStats(data.images?.length || 0);
            finishJob();
            return;
        }

        if (data.status === "blocked") {
            toggleStatusPanel(false);
            alert(`Content filter: ${data.message}`);
            finishJob();
            return;
        }

        toggleStatusPanel(false);
        alert(data.message || "Generation failed.");
        finishJob();
    } catch (error) {
        toggleStatusPanel(false);
        alert(error.message || "Unexpected error during generation.");
        finishJob();
    }
}

if (initializeBtn) {
    initializeBtn.addEventListener("click", initializeModel);
}

if (form) {
    form.addEventListener("submit", handleSubmit);
}

updateDeviceInfo(currentDeviceInfo);
updateStorageStats(storageStats);
renderRecentImages();

