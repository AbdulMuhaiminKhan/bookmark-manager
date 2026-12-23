// Browser stand-in for the Django app: same pages and rules, with localStorage in place of PostgreSQL.
const $ = id => document.getElementById(id);
const KEY = "bookmark-manager-demo", CACHE_MS = 60000;

const SAMPLES = [
  ["https://docs.djangoproject.com/en/5.2/topics/cache/", "Django cache framework", true, 1],
  ["https://nginx.org/en/docs/http/load_balancing.html", "Load balancing with nginx", false, 3],
  ["https://www.postgresql.org/docs/current/indexes.html", "How PostgreSQL indexes work", true, 6],
  ["https://kubernetes.io/docs/concepts/workloads/controllers/deployment/", "Kubernetes deployments", false, 9],
].map(([url, title, favorite, days], i) => ({ id: i + 1, url, title, favorite, created: Date.now() - days * 864e5 }));

let marks = SAMPLES;
try { marks = JSON.parse(localStorage.getItem(KEY)) || SAMPLES; } catch { /* storage blocked: keep the samples */ }
const store = () => { try { localStorage.setItem(KEY, JSON.stringify(marks)); } catch { /* this visit only */ } };

let query = "", onlyFavorites = false, editing = null, cachedUntil = 0;

function explain(did, parts) {
  $("did").textContent = did;
  for (const item of $("trip").children) {
    const text = parts[item.dataset.part];
    item.classList.toggle("used", Boolean(text));
    item.querySelector("p").textContent = text || "Not needed this time.";
  }
}

function explainRead(did) {
  const parts = { nginx: "Takes the request and hands it to one of three Django workers." };
  if (query || onlyFavorites) {
    parts.django = "Builds a filtered query. Only the full list is cached.";
    parts.postgres = query ? "Looks for the words in every title and address." : "Returns the rows marked as favorite.";
  } else if (Date.now() < cachedUntil) {
    parts.django = "Asks the cache first and finds the list there.";
    parts.redis = "Returns the saved list, so the database can rest.";
  } else {
    parts.django = "Asks the cache first, finds nothing, then asks the database.";
    parts.redis = "Has no list yet. Keeps the new one for 60 seconds.";
    parts.postgres = "Returns every bookmark, newest first.";
    cachedUntil = Date.now() + CACHE_MS;
  }
  explain(did, parts);
}

function explainWrite(did, database) {
  cachedUntil = 0;
  explain(did, {
    nginx: "Takes the form and hands it to one of three Django workers.",
    django: "Checks the form and its security token, then saves.",
    redis: "Throws the old list away, so nobody sees a stale page.",
    postgres: database,
  });
}

function make(tag, props, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

function render() {
  const words = query.toLowerCase();
  const shown = marks
    .filter(m => (!onlyFavorites || m.favorite) && (m.title + "\n" + m.url).toLowerCase().includes(words))
    .sort((a, b) => b.created - a.created);
  $("marks").replaceChildren(...shown.map(m => {
    const flag = make("button", { className: "flag", type: "button", ariaLabel: "Favorite: " + m.title });
    flag.setAttribute("aria-pressed", m.favorite);
    flag.onclick = () => {
      m.favorite = !m.favorite;
      store();
      render();
      explainWrite(m.favorite ? "Adding a favorite" : "Removing a favorite", "Updates one column in one row.");
      document.querySelectorAll(".flag")[shown.indexOf(m)]?.focus({ preventScroll: true });
    };
    const edit = make("button", { className: "plain", type: "button", textContent: "Edit", ariaLabel: "Edit " + m.title });
    edit.onclick = () => startEditing(m);
    const remove = make("button", { className: "plain", type: "button", textContent: "Delete", ariaLabel: "Delete " + m.title });
    remove.onclick = () => {
      if (remove.textContent === "Delete") {
        remove.textContent = "Really delete?";
        remove.onblur = () => { remove.textContent = "Delete"; };
        return;
      }
      marks = marks.filter(other => other !== m);
      if (editing === m) startEditing(null);
      store();
      render();
      explainWrite("Deleting a bookmark", "Removes one row.");
    };
    const date = new Date(m.created).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
    return make("li", {},
      make("div", { className: "flagbox" }, flag),
      make("div", { className: "what" },
        make("a", { href: m.url, target: "_blank", rel: "noopener noreferrer", textContent: m.title }),
        make("p", { textContent: `${new URL(m.url).hostname.replace(/^www\./, "")}, saved ${date}` })),
      make("div", { className: "acts" }, edit, remove));
  }));
  $("empty").hidden = shown.length > 0;
  $("empty").textContent = query ? `Nothing matches “${query}”. Try part of the address instead.`
    : onlyFavorites ? "No favorites yet. Pull a ribbon next to any bookmark to add one."
    : "No bookmarks yet. Paste an address on the cover to save your first.";
}

function startEditing(mark) {
  editing = mark;
  const form = $("form");
  form.reset();
  if (mark) {
    form.url.value = mark.url;
    form.elements.title.value = mark.title;
    form.elements.title.focus();
  }
  $("save").textContent = mark ? "Save changes" : "Save bookmark";
  $("cancel").hidden = !mark;
}

$("form").addEventListener("submit", e => {
  e.preventDefault();
  const url = e.target.url.value.trim(), title = e.target.elements.title.value.trim();
  if (!/^https?:\/\//i.test(url)) {
    e.target.url.setCustomValidity("Start the address with http:// or https://");
    e.target.url.reportValidity();
    return;
  }
  if (!title) return;
  if (editing) Object.assign(editing, { url, title });
  else marks.push({ id: Date.now(), url, title, favorite: false, created: Date.now() });
  const wasEditing = editing;
  startEditing(null);
  store();
  render();
  explainWrite(wasEditing ? "Editing a bookmark" : "Saving a bookmark", wasEditing ? "Updates one row." : "Adds one row.");
});
$("form").url.addEventListener("input", e => e.target.setCustomValidity(""));
$("cancel").onclick = () => startEditing(null);

$("search").addEventListener("submit", e => {
  e.preventDefault();
  query = e.target.q.value.trim();
  render();
  explainRead(query ? `Searching for “${query}”` : "Opening the list");
});
$("search").q.addEventListener("search", e => { if (!e.target.value && query) $("search").requestSubmit(); });

document.querySelector(".tabs").addEventListener("click", e => {
  const tab = e.target.closest("a");
  if (!tab) return;
  e.preventDefault();
  onlyFavorites = tab.hash === "#favorites";
  document.querySelectorAll(".tabs a").forEach(a => a === tab ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  render();
  explainRead(onlyFavorites ? "Opening your favorites" : "Opening the list");
});

render();
explainRead("Opening the list");
