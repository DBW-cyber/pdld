/* FunnyKitten site — app logic
   - Album catalog is data-driven: rendered from data/albums.json.
     To add a release, append one record there. No HTML changes needed.
   - UI strings live in the I18N dictionary below (en / ja).
     Add a language by adding one more dictionary entry. */

const I18N = {
  en: {
    nav_latest: "Latest", nav_albums: "Albums", nav_listen: "Listen",
    nav_about: "About", nav_licensing: "Licensing",
    cta_spotify: "Listen on Spotify", cta_apple: "Apple Music",
    latest_eyebrow: "New Album", latest_title: "Latest release",
    albums_eyebrow: "Catalog", albums_title: "Albums",
    filter_all: "All", filter_albums: "Albums", filter_singles: "Singles",
    listen_eyebrow: "Streaming", listen_title: "Listen anywhere",
    watch_eyebrow: "Films", watch_title: "Watch",
    about_eyebrow: "About", about_title: "About FunnyKitten",
    lic_eyebrow: "Licensing & Business", lic_title: "Use this music in your space",
    lic_cta: "Contact for licensing",
    news_eyebrow: "Newsletter", news_title: "Letters from the rainy window",
    news_btn: "Notify me",
    coming: "Coming Dec 1", listen_spotify: "Listen on Spotify"
  },
  ja: {
    nav_latest: "最新作", nav_albums: "アルバム", nav_listen: "聴く",
    nav_about: "About", nav_licensing: "ライセンス",
    cta_spotify: "Spotifyで聴く", cta_apple: "Apple Music",
    latest_eyebrow: "New Album", latest_title: "最新リリース",
    albums_eyebrow: "カタログ", albums_title: "アルバム",
    filter_all: "すべて", filter_albums: "アルバム", filter_singles: "シングル",
    listen_eyebrow: "配信", listen_title: "聴ける場所",
    watch_eyebrow: "動画", watch_title: "観る",
    about_eyebrow: "About", about_title: "FunnyKittenについて",
    lic_eyebrow: "ライセンス＆ビジネス", lic_title: "あなたの空間で、この音楽を",
    lic_cta: "ライセンスの相談をする",
    news_eyebrow: "ニュースレター", news_title: "雨の窓辺からの手紙",
    news_btn: "知らせる",
    coming: "12月1日発売", listen_spotify: "Spotifyで聴く"
  }
};

let lang = "en";
function applyLang(next) {
  lang = next;
  const dict = I18N[lang];
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });
  document.getElementById("lang-toggle").textContent = lang === "en" ? "JP" : "EN";
  document.documentElement.lang = lang === "en" ? "en" : "ja";
  renderAlbums(currentFilter);
}
document.getElementById("lang-toggle").addEventListener("click", () => {
  applyLang(lang === "en" ? "ja" : "en");
});

/* ---------- album catalog ---------- */
let albums = [];
let currentFilter = "all";

function albumCard(a) {
  const card = document.createElement(a.spotify ? "a" : "div");
  card.className = "album-card" + (a.status === "upcoming" ? " is-upcoming" : "");
  if (a.spotify) {
    card.href = a.spotify;
    card.target = "_blank";
    card.rel = "noopener";
    card.setAttribute("aria-label", a.title + " — " + I18N[lang].listen_spotify);
  }
  const badge = a.status === "upcoming"
    ? '<span class="album-badge">' + I18N[lang].coming + "</span>"
    : (a.badge ? '<span class="album-badge">' + a.badge + "</span>" : "");
  const dateLabel = a.release && a.release.length > 4
    ? a.release.replace(/-/g, ".")
    : (a.release || "");
  const meta = ["FK-" + String(a.fk).padStart(3, "0"), dateLabel,
    a.type === "single" ? "Single" : ""].filter(Boolean).join(" · ");
  card.innerHTML =
    "<figure><img loading=\"lazy\" src=\"" + a.cover + "\" alt=\"" +
    a.title.replace(/"/g, "&quot;") + " — album cover\" width=\"640\" height=\"640\">" +
    badge + "</figure>" +
    '<p class="album-title">' + a.title + "</p>" +
    (a.romaji ? '<p class="album-romaji">' + a.romaji + "</p>" : "") +
    '<p class="album-meta">' + meta + "</p>";
  return card;
}

function renderAlbums(filter) {
  currentFilter = filter || "all";
  const grid = document.getElementById("album-grid");
  if (!grid) return;
  grid.innerHTML = "";
  albums
    .filter(a => currentFilter === "all" || a.type === currentFilter)
    .forEach(a => grid.appendChild(albumCard(a)));
}

document.querySelectorAll(".chip").forEach(chip => {
  chip.addEventListener("click", () => {
    document.querySelectorAll(".chip").forEach(c => c.classList.remove("is-active"));
    chip.classList.add("is-active");
    renderAlbums(chip.getAttribute("data-filter"));
  });
});

fetch("data/albums.json")
  .then(r => r.json())
  .then(data => {
    albums = data.albums || [];
    renderAlbums("all");
    /* Structured data: album list for search engines */
    const ld = {
      "@context": "https://schema.org",
      "@type": "ItemList",
      "itemListElement": albums.filter(a => a.spotify).map((a, i) => ({
        "@type": "ListItem", "position": i + 1,
        "item": {
          "@type": "MusicAlbum", "name": a.title,
          "byArtist": { "@type": "MusicGroup", "name": "FunnyKitten" },
          "url": a.spotify
        }
      }))
    };
    const s = document.createElement("script");
    s.type = "application/ld+json";
    s.textContent = JSON.stringify(ld);
    document.head.appendChild(s);
  })
  .catch(() => {
    const grid = document.getElementById("album-grid");
    if (grid) grid.innerHTML = '<p class="loading">The catalog could not be loaded. Please find every album on <a href="https://open.spotify.com/artist/1QMAgyZKFia5BhgxbnywAD">Spotify</a>.</p>';
  });

document.getElementById("year").textContent = new Date().getFullYear();
