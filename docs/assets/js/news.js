// AI Haber — sayfa davranışları ve PWA kurulumu

// Service worker: çevrimdışı okuma ve "uygulama" olarak kurulabilme
if ("serviceWorker" in navigator) {
  window.addEventListener("load", function () {
    navigator.serviceWorker.register("sw.js").catch(function (err) {
      console.warn("Service worker kaydedilemedi:", err);
    });
  });
}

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

  // iPhone/iPad Safari'de kurulum düğmesi yok: bir kez ipucu göster
  const iosHint = document.querySelector("#ios-install-hint");
  const isIos = /iphone|ipad|ipod/i.test(navigator.userAgent);
  const isStandalone = window.navigator.standalone === true
    || window.matchMedia("(display-mode: standalone)").matches;
  let hintDismissed = false;
  try { hintDismissed = localStorage.getItem("iosHintDismissed") === "1"; } catch (e) {}
  if (iosHint && isIos && !isStandalone && !hintDismissed) {
    iosHint.hidden = false;
    iosHint.querySelector(".ios-hint-close").addEventListener("click", function () {
      iosHint.hidden = true;
      try { localStorage.setItem("iosHintDismissed", "1"); } catch (e) {}
    });
  }

  // The daily issue spine remains open on desktop; mobile readers can reveal it on demand.
  if (window.matchMedia("(max-width:46rem)").matches) {
    document.querySelectorAll(".issue-index").forEach(function (details) { details.open = false; });
  }

  // Ana sayfa: dil sekmeleri + arama + kategori filtresi
  // Her dil paneli kendi kategori düğmelerini tutar. Eski sayfalarda panel yoksa
  // tüm sayfa tek panel sayılır.
  const homeSearchInput = document.querySelector("#home-search-input");
  let panels = Array.prototype.slice.call(document.querySelectorAll(".lang-panel"));
  if (!panels.length && document.querySelector(".news-card")) {
    panels = [document.querySelector("main") || document.body];
  }
  const langTabs = document.querySelectorAll(".lang-tab");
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
      if (side) side.hidden = !side.querySelector(".digest-story:not([hidden])");
      section.hidden = (!lead || lead.hidden) && (!side || side.hidden);
      section.classList.toggle("filtered-brief", Boolean(lead && lead.hidden) || Boolean(side && side.hidden));
    });
    panel.querySelectorAll(".category-section").forEach(function (section) {
      section.hidden = !section.querySelector(".news-card:not([hidden])");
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
      const all = panel.querySelector('[data-category="all"]');
      if (all) all.click();
      filterAll();
      if (homeSearchInput) homeSearchInput.focus();
    });
    buttons.forEach(function (button) {
      button.addEventListener("click", function () {
        buttons.forEach(function (btn) { btn.classList.remove("active"); btn.setAttribute("aria-pressed", "false"); });
        button.classList.add("active");
        button.setAttribute("aria-pressed", "true");
        panel.dataset.selectedCategory = button.dataset.category;
        const index = panel.querySelector(".issue-index");
        if (index) {
          const summary = index.querySelector("summary");
          const prefix = panel.dataset.lang === "en" ? "Contents" : "İçindekiler";
          const label = button.firstChild && button.firstChild.textContent.trim();
          summary.textContent = button.dataset.category === "all" ? prefix : prefix + " · " + label;
          if (index.open && window.matchMedia("(max-width:46rem)").matches) {
            summary.focus({preventScroll:true});
            index.open = false;
          }
        }
        filterPanel(panel);
      });
    });
  });

  function showLanguage(lang) {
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
    filterAll();
    try { localStorage.setItem("newsLang", lang); } catch (e) {}
  }

  langTabs.forEach(function (tab) {
    tab.addEventListener("click", function () { showLanguage(tab.dataset.lang); });
  });

  if (langTabs.length) {
    let savedLang = null;
    try { savedLang = localStorage.getItem("newsLang"); } catch (e) {}
    if (["tr", "en"].includes(savedLang)) {
      showLanguage(savedLang);
    } else {
      const initialTab = document.querySelector('.lang-tab[aria-pressed="true"]');
      if (initialTab) showLanguage(initialTab.dataset.lang);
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

    function formatDate(item) {
      const t = publishedTime(item);
      if (!t) return "";
      return new Date(t).toLocaleDateString("tr-TR", { day: "2-digit", month: "2-digit", year: "numeric", timeZone: "Europe/Istanbul" });
    }

    function renderMore() {
      const fragment = document.createDocumentFragment();
      currentResults.slice(shown, shown + PAGE_SIZE).forEach(function (item) {
        const card = document.createElement("article");
        card.className = "news-card";
        card.lang = item.lang === "en" ? "en" : "tr";
        let link = "#";
        try { const u = new URL(item.link); if (["http:", "https:"].includes(u.protocol)) link = u.href; } catch (e) {}
        const langLabel = item.lang === "en" ? "English" : "";
        const meta = [item.source, categoryLabel(item), langLabel, formatDate(item)].filter(Boolean).map(escapeHtml).join(" · ");
        card.innerHTML =
          '<div class="source">' + meta + "</div>" +
          '<h3><a href="' + escapeHtml(link) + '" target="_blank" rel="noopener">' + escapeHtml(item.title) + "</a></h3>" +
          "<p>" + escapeHtml(item.summary) + "</p>";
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
