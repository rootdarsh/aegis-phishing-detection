// AEGIS Content Script - Surgical Precision Link & Media Highlighter
(function () {
  // Never run on local development dashboard
  if (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") {
    return;
  }

  const API_URL = "http://127.0.0.1:8000/scan-batch";
  const DEEP_SCAN_URL = "http://127.0.0.1:8000/scan";
  const scanCache = new Map();
  const bypassUrls = new Set();

  function escHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function getOrCreateGlobalTooltip() {
    let tooltip = document.getElementById("aegis-global-tooltip");
    if (!tooltip) {
      tooltip = document.createElement("div");
      tooltip.id = "aegis-global-tooltip";
      tooltip.className = "aegis-floating-card";
      document.body.appendChild(tooltip);
    }
    return tooltip;
  }

  function isGoogleSearch() {
    const host = window.location.hostname;
    const path = window.location.pathname;
    return (host.includes("google.") && !host.startsWith("play.") && !host.startsWith("docs.") && !host.startsWith("drive.")) 
           && (path.startsWith("/search") || path === "/");
  }

  function getEligibleTargets() {
    const targets = [];
    
    if (isGoogleSearch()) {
      // 1. Google Search Results (ONLY the main <h3> heading links)
      const headings = document.querySelectorAll("#search h3, #rso h3, div.g h3, div[data-sokoban-container] h3");
      for (const h3 of headings) {
        if (h3.dataset.aegisProcessed) continue;

        const anchor = h3.closest("a");
        if (!anchor || !anchor.href) continue;

        const href = anchor.href;
        if (!href.startsWith("http://") && !href.startsWith("https://")) continue;
        if (href.includes("localhost") || href.includes("127.0.0.1")) continue;

        h3.dataset.aegisProcessed = "true";
        targets.push({
          type: "heading",
          element: h3,
          anchor: anchor,
          url: href
        });
      }

      // 2. Video & Image Carousel Thumbnails ONLY (Shorts, YouTube videos, Image grid)
      const allAnchors = document.querySelectorAll(
        "div[data-snc] a, g-inner-card a, div.isv-r a, div.x9P4oc a, div[jsname] a"
      );
      for (const a of allAnchors) {
        if (a.dataset.aegisProcessed) continue;
        if (a.querySelector("h3") || a.closest("h3")) continue;

        const href = a.href;
        if (!href || (!href.startsWith("http://") && !href.startsWith("https://"))) continue;
        if (href.includes("google.com/search") || href.includes("localhost")) continue;

        const img = a.querySelector("img, video");
        if (!img) continue;

        const rect = img.getBoundingClientRect();
        // Ignore favicons and tiny site logos (which are 16x16 or 24x24)
        if (rect.width < 75 || rect.height < 60) continue;

        a.dataset.aegisProcessed = "true";
        targets.push({
          type: "thumbnail",
          element: img,
          anchor: a,
          url: href
        });
      }
    } else {
      // 3. Regular External Webpages (YouTube, Wikipedia, Blogs)
      const links = document.querySelectorAll("a[href]");
      let count = 0;

      for (const a of links) {
        if (count >= 50) break;
        if (a.dataset.aegisProcessed) continue;

        const href = a.href;
        if (!href || (!href.startsWith("http://") && !href.startsWith("https://"))) continue;
        if (href.startsWith("javascript:") || href.startsWith("#")) continue;
        if (href.includes("localhost") || href.includes("127.0.0.1")) continue;
        if (href.includes("#") && href.split("#")[0] === window.location.href.split("#")[0]) continue;

        const text = a.textContent.trim();
        if (!text || text.length < 2) continue;
        if (a.offsetWidth === 0 && a.offsetHeight === 0) continue;
        if (a.closest("nav, header, footer, [role='navigation']")) continue;

        a.dataset.aegisProcessed = "true";
        targets.push({
          type: "inline_link",
          element: a,
          anchor: a,
          url: href
        });
        count++;
      }
    }

    return targets;
  }

  async function scanPageLinks() {
    const targets = getEligibleTargets();
    if (targets.length === 0) return;

    const urlMap = new Map();
    const urlsToFetch = [];

    for (const item of targets) {
      if (scanCache.has(item.url)) {
        applyHighlight(item, scanCache.get(item.url));
      } else {
        if (!urlMap.has(item.url)) {
          urlMap.set(item.url, []);
          urlsToFetch.push(item.url);
        }
        urlMap.get(item.url).push(item);
      }
    }

    if (urlsToFetch.length === 0) return;

    const chunkSize = 25;
    for (let i = 0; i < urlsToFetch.length; i += chunkSize) {
      const chunk = urlsToFetch.slice(i, i + chunkSize);
      try {
        const response = await fetch(API_URL, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ urls: chunk, source: "chrome_extension" })
        });

        if (!response.ok) continue;

        const data = await response.json();
        if (data && data.results) {
          for (const res of data.results) {
            scanCache.set(res.url, res);
            const items = urlMap.get(res.url) || [];
            for (const item of items) {
              applyHighlight(item, res);
            }
          }
        }
      } catch (err) {
        console.debug("[AEGIS Shield] Backend offline:", err.message);
      }
    }
  }

  function attachTooltipEvents(interactiveElement, result) {
    interactiveElement.addEventListener("mouseenter", () => {
      const tooltip = getOrCreateGlobalTooltip();
      tooltip.innerHTML = `
        <div class="aegis-tooltip-title">🛡️ AEGIS Threat Assessment</div>
        <div class="aegis-tooltip-verdict">
          <strong>Verdict:</strong> ${escHtml(result.verdict)} &nbsp;|&nbsp; <strong>Risk:</strong> ${escHtml(result.risk_score)}/100
        </div>
        <div class="aegis-tooltip-reasons">
          <strong>Detected Factors:</strong>
          <ul>
            ${(result.reasons || []).map(r => `<li>${escHtml(r)}</li>`).join("")}
          </ul>
        </div>
      `;

      tooltip.style.display = "block";
      tooltip.style.visibility = "visible";

      const rect = interactiveElement.getBoundingClientRect();
      const tipRect = tooltip.getBoundingClientRect();

      let top = rect.top + window.scrollY - tipRect.height - 10;
      let left = rect.left + window.scrollX + (rect.width / 2) - (tipRect.width / 2);

      if (rect.top - tipRect.height - 15 < 0) {
        top = rect.bottom + window.scrollY + 10;
        tooltip.classList.add("arrow-top");
        tooltip.classList.remove("arrow-bottom");
      } else {
        tooltip.classList.add("arrow-bottom");
        tooltip.classList.remove("arrow-top");
      }

      if (left < 15) left = 15;
      if (left + tipRect.width > window.innerWidth - 15) {
        left = window.innerWidth - tipRect.width - 15;
      }

      tooltip.style.top = `${top}px`;
      tooltip.style.left = `${left}px`;
      tooltip.style.opacity = "1";
    });

    interactiveElement.addEventListener("mouseleave", () => {
      const tooltip = document.getElementById("aegis-global-tooltip");
      if (tooltip) {
        tooltip.style.opacity = "0";
        tooltip.style.display = "none";
        tooltip.style.visibility = "hidden";
      }
    });
  }

  function openQuarantineModal(targetUrl, initialResult) {
    const existing = document.getElementById("aegis-quarantine-overlay");
    if (existing) existing.remove();

    const overlay = document.createElement("div");
    overlay.id = "aegis-quarantine-overlay";

    const renderBody = (res, isDeepLoading) => {
      const impDomain =
        res?.impersonation?.official_domain ||
        res?.network_layers?.layer7_redirect?.visual_brand_clone?.official_domain ||
        "";
      const net = res?.network_layers || {};
      const rdapDays = net?.layer5_rdap?.domain_age_days;
      const sslIssuer = net?.layer6_ssl?.issuer;
      const statusNote = isDeepLoading
        ? "⏳ Running live Layers 5–7 verification (RDAP age, SSL/TLS chain, Redirects)..."
        : `✅ 7-Layer Audit Complete • RDAP Age: ${rdapDays != null ? rdapDays + " days" : "Unavailable"} • TLS CA: ${escHtml(sslIssuer || "Unverified")}`;

      overlay.innerHTML = `
        <div class="aegis-q-card">
          <div class="aegis-q-header">
            <div style="font-size:17px;font-weight:800;color:#f8fafc;">🛡️ AEGIS Click-Intercept Quarantine</div>
            <span class="aegis-q-badge">${escHtml(res.verdict || "Dangerous").toUpperCase()} • ${escHtml(res.risk_score || 0)}/100</span>
          </div>
          <div style="font-size:12.5px;color:#94a3b8;margin-bottom:6px;">Navigation paused to protect your credentials. Blocked target URL:</div>
          <div class="aegis-q-url">${escHtml(targetUrl)}</div>
          <div style="font-size:11.5px;color:#38bdf8;margin-bottom:8px;">${statusNote}</div>
          <div style="font-size:12px;font-weight:700;color:#e2e8f0;">Threat Assessment Findings:</div>
          <ul class="aegis-q-reasons">
            ${(res.reasons || []).map(r => `<li>${escHtml(r)}</li>`).join("")}
          </ul>
          <div class="aegis-q-actions">
            <button type="button" id="aegis-q-stay-safe" class="aegis-q-btn-safe">🛡️ Back to Safety</button>
            ${impDomain ? `<button type="button" id="aegis-q-official" class="aegis-q-btn-redirect">🌐 Visit Official ${escHtml(impDomain)}</button>` : ""}
            <button type="button" id="aegis-q-bypass" class="aegis-q-btn-bypass">Proceed anyway (Unsafe)</button>
          </div>
        </div>
      `;

      overlay.querySelector("#aegis-q-stay-safe")?.addEventListener("click", () => overlay.remove());
      overlay.querySelector("#aegis-q-official")?.addEventListener("click", () => {
        overlay.remove();
        window.open(`https://www.${impDomain}`, "_blank", "noopener,noreferrer");
      });
      overlay.querySelector("#aegis-q-bypass")?.addEventListener("click", () => {
        bypassUrls.add(targetUrl);
        overlay.remove();
        window.location.href = targetUrl;
      });
    };

    renderBody(initialResult, true);
    document.body.appendChild(overlay);

    // Trigger live 7-Layer audit while user sees the quarantine screen
    fetch(DEEP_SCAN_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: targetUrl, source: "chrome_quarantine_shield", deep: true })
    })
      .then(r => (r.ok ? r.json() : null))
      .then(deepRes => {
        if (deepRes && document.getElementById("aegis-quarantine-overlay")) {
          scanCache.set(targetUrl, deepRes);
          renderBody(deepRes, false);
        }
      })
      .catch(() => {
        if (document.getElementById("aegis-quarantine-overlay")) {
          renderBody(initialResult, false);
        }
      });
  }

  // Capture-phase click interceptor for links flagged Dangerous
  document.addEventListener("click", (e) => {
    if (e.target.closest("#aegis-quarantine-overlay") || e.target.closest(".aegis-badge")) {
      return;
    }
    const anchor = e.target.closest("a[data-aegis-verdict='Dangerous']");
    if (!anchor) return;
    const targetUrl = anchor.dataset.aegisUrl || anchor.href;
    if (!targetUrl || bypassUrls.has(targetUrl)) return;

    e.preventDefault();
    e.stopPropagation();
    e.stopImmediatePropagation();
    const cached = scanCache.get(targetUrl) || { url: targetUrl, verdict: "Dangerous", risk_score: 75, reasons: [] };
    openQuarantineModal(targetUrl, cached);
  }, true);

  function applyHighlight(item, result) {
    const verdictClass = result.verdict.toLowerCase();
    if (item.anchor) {
      item.anchor.dataset.aegisVerdict = result.verdict;
      item.anchor.dataset.aegisUrl = result.url;
    }

    // 1. VIDEO & IMAGE THUMBNAILS: Glowing Frame + Top-Left Frosted Glass Chip + Full Card Hover
    if (item.type === "thumbnail") {
      item.element.classList.add("aegis-thumb-lining", `aegis-thumb-${verdictClass}`);
      
      // Ensure the card anchor container is positioned relatively so the chip stays inside it
      item.anchor.style.position = item.anchor.style.position || "relative";

      // Inject sleek Top-Left Frosted Glass Chip if not already present
      if (!item.anchor.querySelector(".aegis-thumb-chip")) {
        const chip = document.createElement("span");
        chip.className = `aegis-thumb-chip aegis-chip-${verdictClass}`;
        let icon = "🟢";
        if (result.verdict === "Dangerous") icon = "🔴";
        else if (result.verdict === "Suspicious") icon = "🟡";
        chip.innerHTML = `${icon} ${result.verdict.toUpperCase()}`;
        
        attachTooltipEvents(chip, result);
        item.anchor.appendChild(chip);
      }

      // Also attach hover to the entire thumbnail card so hovering ANYWHERE triggers the assessment!
      attachTooltipEvents(item.anchor, result);
      return;
    }

    // 2. GOOGLE SEARCH RESULT HEADING: Clean Pill Badge next to title text
    if (item.type === "heading") {
      if (item.element.querySelector(".aegis-badge")) return;

      const badge = document.createElement("span");
      badge.className = `aegis-badge aegis-${verdictClass}`;
      let icon = "🟢";
      if (result.verdict === "Dangerous") icon = "🔴";
      else if (result.verdict === "Suspicious") icon = "🟡";

      const pill = document.createElement("span");
      pill.className = "aegis-pill";
      pill.innerHTML = `${icon} ${result.verdict.toUpperCase()} (${result.risk_score})`;
      badge.appendChild(pill);

      attachTooltipEvents(pill, result);
      item.element.appendChild(badge);
      return;
    }

    // 3. INLINE LINKS ON GENERAL WEBSITES (e.g. YouTube): Discreet 13px Shield Icon
    if (item.type === "inline_link") {
      if (item.element.nextElementSibling?.classList?.contains("aegis-inline-shield")) return;

      const shield = document.createElement("span");
      shield.className = `aegis-inline-shield aegis-shield-${verdictClass}`;
      shield.innerHTML = result.verdict === "Safe" ? "🛡️" : (result.verdict === "Suspicious" ? "⚠️" : "🚨");

      attachTooltipEvents(shield, result);
      item.element.insertAdjacentElement("afterend", shield);
    }
  }

  setTimeout(scanPageLinks, 700);

  let debounceTimer;
  const observer = new MutationObserver(() => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(scanPageLinks, 1200);
  });

  observer.observe(document.body, { childList: true, subtree: true });
})();
