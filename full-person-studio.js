(() => {
  "use strict";
  const mount = () => {
    if (document.getElementById("fullPersonLab")) return;
    const workspace = document.querySelector(".workspace-grid");
    if (!workspace) return;
    const section = document.createElement("section");
    section.id = "fullPersonLab";
    section.className = "full-person-lab";
    section.setAttribute("aria-labelledby", "fullPersonTitle");
    section.innerHTML = `
      <div class="full-person-head">
        <div><p class="eyebrow">NEXT-GENERATION IDENTITY STUDIO</p>
          <h2 id="fullPersonTitle">Full-person replacement</h2>
          <p>Designed for a consenting person's complete visible appearance—not just a face overlay. This panel checks the actual backend capability and will never claim a transformation is active when no full-body model is installed.</p>
        </div><span class="full-person-chip">Engine status: unverified</span>
      </div>
      <div class="full-person-grid">
        <div class="full-person-card">
          <h3>Consenting target identity</h3>
          <p>Choose a clear reference image of the person whose likeness you are authorized to use. The preview stays in this browser; this prototype does not upload it.</p>
          <input id="fullPersonReference" class="full-person-upload" type="file" accept="image/jpeg,image/png,image/webp">
          <img id="fullPersonReferencePreview" class="full-person-target-preview" alt="Selected target reference preview">
          <label class="full-person-check"><input id="fullPersonSourceConsent" type="checkbox"> I have informed consent from the person appearing on camera.</label>
          <label class="full-person-check"><input id="fullPersonLikenessConsent" type="checkbox"> I have explicit permission from the person in the reference image to use their likeness.</label>
          <label class="full-person-check"><input id="fullPersonDisclosure" type="checkbox" checked> Keep a visible “AI-ALTERED VIDEO” disclosure on the live output.</label>
        </div>
        <div class="full-person-card">
          <h3>Processing connection</h3>
          <p>GitHub Pages hosts the interface only. Enter the URL of your separately deployed processing API to check whether a real full-person inference adapter is installed.</p>
          <label for="fullPersonApiBase">Processing API URL</label>
          <input id="fullPersonApiBase" class="full-person-api" type="url" inputmode="url" placeholder="https://your-processing-server.example">
          <div id="fullPersonEngineStatus" class="full-person-status" role="status" aria-live="polite" data-state="pending">Checking full-person engine availability…</div>
          <div class="full-person-meter"><span><strong>Face + body</strong>Required</span><span><strong>Motion stability</strong>Required</span><span><strong>Live transport</strong>Not connected</span></div>
          <div class="full-person-actions"><button id="fullPersonCheckButton" type="button">Check engine</button><button id="fullPersonPrepareButton" type="button" disabled>Prepare full-person mode</button></div>
          <p class="full-person-note">The existing face-only call mode remains separate. This panel does not simulate a body swap or substitute pose tracking for identity replacement.</p>
        </div>
      </div>`;
    workspace.after(section);
    const $ = id => document.getElementById(id);
    const status = $("fullPersonEngineStatus");
    const prepare = $("fullPersonPrepareButton");
    const chip = section.querySelector(".full-person-chip");
    const fileInput = $("fullPersonReference");
    let previewUrl = null;
    let apiBase = "";
    const setStatus = (message, state = "pending") => {
      status.textContent = message;
      status.dataset.state = state;
      chip.textContent = state === "ready" ? "Engine status: adapter detected" : state === "error" ? "Engine status: connection error" : "Engine status: unavailable";
    };
    fileInput.addEventListener("change", () => {
      const file = fileInput.files && fileInput.files[0];
      const preview = $("fullPersonReferencePreview");
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = null;
      preview.removeAttribute("src");
      preview.style.display = "none";
      if (!file) return;
      if (!/^image\/(jpeg|png|webp)$/.test(file.type) || file.size > 10 * 1024 * 1024) {
        fileInput.value = "";
        setStatus("Choose a JPG, PNG or WebP reference image under 10 MB.", "error");
        return;
      }
      previewUrl = URL.createObjectURL(file);
      preview.src = previewUrl;
      preview.style.display = "block";
    });
    const getApiBase = () => {
      const raw = $("fullPersonApiBase").value.trim();
      if (!raw) throw new Error("Enter the URL of your deployed processing API first.");
      const url = new URL(raw);
      if (!/^https?:$/.test(url.protocol)) throw new Error("The API URL must use HTTPS (or HTTP for local development).");
      return url.toString().replace(/\/$/, "");
    };
    const checkEngine = async () => {
      prepare.disabled = true;
      try {
        apiBase = getApiBase();
        setStatus("Checking the processing API…");
        const response = await fetch(apiBase + "/api/capabilities", {headers:{Accept:"application/json"},cache:"no-store"});
        if (!response.ok) throw new Error("API returned HTTP " + response.status + ".");
        const data = await response.json();
        if (data.full_person_live === true && data.full_person_processing === true) {
          setStatus("A full-person adapter reports ready. Session checks are still required before use.", "ready");
          prepare.disabled = false;
        } else {
          setStatus("API is reachable, but a tested full-person inference adapter is not installed. Full-body replacement is not available yet.");
        }
      } catch (error) {
        setStatus(error.message.includes("Failed to fetch") ? "Could not reach the processing API. GitHub Pages does not run AI inference; deploy the backend and enter its URL here." : error.message, "error");
      }
    };
    $("fullPersonCheckButton").addEventListener("click", checkEngine);
    prepare.addEventListener("click", async () => {
      prepare.disabled = true;
      if (!fileInput.files?.[0]) { setStatus("Select an authorized target reference image first.", "error"); return; }
      const sourceConsent = $("fullPersonSourceConsent").checked;
      const likenessConsent = $("fullPersonLikenessConsent").checked;
      const disclosure = $("fullPersonDisclosure").checked;
      if (!sourceConsent || !likenessConsent || !disclosure) { setStatus("Both consent confirmations and the visible AI disclosure are required.", "error"); return; }
      try {
        const response = await fetch(apiBase + "/api/sessions", {
          method:"POST", headers:{"Content-Type":"application/json",Accept:"application/json"},
          body:JSON.stringify({source_person_consent:sourceConsent,likeness_owner_consent:likenessConsent,disclosure_enabled:disclosure,mode:"full_person_live"})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Session request failed.");
        if (data.status !== "ready" || data.processed_video_available !== true) {
          setStatus(data.message || "The full-person engine is not ready. No transformed stream was started.");
          return;
        }
        setStatus("The API accepted a full-person session. A live stream is not connected by this prototype yet.");
      } catch (error) { setStatus(error.message, "error"); }
    });
    window.addEventListener("pagehide", () => { if (previewUrl) URL.revokeObjectURL(previewUrl); }, {once:true});
    setStatus("Full-person inference is not installed. The current live engine remains face-only.");
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mount, {once:true});
  else mount();
})();