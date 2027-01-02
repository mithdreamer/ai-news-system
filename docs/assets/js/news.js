// AI Haber — sayfa davranışları ve PWA kurulumu

// Service worker: çevrimdışı okuma ve "uygulama" olarak kurulabilme
if ("serviceWorker" in navigator) {
  window.addEventListener("load", function () {
    navigator.serviceWorker.register("sw.js").catch(function (err) {
      console.warn("Service worker kaydedilemedi:", err);
    });
  });
}

// Ana sayfa eski bir kopyadan açıldıysa (geri yüklenen sekme, arka planda kalan
// uygulama) ve daha yeni bülten yayınlandıysa sayfayı kendiliğinden yeniler.
(function keepEditionFresh() {
  const page = document.querySelector("main[data-edition]");
  const shown = page && page.dataset.edition;
  if (!shown) return;

  async function check() {
    try {
      const response = await fetch("data/stats/latest-statistics.json", { cache: "no-cache" });
      if (!response.ok) return;
      const latest = (await response.json()).generated_at || "";
      if (latest <= shown) return;
      const search = document.querySelector("#home-search-input");
      if (search && search.value) return; // arama yapan okuyucuyu bölme
      // Aynı bülten için bir kez dene; sunucu hâlâ eskisini verirse döngüye girme.
      if (sessionStorage.getItem("ai-haber-refreshed") === latest) return;
      sessionStorage.setItem("ai-haber-refreshed", latest);
      window.location.reload();
    } catch (err) {
      // Çevrimdışı: eldeki bülten kalsın.
    }
  }

  check();
  window.addEventListener("pageshow", function (event) {
    if (event.persisted) check();
  });
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible") check();
  });
})();

// Android / masaüstü Chrome: "Uygulamayı yükle" düğmesi
let deferredInstallPrompt = null;

window.addEventListener("beforeinstallprompt", function (event) {
  event.preventDefault();
  deferredInstallPrompt = event;
  const btn = document.querySelector("#install-btn");
  if (btn) btn.hidden = false;
});

window.addEventListener("appinstalled", function () {
  deferredInstallPrompt = null;
  const btn = document.querySelector("#install-btn");
  if (btn) btn.hidden = true;
});

function escapeHtml(value) {
  return String(value == null ? "" : value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function trLower(value) {
  return String(value || "").toLocaleLowerCase("tr");
}

// Python tarafındaki search_fold() ile aynı: Türkçe küçük harf, sonra ı -> i
function searchFold(value) {
  return trLower(value).replace(/\u0307/g, "").replace(/ı/g, "i");
}

document.addEventListener("DOMContentLoaded", function () {
  // An absent/corrupt photo must not leave a broken box or empty layout column.
  document.querySelectorAll(".editorial-photo img").forEach(function (img) {
    const remove = () => {
      const figure = img.closest(".editorial-photo");
      if (!figure) return;
      const owner = figure.closest(".has-editorial-photo");
      figure.remove();
      if (owner) owner.classList.remove("has-editorial-photo");
    };
    img.addEventListener("error", remove, {once:true});
    if (img.complete && !img.naturalWidth) remove();
  });

  const installBtn = document.querySelector("#install-btn");
  if (installBtn) {
    installBtn.addEventListener("click", async function () {
      if (!deferredInstallPrompt) return;
      deferredInstallPrompt.prompt();
      await deferredInstallPrompt.userChoice;
      deferredInstallPrompt = null;
      installBtn.hidden = true;
    });
  }

  // iPhone/iPad: a brief, non-modal installation suggestion, with an always-available manual entry.
  const iosHint = document.querySelector("#ios-install-hint");
  const isIos = /iphone|ipad|ipod/i.test(navigator.userAgent)
    || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const isStandalone = window.navigator.standalone === true
    || window.matchMedia("(display-mode: standalone)").matches;
  const iosOpen = document.querySelector("#ios-install-open");
  let hintDismissed = false, hintSeen = false;
  try { hintDismissed = localStorage.getItem("iosHintDismissed") === "1"; } catch (e) {}
  try { hintSeen = sessionStorage.getItem("iosHintSeen") === "1"; } catch (e) {}
  // Archived HTML cached before this revision can still receive fresh CSS and JS.
  if (iosHint && !iosHint.querySelector(".ios-hint-copy")) {
    iosHint.innerHTML = '<div class="ios-hint-copy"><strong class="ios-hint-title">Ana ekrana ekle</strong><span class="ios-hint-instruction">Paylaş → Ana Ekrana Ekle</span></div><button type="button" class="ios-hint-close" aria-label="Kapat"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button>';
    iosHint.setAttribute("role", "region");
    iosHint.setAttribute("aria-label", "Ana ekrana ekle");
  }
  if (iosHint && isIos && !isStandalone) {
    const close = iosHint.querySelector(".ios-hint-close");
    let showTimer, hideTimer, manual = false, autoAnchor = window.scrollY;
    const closeHint = (remember) => {
      clearTimeout(showTimer);
      clearTimeout(hideTimer);
      iosHint.hidden = true;
      if (remember) {
        try { localStorage.setItem("iosHintDismissed", "1"); } catch (e) {}
      }
    };
    const showHint = (requested) => {
      clearTimeout(showTimer);
      clearTimeout(hideTimer);
      manual = requested;
      iosHint.hidden = false;
      autoAnchor = window.scrollY;
      try { sessionStorage.setItem("iosHintSeen", "1"); } catch (e) {}
      // Manual instructions need time to be read. Never time out a focused hint.
      if (!manual) hideTimer = setTimeout(() => {
        if (!iosHint.contains(document.activeElement)) closeHint(false);
      }, 5000);
    };
    if (iosOpen) {
      iosOpen.hidden = false;
      iosOpen.addEventListener("click", () => {
        const menu = iosOpen.closest("details");
        if (menu) {
          menu.open = false;
          menu.querySelector("summary")?.focus();
        }
        showHint(true);
        close?.focus();
      });
    }
    if (close) close.addEventListener("click", () => {
      const returnFocus = iosHint.contains(document.activeElement);
      closeHint(true);
      if (returnFocus) iosOpen?.closest("details")?.querySelector("summary")?.focus();
    });
    iosHint.addEventListener("keydown", event => {
      if (event.key === "Escape") close?.click();
    });
    iosHint.addEventListener("focusin", () => clearTimeout(hideTimer));
    if (!hintDismissed && !hintSeen) {
      // Do not interrupt a reader who has already started scrolling or interacting.
      const cancelPending = () => { if (iosHint.hidden) clearTimeout(showTimer); };
      window.addEventListener("pointerdown", cancelPending, {once: true, passive: true});
      window.addEventListener("keydown", cancelPending, {once: true});
      window.addEventListener("scroll", () => {
        if (Math.abs(window.scrollY - autoAnchor) < 40) return;
        if (iosHint.hidden) clearTimeout(showTimer);
        else if (!manual && !iosHint.contains(document.activeElement)) closeHint(false);
      }, {passive: true});
      showTimer = setTimeout(() => {
        if (!document.hidden && window.scrollY < 40) showHint(false);
      }, 1800);
    }
  }

  // Readable source comparisons can collapse on narrow screens.
  if (window.matchMedia("(max-width:46rem)").matches) {
    document.querySelectorAll(".coverage-details").forEach(function (details) { details.open = false; });
  }

  // Ana sayfa: dil sekmeleri + arama + kategori filtresi
  // Her dil paneli kendi kategori düğmelerini tutar. Eski sayfalarda panel yoksa
  // tüm sayfa tek panel sayılır.
  const homeSearchInput = document.querySelector("#home-search-input");
  const editionSearch = document.querySelector(".edition-search");
  const editionSearchOpen = document.querySelector("#edition-search-open");
  const editionSearchClose = document.querySelector("#edition-search-close");
  const utility = document.querySelector(".reader-utility");
  if (editionSearch && homeSearchInput && editionSearchOpen && editionSearchClose) {
    editionSearchOpen.addEventListener("click", () => {
      editionSearch.hidden = false;
      if (utility) utility.open = false;
      homeSearchInput.focus();
    });
    const closeEditionSearch = () => {
      homeSearchInput.value = "";
      editionSearch.hidden = true;
      filterAll();
      if (utility) utility.querySelector("summary").focus();
    };
    editionSearchClose.addEventListener("click", closeEditionSearch);
    homeSearchInput.addEventListener("keydown", event => {
      if (event.key === "Escape") closeEditionSearch();
    });
  }

  let panels = Array.prototype.slice.call(document.querySelectorAll(".lang-panel"));
  if (!panels.length && document.querySelector(".news-card")) {
    panels = [document.querySelector("main") || document.body];
  }
  const langTabs = document.querySelectorAll(".lang-tab");
  const editionLanguage = document.querySelector("#edition-language");
  const categorySelects = document.querySelectorAll(".category-select");
  const categoryPickers = document.querySelectorAll(".category-picker");
  const briefs = document.querySelectorAll("[data-brief-lang]");

  function filterPanel(panel) {
    const query = searchFold(homeSearchInput && homeSearchInput.value).trim();
    const selectedCategory = panel.dataset.selectedCategory || "all";
    let visibleCount = 0;

    panel.querySelectorAll(".news-card, .briefing-lead[data-search]").forEach(function (card) {
      const text = card.dataset.search || "";
      const category = card.dataset.category || "genel";
      const visible = text.includes(query)
        && (selectedCategory === "all" || category === selectedCategory);
      card.hidden = !visible;

      if (visible) visibleCount += 1;
    });

    panel.querySelectorAll(".edition-stories").forEach(function (section) {
      const lead = section.querySelector(".briefing-lead");
      const side = section.querySelector(".briefing-side");
      if (side) side.hidden = !side.querySelector(".news-card:not([hidden])");
      section.hidden = (!lead || lead.hidden) && (!side || side.hidden);
      section.classList.toggle("filtered-brief", Boolean(lead && lead.hidden) || Boolean(side && side.hidden));
    });
    panel.querySelectorAll(".category-section").forEach(function (section) {
      section.hidden = !section.querySelector(".news-card:not([hidden])");
      const heading = section.querySelector(".category-title");
      if (heading) heading.hidden = selectedCategory !== "all";
    });

    const featured = panel.querySelector(".featured, #featured");
    if (featured) featured.hidden = Boolean(query) || selectedCategory !== "all";

    const noResults = panel.querySelector(".no-results, #no-results");
    if (noResults) noResults.hidden = visibleCount > 0;
    const single = panel.querySelector(".single-story-note");
    if (single) single.hidden = Boolean(query) || selectedCategory !== "all";
    const status = panel.querySelector(".filter-status");
    if (status) {
      status.hidden = !query && selectedCategory === "all";
      status.textContent = panel.dataset.lang === "en"
        ? visibleCount + (visibleCount === 1 ? " story" : " stories")
        : visibleCount + " haber";
    }
  }

  function filterAll() {
    panels.forEach(filterPanel);
  }

  panels.forEach(function (panel) {
    const buttons = panel.querySelectorAll(".category-filter-btn");
    const reset = panel.querySelector(".reset-filters");
    if (reset) reset.addEventListener("click", function () {
      if (homeSearchInput) homeSearchInput.value = "";
      const categorySelect = document.querySelector('.category-select[data-lang="' + panel.dataset.lang + '"]');
      if (categorySelect) setCategory(panel.dataset.lang, "all");
      const all = panel.querySelector('[data-category="all"]');
      if (all) all.click();
      filterAll();
      if (homeSearchInput && homeSearchInput.offsetParent) homeSearchInput.focus();
      else if (categorySelect && categorySelect.offsetParent) categorySelect.focus();
      else document.querySelector('.category-picker[data-lang="' + panel.dataset.lang + '"] .edition-category[data-category="all"]')?.focus();
    });
    buttons.forEach(function (button) {
      button.addEventListener("click", function () {
        buttons.forEach(function (btn) { btn.classList.remove("active"); btn.setAttribute("aria-pressed", "false"); });
        button.classList.add("active");
        button.setAttribute("aria-pressed", "true");
        panel.dataset.selectedCategory = button.dataset.category;
        filterPanel(panel);
      });
    });
  });

  function setCategory(lang, category) {
    const panel = document.getElementById("panel-" + lang);
    const picker = document.querySelector('.category-picker[data-lang="' + lang + '"]');
    if (!panel || !picker) return;
    picker.querySelector("select").value = category;
    picker.querySelectorAll(".edition-category").forEach(button => {
      button.setAttribute("aria-pressed", button.dataset.category === category ? "true" : "false");
    });
    panel.dataset.selectedCategory = category;
    filterPanel(panel);
  }
  categoryPickers.forEach(picker => {
    picker.querySelector("select").addEventListener("change", event => setCategory(picker.dataset.lang, event.target.value));
    picker.querySelectorAll(".edition-category").forEach(button => button.addEventListener("click", () => setCategory(picker.dataset.lang, button.dataset.category)));
  });

  function localizeEditionChrome(lang) {
    // Keep the shared Turkish publication routes; translate edition controls to the chosen reader language.
    const english = lang === "en";
    const setText = (selector, tr, en) => document.querySelectorAll(selector).forEach(el => {
      el.textContent = english ? en : tr;
    });
    const setAttr = (selector, attr, tr, en) => document.querySelectorAll(selector).forEach(el => {
      el.setAttribute(attr, english ? en : tr);
    });
    document.documentElement.lang = lang;
    [["index.html", "Güncel", "Today"], ["archive.html", "Arşiv", "Archive"], ["search.html", "Arama", "Search"]].forEach(([href,tr,en]) => {
      setText('.nav-links a[href="' + href + '"], .tab-bar a[href="' + href + '"] span', tr, en);
    });
    setAttr(".nav-links", "aria-label", "Ana menü", "Main navigation");
    setAttr(".tab-bar", "aria-label", "Alt menü", "Bottom navigation");
    setAttr(".lang-tabs, #edition-language", "aria-label", "Haber dili", "Edition language");
    setText("#edition-search-open", "Bu bültende ara", "Search this edition");
    setAttr("#edition-search-close", "aria-label", "Aramayı kapat", "Close search");
    setAttr(".reader-utility > summary", "aria-label", "Diğer işlemler", "More actions");
    setText(".utility-subscribe", "Abone ol", "Subscribe");
    setText("#ios-install-open", "Ana ekrana ekle", "Add to Home Screen");
    const stamp = document.querySelector(".masthead-date");
    if (stamp) stamp.textContent = stamp.dataset[lang] || stamp.textContent;
    setText(".skip-link", "İçeriğe geç", "Skip to content");
    setText("#feed-title", "Haber akışı", "News feed");
    setText(".mobile-subscribe", "Abone ol", "Subscribe");
    setText(".edition-subscribe", "Bültene abone ol", "Subscribe");
    setText("#install-btn", "Uygulamayı yükle", "Install app");
    setText(".subscribe-box h2", "Günlük bülten", "Daily newsletter");
    setText(".subscribe-box h2 + p", "Günün öne çıkan haberleri e-postana gelsin.", "Get the day's top stories in your inbox.");
    setText(".subscribe-box label[for=bd-email]", "E-posta adresin", "Email address");
    setAttr("#bd-email", "placeholder", "ornek@mail.com", "you@example.com");
    setText(".subscribe-form button", "Abone ol", "Subscribe");
    setText(".subscribe-note", "Aboneliği e-postadan onaylayabilir, istediğin zaman iptal edebilirsin.", "Confirm by email and unsubscribe any time.");
    setText(".footer-inner > div:first-child", "AI Haber · RSS kaynaklarından otomatik derlenir", "AI Haber · Automatically compiled from RSS sources");
    setAttr(".ios-hint-close", "aria-label", "Kapat", "Close");
    const emptyEnglish = document.querySelector('#panel-en .edition-empty, #panel-en > .issue-cover > .empty-state');
    if (emptyEnglish) emptyEnglish.textContent = english ? "No English stories in this edition." : "Bu bültende İngilizce haber yok.";
    setAttr("#ios-install-hint", "aria-label", "Ana ekrana ekle", "Add to Home Screen");
    setText(".ios-hint-title", "Ana ekrana ekle", "Add to Home Screen");
    setText(".ios-hint-instruction", "Paylaş → Ana Ekrana Ekle", "Share → Add to Home Screen");

  }

  function showLanguage(lang) {
    if (editionLanguage) editionLanguage.value = lang;
    categoryPickers.forEach(picker => { picker.hidden = picker.dataset.lang !== lang; });
    langTabs.forEach(function (tab) {
      tab.setAttribute("aria-pressed", tab.dataset.lang === lang ? "true" : "false");
    });
    panels.forEach(function (panel) {
      if (panel.dataset.lang) panel.hidden = panel.dataset.lang !== lang;
    });
    briefs.forEach(function (brief) {
      if (!brief.closest(".lang-panel")) brief.hidden = brief.dataset.briefLang !== lang;
    });
    if (homeSearchInput) {
      const label = lang === "en" ? "Search this edition" : "Bu bültende ara";
      homeSearchInput.placeholder = label;
      homeSearchInput.lang = lang;
      const labelElement = document.querySelector('label[for="home-search-input"]');
      if (labelElement) { labelElement.textContent = label; labelElement.lang = lang; }
    }
    localizeEditionChrome(lang);
    filterAll();
    try { localStorage.setItem("newsLang", lang); } catch (e) {}
  }

  langTabs.forEach(function (tab) {
    tab.addEventListener("click", function () { showLanguage(tab.dataset.lang); });
  });

  if (editionLanguage) editionLanguage.addEventListener("change", () => showLanguage(editionLanguage.value));
  if (langTabs.length || editionLanguage) {
    let savedLang = null;
    try { savedLang = localStorage.getItem("newsLang"); } catch (e) {}
    if (["tr", "en"].includes(savedLang)) {
      showLanguage(savedLang);
    } else {
      const initialTab = document.querySelector('.lang-tab[aria-pressed="true"]');
      if (editionLanguage) showLanguage(editionLanguage.value);
      else if (initialTab) showLanguage(initialTab.dataset.lang);
    }
  }

  if (homeSearchInput) {
    homeSearchInput.addEventListener("input", filterAll);
  }

  // Arama sayfası: tüm arşivden arama
  const searchInput = document.querySelector("#search-input");
  const resultsContainer = document.querySelector("#search-results");
  const moreButton = document.querySelector("#search-more");
  const statusText = document.querySelector("#search-status");
  const langFilterButtons = document.querySelectorAll(".search-lang-btn");
  const PAGE_SIZE = 30;
  const CATEGORIES_TR = new Map([["genel", "Genel"], ["dünya", "Dünya"], ["ekonomi", "Ekonomi"], ["teknoloji", "Teknoloji"], ["gümrük", "Gümrük"], ["spor", "Spor"]]);
  const CATEGORIES_EN = new Map([
    ["genel", "General"], ["dünya", "World"], ["ekonomi", "Economy"],
    ["teknoloji", "Technology"], ["gümrük", "Customs"], ["spor", "Sports"],
  ]);
  const categoryLabel = (item) => (item.lang === "en" ? CATEGORIES_EN : CATEGORIES_TR).get(item.category) || item.category;
  const LANG_LABELS = { tr: "Türkçe", en: "İngilizce" };

  if (searchInput && resultsContainer) {
    let newsData = [];
    let currentResults = [];
    let shown = 0;
    let selectedLang = "all";
    let loadState = "loading";

    function publishedTime(item) {
      const t = Date.parse(item.published || item.fetched_at || "");
      return isNaN(t) ? 0 : t;
    }

    function sourceLine(item, link) {
      const raw = String(item.published || "");
      const hasTimezone = /(?:[+-](?!0000$)\d{4}|GMT|UTC|[+-]\d{2}:\d{2}|Z)$/i.test(raw.trim());
      const t = hasTimezone ? Date.parse(raw) : NaN;
      const source = item.source ? (link !== "#" ? '<a href="' + escapeHtml(link) + '" target="_blank" rel="noopener">' + escapeHtml(item.source) + '</a>' : escapeHtml(item.source)) : "";
      const date = Number.isFinite(t) ? new Date(t) : null;
      const lang = item.lang === "en" ? "en-GB" : "tr-TR";
      const stamp = date ? '<time datetime="' + date.toISOString() + '" title="' + escapeHtml(item.published) + '">' +
          escapeHtml(new Intl.DateTimeFormat(lang, {day:"numeric",month:"short",year:"numeric",timeZone:"Europe/Istanbul"}).format(date)) + ' · ' +
          escapeHtml(new Intl.DateTimeFormat(lang, {hour:"2-digit",minute:"2-digit",hourCycle:"h23",timeZone:"Europe/Istanbul"}).format(date)) + '</time>' : "";
      return source || stamp ? '<div class="story-provenance">' + source + stamp + '</div>' : "";
    }

    function renderMore() {
      const fragment = document.createDocumentFragment();
      currentResults.slice(shown, shown + PAGE_SIZE).forEach(function (item) {
        const card = document.createElement("article");
        card.className = "news-card";
        card.lang = item.lang === "en" ? "en" : "tr";
        let link = "#";
        try { const u = new URL(item.link); if (["http:", "https:"].includes(u.protocol)) link = u.href; } catch (e) {}
        const label = item.lang === "en" ? "Summary and sources" : "Özet ve kaynaklar";
        const sources = (item.related || []).filter(r => r.source).map(r => {
          let safe = "#"; try { const u = new URL(r.link); if (["http:","https:"].includes(u.protocol)) safe = u.href; } catch(e) {}
          return safe === "#" ? "" : '<li><a href="' + escapeHtml(safe) + '" target="_blank" rel="noopener">' + escapeHtml(r.source) + '</a></li>';
        }).join("");
        card.innerHTML =
          '<h3><a href="' + escapeHtml(link) + '" target="_blank" rel="noopener">' + escapeHtml(item.title) + "</a></h3>" + sourceLine(item, link) +
          (item.summary || sources ? '<details class="story-details"><summary aria-label="' + escapeHtml(label + ': ' + item.title) + '"><svg aria-hidden="true" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="m6 8 4 4 4-4"/></svg></summary><div class="story-detail-body"><p>' + escapeHtml(item.summary) + '</p><ul class="story-sources">' + sources + "</ul></div></details>" : "");
        fragment.appendChild(card);
      });
      resultsContainer.appendChild(fragment);
      shown = Math.min(shown + PAGE_SIZE, currentResults.length);
      if (moreButton) moreButton.hidden = shown >= currentResults.length;
    }

    function runSearch() {
      if (loadState !== "ready") return;
      const query = searchFold(searchInput.value).trim();
      currentResults = newsData.filter(function (item) {
        return (selectedLang === "all" || (item.lang || "tr") === selectedLang)
          && (!query || item._text.includes(query));
      });
      shown = 0;
      resultsContainer.innerHTML = "";
      if (statusText) {
        statusText.textContent = query
          ? currentResults.length + " sonuç bulundu"
          : "Arşivde " + currentResults.length + " haber · en yeniler önce";
      }
      if (!currentResults.length) {
        resultsContainer.innerHTML = '<p class="empty-state">Sonuç bulunamadı.</p>';
        if (query || selectedLang !== "all") {
          const reset = document.createElement("button");
          reset.type = "button";
          reset.className = "btn";
          reset.textContent = "Filtreleri temizle";
          reset.addEventListener("click", function () {
            searchInput.value = "";
            const all = document.querySelector('.search-lang-btn[data-lang="all"]');
            if (all) all.click();
            else { selectedLang = "all"; runSearch(); }
            searchInput.focus();
          });
          resultsContainer.appendChild(reset);
        }
        if (moreButton) moreButton.hidden = true;
        return;
      }
      renderMore();
    }

    function loadIndex() {
      loadState = "loading";
      if (statusText) statusText.textContent = "Arşiv yükleniyor.";
      resultsContainer.innerHTML = "";
      if (moreButton) moreButton.hidden = true;
      fetch("data/index/search-index.json")
      .then(function (response) { if (!response.ok) throw new Error("index"); return response.json(); })
      .then(function (data) {
        if (!Array.isArray(data)) throw new Error("index data");
        newsData = data
          .map(function (item) {
            item._text = searchFold([item.title, item.summary, item.category, categoryLabel(item), item.source].join(" "));
            return item;
          })
          .sort(function (a, b) { return publishedTime(b) - publishedTime(a); });
        loadState = "ready";
        runSearch();
      })
      .catch(function () {
        loadState = "error";
        if (statusText) statusText.textContent = "Arama yüklenemedi.";
        const retry = document.createElement("button");
        retry.type = "button";
        retry.className = "btn";
        retry.textContent = "Tekrar dene";
        retry.addEventListener("click", loadIndex);
        resultsContainer.replaceChildren(retry);
      });
    }
    loadIndex();

    let debounce;
    searchInput.addEventListener("input", function () {
      clearTimeout(debounce);
      debounce = setTimeout(runSearch, 150);
    });

    if (moreButton) moreButton.addEventListener("click", renderMore);

    langFilterButtons.forEach(function (button) {
      button.addEventListener("click", function () {
        langFilterButtons.forEach(function (btn) { btn.classList.remove("active"); btn.setAttribute("aria-pressed", "false"); });
        button.classList.add("active");
        button.setAttribute("aria-pressed", "true");
        selectedLang = button.dataset.lang;
        runSearch();
      });
    });
  }
});
