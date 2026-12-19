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

  // Ana sayfa: arama + kategori filtresi
  const homeSearchInput = document.querySelector("#home-search-input");
  const newsCards = document.querySelectorAll(".news-card");
  const categoryButtons = document.querySelectorAll(".category-filter-btn");
  const sections = document.querySelectorAll(".category-section");
  const featured = document.querySelector("#featured");
  const noResults = document.querySelector("#no-results");

  let selectedCategory = "all";

  function filterNews() {
    const query = trLower(homeSearchInput && homeSearchInput.value).trim();
    let visibleCount = 0;

    newsCards.forEach(function (card) {
      const text = card.dataset.search || "";
      const category = card.dataset.category || "genel";
      const visible = text.includes(query)
        && (selectedCategory === "all" || category === selectedCategory);
      card.hidden = !visible;
      if (visible) visibleCount += 1;
    });

    sections.forEach(function (section) {
      section.hidden = !section.querySelector(".news-card:not([hidden])");
    });

    if (featured) featured.hidden = Boolean(query) || selectedCategory !== "all";
    if (noResults) noResults.hidden = visibleCount > 0;
  }

  if (homeSearchInput) {
    homeSearchInput.addEventListener("input", filterNews);
  }

  categoryButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      categoryButtons.forEach(function (btn) {
        btn.classList.remove("active");
      });
      button.classList.add("active");
      selectedCategory = button.dataset.category;
      filterNews();
    });
  });

  // Arama sayfası: tüm arşivden arama
  const searchInput = document.querySelector("#search-input");
  const resultsContainer = document.querySelector("#search-results");
  const moreButton = document.querySelector("#search-more");
  const statusText = document.querySelector("#search-status");
  const PAGE_SIZE = 30;

  if (searchInput && resultsContainer) {
    let newsData = [];
    let currentResults = [];
    let shown = 0;

    function publishedTime(item) {
      const t = Date.parse(item.published || item.fetched_at || "");
      return isNaN(t) ? 0 : t;
    }

    function formatDate(item) {
      const t = publishedTime(item);
      if (!t) return "";
      return new Date(t).toLocaleDateString("tr-TR", { day: "2-digit", month: "2-digit", year: "numeric" });
    }

    function renderMore() {
      const fragment = document.createDocumentFragment();
      currentResults.slice(shown, shown + PAGE_SIZE).forEach(function (item) {
        const card = document.createElement("article");
        card.className = "news-card";
        const meta = [item.source, item.category, formatDate(item)].filter(Boolean).map(escapeHtml).join(" · ");
        card.innerHTML =
          "<h3>" + escapeHtml(item.title) + "</h3>" +
          "<p>" + escapeHtml(item.summary) + "</p>" +
          '<div class="source">' + meta + "</div>" +
          '<a href="' + escapeHtml(item.link) + '" target="_blank" rel="noopener">Haberi Oku</a>';
        fragment.appendChild(card);
      });
      resultsContainer.appendChild(fragment);
      shown = Math.min(shown + PAGE_SIZE, currentResults.length);
      if (moreButton) moreButton.hidden = shown >= currentResults.length;
    }

    function runSearch() {
      const query = trLower(searchInput.value).trim();
      currentResults = query
        ? newsData.filter(function (item) { return item._text.includes(query); })
        : newsData;
      shown = 0;
      resultsContainer.innerHTML = "";
      if (statusText) {
        statusText.textContent = query
          ? currentResults.length + " sonuç bulundu"
          : "Arşivde " + newsData.length + " haber · en yeniler önce";
      }
      if (!currentResults.length) {
        resultsContainer.innerHTML = '<p class="empty-state">Sonuç bulunamadı.</p>';
        if (moreButton) moreButton.hidden = true;
        return;
      }
      renderMore();
    }

    fetch("data/index/search-index.json")
      .then(function (response) { return response.json(); })
      .then(function (data) {
        newsData = data
          .map(function (item) {
            item._text = trLower([item.title, item.summary, item.category, item.source].join(" "));
            return item;
          })
          .sort(function (a, b) { return publishedTime(b) - publishedTime(a); });
        runSearch();
      })
      .catch(function () {
        resultsContainer.innerHTML = '<p class="empty-state">Arama indeksi yüklenemedi. İnternet bağlantınızı kontrol edin.</p>';
      });

    let debounce;
    searchInput.addEventListener("input", function () {
      clearTimeout(debounce);
      debounce = setTimeout(runSearch, 150);
    });

    if (moreButton) moreButton.addEventListener("click", renderMore);
  }
});
