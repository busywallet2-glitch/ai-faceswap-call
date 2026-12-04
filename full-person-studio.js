(() => {
  "use strict";
  const SDK_URL = "https://cdn.jsdelivr.net/npm/@xmaxai/web-sdk@1.1.5/+esm";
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
        <div><p class="eyebrow">REALTIME FULL-BODY STUDIO</p>
          <h2 id="fullPersonTitle">Full-person replacement</h2>
          <p>Transform the visible person in the live camera feed using an authorized full-body reference. The output is labeled as AI-altered.</p>
        </div><span class="full-person-chip">BodySwapr: not checked</span>
      </div>
      <div class="full-person-grid">
        <div class="full-person-card">
          <h3>Authorized full-body reference</h3>
          <p>Use a clear, well-lit full-body image on a simple background. JPG, PNG or WebP; 256–4096 px sides; maximum 10 MB. The SDK uploads it directly to its storage service.</p>
          <input id="fullPersonReference" class="full-person-upload" type="file" accept="image/jpeg,image/png,image/webp">
          <img id="fullPersonReferencePreview" class="full-person-target-preview" alt="Selected full-body reference preview">
          <label class="full-person-check"><input id="fullPersonSourceConsent" type="checkbox"> The person appearing on camera has given informed consent.</label>
          <label class="full-person-check"><input id="fullPersonLikenessConsent" type="checkbox"> I have permission to use the reference person's likeness.</label>
          <label class="full-person-check"><input id="fullPersonDisclosure" type="checkbox" checked> Keep the visible “AI-ALTERED VIDEO” disclosure enabled.</label>
        </div>
        <div class="full-person-card">
          <h3>Live processing</h3>
          <p>BodySwapr session creation, billing, heartbeat and stop are handled by the secured backend. The permanent API key is never sent to this page.</p>
          <label for="fullPersonApiBase">Backend API URL</label>
          <input id="fullPersonApiBase" class="full-person-api" type="url" inputmode="url" placeholder="https://your-backend-host.example">
          <label for="fullPersonAccessCode">Private app access code</label>
          <input id="fullPersonAccessCode" class="full-person-api" type="password" autocomplete="off" placeholder="Enter the private access code configured on your backend">
          <div id="fullPersonEngineStatus" class="full-person-status" role="status" aria-live="polite" data-state="pending">Check your BodySwapr connection.</div>
          <div class="full-person-meter"><span><strong>Full-body model</strong>Realtime Video Model 4</span><span><strong>Billing</strong>Verified output only</span><span><strong>Call output</strong>PeerJS track bridge</span></div>
          <div class="full-person-actions"><button id="fullPersonCheckButton" type="button">Check connection</button><button id="fullPersonPrepareButton" type="button" disabled>Start full-body mode</button><button id="fullPersonStopButton" type="button" disabled>Stop full-body mode</button></div>
          <div id="fullPersonOutputHost" class="full-person-output-host" aria-label="AI-altered live video output"></div>
          <p id="fullPersonBilling" class="full-person-note">No session has been started. BodySwapr charges only after it verifies transformed output; check your account's displayed rate before starting.</p>
          <p class="full-person-note">This is a separate mode from the existing face-only engine. Use only with explicit consent from the camera subject and likeness owner.</p>
        </div>
      </div>`;
    workspace.after(section);
    const $ = id => document.getElementById(id);
    const status = $("fullPersonEngineStatus");
    const prepare = $("fullPersonPrepareButton");
    const stopButton = $("fullPersonStopButton");
    const chip = section.querySelector(".full-person-chip");
    const fileInput = $("fullPersonReference");
    const outputHost = $("fullPersonOutputHost");
    let apiBase = "";
    let previewUrl = null;
    let sdk = null;
    let manager = null;
    let view = null;
    let providerSession = null;
    let sessionToken = null;
    let heartbeatTimer = null;
    let frameCount = 0;
    let frameCallbackActive = false;
    let outputCanvasStream = null;
    let inputCloneTrack = null;
    let outputRenderFrame = null;
    let starting = false;
    let stopping = false;
    const setStatus = (message, state = "pending") => {
      status.textContent = message;
      status.dataset.state = state;
      chip.textContent = state === "ready" ? "BodySwapr: connected" : state === "error" ? "BodySwapr: error" : "BodySwapr: not ready";
    };
    const getApiBase = () => {
      const raw = $("fullPersonApiBase").value.trim();
      if (!raw) throw new Error("Enter the backend API URL first.");
      const url = new URL(raw);
      if (!/^https?:$/.test(url.protocol)) throw new Error("The backend URL must use HTTPS (HTTP is allowed only for local development).");
      return url.toString().replace(/\/$/, "");
    };
    const api = async (path, options = {}) => {
      const headers = {Accept:"application/json", "X-App-Access-Code":$("fullPersonAccessCode").value.trim(), ...(options.headers || {})};
      if (sessionToken) headers["X-Session-Token"] = sessionToken;
      if (options.body) headers["Content-Type"] = "application/json";
      const response = await fetch(apiBase + path, {...options, headers, cache:"no-store"});
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = data.detail;
        throw new Error(typeof detail === "string" ? detail : detail?.message || detail?.code || "Backend request failed (HTTP " + response.status + ").");
      }
      return data;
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
        setStatus("Choose a JPG, PNG or WebP image under 10 MB.", "error");
        return;
      }
      previewUrl = URL.createObjectURL(file);
      preview.src = previewUrl;
      preview.style.display = "block";
    });
    const checkEngine = async () => {
      prepare.disabled = true;
      try {
        apiBase = getApiBase();
        setStatus("Checking BodySwapr account and model availability…");
        const data = await api("/api/capabilities");
        if (data.full_person_live === true && data.full_person_processing === true) {
          const rate = Number.isFinite(data.credits_per_second) ? " Current rate: " + data.credits_per_second + " credits/second." : "";
          $("fullPersonBilling").textContent = "Verified-output billing is enabled." + rate + " The service bills only after it verifies transformed output.";
          setStatus("BodySwapr full-body model is available for this account.", "ready");
          prepare.disabled = false;
        } else {
          setStatus(data.note || "BodySwapr full-body model is not available for this account yet.", "error");
        }
      } catch (error) { setStatus(error.message, "error"); }
    };
    const stopHeartbeat = () => {
      if (heartbeatTimer) clearInterval(heartbeatTimer);
      heartbeatTimer = null;
      frameCallbackActive = false;
    };
    const stopLocalClient = async () => {
      stopHeartbeat();
      if (outputRenderFrame) cancelAnimationFrame(outputRenderFrame);
      outputRenderFrame = null;
      if (outputCanvasStream) outputCanvasStream.getTracks().forEach(track => track.stop());
      outputCanvasStream = null;
      if (inputCloneTrack && inputCloneTrack.readyState !== "ended") inputCloneTrack.stop();
      inputCloneTrack = null;
      if (manager) { try { await manager.close(); } catch (_) {} }
      manager = null;
      if (view) { try { view.detach(); } catch (_) {} }
      view = null;
      outputHost.replaceChildren();
      window.dispatchEvent(new CustomEvent("busywallet:full-person-track", {detail:{track:null}}));
    };
    const stopFullPerson = async (reason = "Full-body mode stopped.") => {
      if (stopping) return;
      stopping = true;
      const current = providerSession;
      try {
        await stopLocalClient();
        if (current && sessionToken) {
          try { await api("/api/full-person/sessions/" + encodeURIComponent(current) + "/stop", {method:"POST"}); }
          catch (error) { console.warn("BodySwapr stop confirmation failed:", error); }
        }
      } finally {
        providerSession = null;
        sessionToken = null;
        prepare.disabled = false;
        stopButton.disabled = true;
        $("fullPersonBilling").textContent = reason;
        setStatus(reason, "pending");
        stopping = false;
      }
    };
    const outputSample = video => {
      const canvas = Object.assign(document.createElement("canvas"), {width:32,height:18});
      const context = canvas.getContext("2d", {willReadFrequently:true});
      const rect = view.element.getBoundingClientRect();
      context.drawImage(video, 0, 0, 32, 18);
      const pixels = context.getImageData(0, 0, 32, 18).data;
      const bytes = new Uint8Array(pixels);
      let binary = "";
      for (let i=0;i<bytes.length;i+=0x8000) binary += String.fromCharCode(...bytes.subarray(i, i+0x8000));
      const sample = {
        rgba:btoa(binary),
        view_width:Math.round(rect.width), view_height:Math.round(rect.height),
        video_width:video.videoWidth, video_height:video.videoHeight,
        playing:!video.paused && !video.ended && video.readyState>=2,
        frames_since_last_sample:frameCount
      };
      frameCount = 0;
      return sample;
    };
    const startHeartbeat = video => {
      frameCount = 0;
      if (typeof video.requestVideoFrameCallback === "function" && !frameCallbackActive) {
        frameCallbackActive = true;
        const countFrame = () => {
          if (!frameCallbackActive) return;
          frameCount += 1;
          video.requestVideoFrameCallback(countFrame);
        };
        video.requestVideoFrameCallback(countFrame);
      }
      heartbeatTimer = setInterval(async () => {
        if (!providerSession || !sessionToken || !view) return;
        try {
          const result = await api("/api/full-person/sessions/" + encodeURIComponent(providerSession) + "/heartbeat", {
            method:"POST",
            body:JSON.stringify({
              sdk_state:String(state.connectionState || "Connecting"),
              realtime_session_id:state.sessionID || null,
              output_sample:outputSample(video)
            })
          });
          const used = result.credits_used;
          if (Number.isFinite(used)) $("fullPersonBilling").textContent = "Verified output: " + (result.billable_seconds || 0) + " seconds; " + used + " credits used.";
          if (result.stop === true) await stopFullPerson("BodySwapr ended the session: " + (result.end_reason || "session complete") + ".");
        } catch (error) {
          setStatus("Heartbeat failed: " + error.message, "error");
        }
      }, 3000);
    };
    let state = {connectionState:"Idle",sessionID:null};
    const validateReferenceImage = async file => {
      if (!file || !/^image\/(jpeg|png|webp)$/.test(file.type) || file.size > 10 * 1024 * 1024) {
        throw new Error("Choose a JPG, PNG or WebP full-body image under 10 MB.");
      }
      if (typeof createImageBitmap !== "function") throw new Error("This browser cannot validate the reference image dimensions.");
      const bitmap = await createImageBitmap(file);
      try {
        const shortest = Math.min(bitmap.width, bitmap.height);
        const longest = Math.max(bitmap.width, bitmap.height);
        if (shortest < 256 || longest > 4096) {
          throw new Error("The reference image must be at least 256 px on its shortest side and no more than 4096 px on its longest side.");
        }
      } finally { bitmap.close?.(); }
    };
    const startFullPerson = async () => {
      if (starting || providerSession) return;
      starting = true;
      prepare.disabled = true;
      try {
        apiBase = getApiBase();
        const reference = fileInput.files && fileInput.files[0];
        if (!reference) throw new Error("Select a full-body reference image first.");
        await validateReferenceImage(reference);
        if (!$("fullPersonSourceConsent").checked || !$("fullPersonLikenessConsent").checked || !$("fullPersonDisclosure").checked) {
          throw new Error("Both consent confirmations and the visible AI disclosure are required.");
        }
        const cameraVideo = document.getElementById("camera");
        const camera = cameraVideo?.srcObject;
        const cameraTrack = camera?.getVideoTracks?.().find(track => track.readyState === "live");
        if (!cameraTrack) throw new Error("Start your camera first. A live camera track is required.");
        if (!cameraVideo.videoWidth || !cameraVideo.videoHeight) throw new Error("Wait for the camera preview to produce a video frame.");
        setStatus("Creating a secure BodySwapr session…");
        const created = await api("/api/sessions", {
          method:"POST",
          body:JSON.stringify({source_person_consent:true,likeness_owner_consent:true,disclosure_enabled:true,mode:"full_person_live"})
        });
        if (!created.session_id || !created.session_token || !created.transport?.temporary_api_key) throw new Error("Backend did not return the required session credentials.");
        providerSession = created.session_id;
        sessionToken = created.session_token;
        state = {connectionState:"Connecting",sessionID:null};
        setStatus("Loading the BodySwapr full-body client…");
        sdk = sdk || await import(SDK_URL);
        const transport = created.transport;
        const client = new sdk.XmaxClient(new sdk.XmaxConfiguration({
          apiKey:transport.temporary_api_key,
          environment:sdk.XmaxEnvironment.global
        }));
        manager = client.createRealtimeManager(new sdk.RealtimeConfiguration({model:sdk.RealtimeModel.x2_1}));
        view = new sdk.XmaxRealtimeVideoView({videoContentMode:sdk.VideoContentMode.fill});
        view.element.style.width = "100%";
        view.element.style.height = "100%";
        outputHost.replaceChildren(view.element);
        const badge = document.createElement("span");
        badge.className = "full-person-disclosure";
        badge.textContent = "AI-ALTERED VIDEO";
        outputHost.appendChild(badge);
        await manager.setStateListener(s => {
          state = {connectionState:String(s.connectionState),sessionID:s.sessionID || state.sessionID};
          if (["Failed","Disconnected","Closed"].includes(state.connectionState)) {
            setStatus("Realtime connection state: " + state.connectionState, "error");
          }
        });
        setStatus("Uploading the authorized reference image…");
        const stored = await client.createStorageService().uploadImage({
          data:reference,
          fileName:reference.name,
          contentType:reference.type
        });
        if (!stored?.url) throw new Error("The SDK did not return a reference-image URL.");
        const clonedTrack = cameraTrack.clone();
        inputCloneTrack = clonedTrack;
        const settings = clonedTrack.getSettings();
        const localStream = await manager.createExternalVideoStream({
          videoTrack:clonedTrack,
          videoFormat:new sdk.RealtimeVideoFormat({
            width:settings.width || cameraVideo.videoWidth || 1280,
            height:settings.height || cameraVideo.videoHeight || 720,
            fps:Math.round(settings.frameRate || 30)
          })
        });
        view.attach(outputHost);
        setStatus("Starting live full-body transformation. Waiting for the first output frame…");
        const remote = await manager.startGeneration({
          localStream,
          context:new sdk.RealtimeContext({prompt:transport.instruction,referencePath:stored.url})
        });
        if (!remote?.videoTrack) throw new Error("The full-body service did not return a video track.");
        view.track = remote.videoTrack;
        const outputVideo = view.element.querySelector("video");
        if (!outputVideo) throw new Error("The BodySwapr output view did not expose its video element.");
        outputVideo.playsInline = true;
        outputVideo.muted = true;
        await outputVideo.play();
        if (outputVideo.readyState < 2) {
          await new Promise((resolve, reject) => {
            const timeout = setTimeout(() => reject(new Error("No transformed video frame arrived within 20 seconds.")), 20000);
            outputVideo.addEventListener("loadeddata", () => { clearTimeout(timeout); resolve(); }, {once:true});
            outputVideo.addEventListener("error", () => { clearTimeout(timeout); reject(new Error("The transformed video could not be decoded.")); }, {once:true});
          });
        }
        const outputCanvas = document.createElement("canvas");
        outputCanvas.width = outputVideo.videoWidth || 1280;
        outputCanvas.height = outputVideo.videoHeight || 720;
        const outputContext = outputCanvas.getContext("2d", {alpha:false});
        if (!outputContext || typeof outputCanvas.captureStream !== "function") throw new Error("This browser cannot create a disclosed outgoing video track.");
        outputCanvasStream = outputCanvas.captureStream(30);
        const renderOutput = () => {
          if (!outputCanvasStream || !outputVideo || outputVideo.readyState < 2) {
            if (outputCanvasStream) outputRenderFrame = requestAnimationFrame(renderOutput);
            return;
          }
          outputContext.drawImage(outputVideo, 0, 0, outputCanvas.width, outputCanvas.height);
          outputContext.fillStyle = "rgba(125, 20, 25, 0.92)";
          outputContext.fillRect(18, 18, 248, 42);
          outputContext.fillStyle = "#ffffff";
          outputContext.font = "900 20px system-ui, sans-serif";
          outputContext.fillText("AI-ALTERED VIDEO", 30, 46);
          outputRenderFrame = requestAnimationFrame(renderOutput);
        };
        renderOutput();
        const disclosedTrack = outputCanvasStream.getVideoTracks()[0];
        if (!disclosedTrack) throw new Error("The browser did not create the full-body output track.");
        window.dispatchEvent(new CustomEvent("busywallet:full-person-track", {detail:{track:disclosedTrack}}));
        startHeartbeat(outputVideo);
        stopButton.disabled = false;
        setStatus("Full-body output is running. The AI-altered video is being shared on your active call.", "ready");
      } catch (error) {
        await stopFullPerson("Could not start full-body mode: " + (error?.message || "Unknown error."));
      } finally {
        starting = false;
        if (!providerSession) prepare.disabled = false;
      }
    };
    $("fullPersonCheckButton").addEventListener("click", checkEngine);
    prepare.addEventListener("click", startFullPerson);
    stopButton.addEventListener("click", () => stopFullPerson());
    window.addEventListener("busywallet:camera-stopped", () => {
      if (providerSession) stopFullPerson("Camera stopped; full-body session ended.");
    });
    window.addEventListener("busywallet:call-ended", () => {
      if (providerSession) stopFullPerson("Call ended; full-body session stopped to prevent further billing.");
    });
    window.addEventListener("pagehide", () => {
      if (providerSession && sessionToken) {
        fetch(apiBase + "/api/full-person/sessions/" + encodeURIComponent(providerSession) + "/stop", {method:"POST", headers:{"X-Session-Token":sessionToken,"X-App-Access-Code":$("fullPersonAccessCode").value.trim()}, keepalive:true}).catch(() => {});
      }
      stopLocalClient();
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    }, {once:true});
    setStatus("Enter your backend URL and check BodySwapr availability.");
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mount, {once:true});
  else mount();
})();