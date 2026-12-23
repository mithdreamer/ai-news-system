from services.page_shell import page_head, site_nav, site_footer, page_end


def generate_search_page():
    return page_head("Haber arama", "search.html", "Geçmiş Türkçe ve İngilizce haberlerde başlık, konu veya kaynak arayın.") + site_nav("search") + """
<main id="content" class="site-wrapper" tabindex="-1">
    <section class="hero hero-small">
        <h1>Haber arama</h1>
        <div class="search-box">
            <svg class="search-icon" aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="10.5" cy="10.5" r="6"/><path d="m15 15 5 5"/></svg>
            <label class="sr-only" for="search-input">Tüm bültenlerde ara</label>
            <input type="search" id="search-input" placeholder="Başlık, konu veya kaynak ara">
        </div>
    </section>
    <div class="category-filters" role="group" aria-label="Haber dili">
        <button type="button" aria-pressed="true" class="category-filter-btn search-lang-btn active" data-lang="all">Tümü</button>
        <button type="button" aria-pressed="false" class="category-filter-btn search-lang-btn" data-lang="tr">Türkçe</button>
        <button type="button" aria-pressed="false" class="category-filter-btn search-lang-btn" data-lang="en">İngilizce</button>
    </div>
    <p id="search-status" class="results-meta" role="status">Arşiv yükleniyor.</p>
    <div id="search-results"></div>
    <button type="button" id="search-more" class="btn btn-secondary" hidden>Daha fazla göster</button>
""" + site_footer() + "</main>\n" + page_end()
