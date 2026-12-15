"use strict";
/* FileSearch front-end: vanilla JS, no dependencies. */

// ---------------------------------------------------------------- i18n
const I18N = {
  en: {
    title: "FileSearch", subtitle: "Search names and contents of every file — English & Persian", theme: "Theme",
    s_where: "Where", s_what: "What", s_mods: "File readers",
    folder: "Folder", browse: "Browse…", recursive: "Include sub-folders", skip_hidden: "Skip hidden & junk folders",
    keywords: "Keywords — one per line, regex supported",
    kw_ph: "support\nپشتیبانی\ninvoice\\s*\\d+\nفاکتور|صورتحساب",
    mode: "Match as", m_regex: "Regular expression", m_plain: "Plain text", m_word: "Whole word",
    logic: "Combine", l_any: "Any keyword", l_all: "All keywords in a file",
    ignore_case: "Ignore case", persian_norm: "Persian / Arabic normalisation",
    persian_norm_h: "ی = ي · ک = ك · ۱۲۳ = ١٢٣ = 123 · ignores diacritics and ZWNJ",
    search_names: "Search file and folder names", search_content: "Search file contents",
    sniff: "Read unknown extensions if they look like text",
    all: "Select all", none: "None", ocr_langs: "OCR languages (e.g. fas+eng)", advanced: "Advanced",
    ext_filter: "Only these extensions (comma separated)", max_hits: "Max matches per file",
    max_size: "Max file size (MB)", max_sec: "Time limit per file (s)", workers: "Parallel workers",
    search: "Search", cancel: "Cancel", cancel2: "Cancel",
    filter_ph: "Filter results…", sort_found: "Found order", sort_path: "Path", sort_hits: "Most matches", sort_new: "Newest",
    expand: "Expand all", collapse: "Collapse all", export: "Export CSV",
    welcome_t: "Pick a folder and enter keywords",
    welcome_s: "Every file type has its own reader: text, JSON, CSV, Excel, Word, PowerPoint, OpenDocument, PDF, Access, SQLite and image OCR.",
    d_empty: "Click a match to see its full content, location and context.",
    pick_folder: "Choose a folder", use_folder: "Use this folder", warnings: "Warnings",
    d_matched: "Matched text", d_context: "Context", d_preview: "Preview", d_open: "Open file", d_dl: "Download",
    d_copy: "Copy path", d_copied: "Copied", d_showpage: "Show page preview",
    alt_info: "Matched using {how} — this PDF stores Persian text in visual order.",
    st_scanning: "Scanning", st_enum: "Listing files…", st_done: "Done", st_cancel: "Cancelled", st_error: "Error",
    files: "files", matches: "matches", with_matches: "files with matches", sec: "s",
    none_found: "No matches found.", limit: "Result limit reached — refine your keywords.",
    more_hits: "Show {n} more", skipped: "Skipped", truncated: "More matches in this file are not shown.",
    ocr_nofas: "Persian OCR data (fas) is not installed, so Arabic + English is used. Run get_persian_ocr.py once to add it.",
    ocr_missing: "Tesseract OCR is not installed.", unavailable: "unavailable", slow: "slow",
    dir_badge: "DIR", err_path: "Enter a folder path.", up: "↑ parent folder", of: "of",
    loc_page: "Page", loc_slide: "Slide", loc_sheet: "Sheet", loc_table: "Table", loc_row: "Row", loc_column: "Column",
    loc_cell: "Cell", loc_field: "Field", loc_line: "Line", loc_paragraph: "Paragraph", loc_section: "Section",
    loc_path: "Path", loc_shape: "Shape", loc_frame: "Frame", loc_property: "Property", loc_author: "Author", loc_note: "Note",
    part_: { "file name": "File name", "folder name": "Folder name", header: "Header", "sheet name": "Sheet name",
      "table name": "Table name", "field name": "Field name", key: "Key", value: "Value" },
    area_: { metadata: "Metadata", header: "Page header", footer: "Page footer", footnote: "Footnote", endnote: "Endnote",
      comment: "Comment", "text box": "Text box", "speaker notes": "Speaker notes", ocr: "OCR", text: "Text",
      "raw strings (approximate)": "Raw strings (approximate)" },
    hidden_: "Hidden sheet",
  },
  fa: {
    title: "جستجوگر فایل", subtitle: "جستجو در نام و محتوای همهٔ فایل‌ها — فارسی و انگلیسی", theme: "پوسته",
    s_where: "مکان", s_what: "جستجو برای", s_mods: "ماژول‌های خواندن فایل",
    folder: "پوشه", browse: "مرور…", recursive: "شامل زیرپوشه‌ها", skip_hidden: "رد کردن پوشه‌های مخفی و بی‌اهمیت",
    keywords: "کلیدواژه‌ها — هر خط یکی، عبارت منظم پشتیبانی می‌شود",
    kw_ph: "پشتیبانی\nsupport\nفاکتور\\s*\\d+\ninvoice|صورتحساب",
    mode: "نوع تطبیق", m_regex: "عبارت منظم (Regex)", m_plain: "متن ساده", m_word: "کلمهٔ کامل",
    logic: "ترکیب", l_any: "هر کلیدواژه", l_all: "همهٔ کلیدواژه‌ها در یک فایل",
    ignore_case: "نادیده گرفتن حروف بزرگ و کوچک", persian_norm: "یکسان‌سازی فارسی / عربی",
    persian_norm_h: "ی = ي ، ک = ك ، ۱۲۳ = ١٢٣ = 123 ، نادیده گرفتن اعراب و نیم‌فاصله",
    search_names: "جستجو در نام فایل‌ها و پوشه‌ها", search_content: "جستجو در محتوای فایل‌ها",
    sniff: "خواندن پسوندهای ناشناخته در صورت متنی بودن",
    all: "انتخاب همه", none: "هیچ‌کدام", ocr_langs: "زبان‌های OCR (مثلاً fas+eng)", advanced: "تنظیمات پیشرفته",
    ext_filter: "فقط این پسوندها (با ویرگول جدا کنید)", max_hits: "حداکثر نتیجه در هر فایل",
    max_size: "حداکثر اندازهٔ فایل (مگابایت)", max_sec: "محدودیت زمان هر فایل (ثانیه)", workers: "تعداد پردازش موازی",
    search: "جستجو", cancel: "توقف", cancel2: "انصراف",
    filter_ph: "فیلتر نتایج…", sort_found: "ترتیب یافته‌شدن", sort_path: "مسیر", sort_hits: "بیشترین نتیجه", sort_new: "جدیدترین",
    expand: "باز کردن همه", collapse: "بستن همه", export: "خروجی CSV",
    welcome_t: "یک پوشه و کلیدواژه وارد کنید",
    welcome_s: "برای هر نوع فایل یک ماژول جداگانه وجود دارد: متن، JSON، CSV، اکسل، ورد، پاورپوینت، اوپن‌داکیومنت، PDF، اکسس، SQLite و OCR تصویر.",
    d_empty: "روی یک نتیجه کلیک کنید تا محتوای کامل، موقعیت و متن اطراف آن را ببینید.",
    pick_folder: "انتخاب پوشه", use_folder: "استفاده از این پوشه", warnings: "هشدارها",
    d_matched: "متن یافت‌شده", d_context: "متن اطراف", d_preview: "پیش‌نمایش", d_open: "باز کردن فایل", d_dl: "دانلود",
    d_copy: "کپی مسیر", d_copied: "کپی شد", d_showpage: "نمایش پیش‌نمایش صفحه",
    alt_info: "تطبیق با {how} انجام شد — این PDF متن فارسی را به‌صورت بصری ذخیره کرده است.",
    st_scanning: "در حال جستجو", st_enum: "در حال فهرست‌کردن فایل‌ها…", st_done: "پایان", st_cancel: "متوقف شد", st_error: "خطا",
    files: "فایل", matches: "مورد", with_matches: "فایل دارای نتیجه", sec: "ثانیه",
    none_found: "موردی یافت نشد.", limit: "به سقف نتایج رسید — کلیدواژه‌ها را دقیق‌تر کنید.",
    more_hits: "نمایش {n} مورد دیگر", skipped: "ردشده", truncated: "موارد بیشتری در این فایل نمایش داده نشد.",
    ocr_nofas: "داده‌های OCR فارسی (fas) نصب نیست و از عربی + انگلیسی استفاده می‌شود. برای افزودن آن یک بار get_persian_ocr.py را اجرا کنید.",
    ocr_missing: "Tesseract OCR نصب نیست.", unavailable: "در دسترس نیست", slow: "کند",
    dir_badge: "پوشه", err_path: "مسیر پوشه را وارد کنید.", up: "↑ پوشهٔ بالاتر", of: "از",
    loc_page: "صفحه", loc_slide: "اسلاید", loc_sheet: "برگه", loc_table: "جدول", loc_row: "ردیف", loc_column: "ستون",
    loc_cell: "سلول", loc_field: "فیلد", loc_line: "خط", loc_paragraph: "بند", loc_section: "بخش",
    loc_path: "مسیر", loc_shape: "شکل", loc_frame: "فریم", loc_property: "ویژگی", loc_author: "نویسنده", loc_note: "یادداشت",
    part_: { "file name": "نام فایل", "folder name": "نام پوشه", header: "سرستون", "sheet name": "نام برگه",
      "table name": "نام جدول", "field name": "نام فیلد", key: "کلید", value: "مقدار" },
    area_: { metadata: "فراداده", header: "سرصفحه", footer: "پاصفحه", footnote: "پانویس", endnote: "یادداشت پایانی",
      comment: "نظر", "text box": "کادر متن", "speaker notes": "یادداشت‌های ارائه", ocr: "OCR", text: "متن",
      "raw strings (approximate)": "رشته‌های خام (تقریبی)" },
    hidden_: "برگهٔ مخفی",
  },
};

const LOC_ORDER = ["area", "part", "hidden", "page", "slide", "sheet", "table", "section", "paragraph", "frame", "line",
  "row", "column", "cell", "field", "shape", "path", "property", "author", "note"];
const NUMERIC = new Set(["page", "slide", "table", "paragraph", "frame", "line", "row", "column"]);
const HUES = [50, 205, 135, 320, 18, 175, 265, 85, 350, 230, 110, 30, 290, 155, 0, 60, 195, 250, 340, 120, 40, 280, 165, 10];
const BADGE_HUE = { text: 210, json: 40, csv: 150, excel: 140, word: 215, powerpoint: 18, odf: 270, rtf: 190, pdf: 4,
  access: 335, sqlite: 295, ocr: 172, folder: 45 };
const FIELDS = ["path", "keywords", "mode", "logic", "ignore_case", "persian_norm", "search_names", "search_content",
  "sniff_unknown", "recursive", "skip_hidden", "extensions", "max_hits", "max_size_mb", "max_seconds", "workers", "ocr_langs"];

// ---------------------------------------------------------------- state
const S = {
  lang: "en", readers: [], meta: {}, jobId: null, running: false, results: [], byId: {}, view: [], rendered: 0,
  next: 0, sel: null, kwFilter: new Set(), readerFilter: new Set(), shown: {}, open: {}, defOpen: 12, keywords: [],
  lastSnap: null, cards: new Map(), timer: null, runId: 0,
};
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const store = {
  get(k, d) { try { const v = localStorage.getItem("fs." + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem("fs." + k, JSON.stringify(v)); } catch (e) { /* ignore */ } },
};
const T = (k, vars) => {
  let s = I18N[S.lang][k] ?? I18N.en[k] ?? k;
  if (vars) for (const [a, b] of Object.entries(vars)) s = s.replace("{" + a + "}", b);
  return s;
};
const nf = () => new Intl.NumberFormat(S.lang === "fa" ? "fa-IR" : "en-US", { useGrouping: false });
const nfg = () => new Intl.NumberFormat(S.lang === "fa" ? "fa-IR" : "en-US");
const hue = k => HUES[k % HUES.length];

function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  if (props) for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "text") e.textContent = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "style") e.style.cssText = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat(Infinity)) if (c != null && c !== false) e.append(c);
  return e;
}
const fill = (el, ...kids) => el.replaceChildren(...kids.flat(Infinity).filter(c => c != null && c !== false));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const fmtSize = n => n < 1024 ? n + " B" : n < 1048576 ? (n / 1024).toFixed(1) + " KB" : n < 1073741824 ? (n / 1048576).toFixed(1) + " MB" : (n / 1073741824).toFixed(2) + " GB";

// ---------------------------------------------------------------- highlighting
/** DocumentFragment of `cps` (array of code points) with <mark> around spans [s,e,k]. */
function frag(cps, spans) {
  const f = document.createDocumentFragment();
  let pos = 0;
  for (const [s, e, k] of spans) {
    if (s < pos || s >= cps.length) continue;
    if (s > pos) f.append(cps.slice(pos, s).join(""));
    const m = h("mark", { text: cps.slice(s, Math.min(e, cps.length)).join("") });
    m.style.setProperty("--h", hue(k));
    f.append(m);
    pos = Math.min(e, cps.length);
  }
  if (pos < cps.length) f.append(cps.slice(pos).join(""));
  return f;
}
function snippet(text, spans, width = 200) {
  const cps = Array.from(text).map(c => c === "\n" ? "⏎" : c === "\t" ? " " : c);
  if (cps.length <= width) return { cps, spans, l: false, r: false };
  const first = spans.length ? spans[0][0] : 0;
  let start = Math.max(0, first - Math.floor(width * 0.3));
  let end = Math.min(cps.length, start + width);
  if (spans.length && spans[0][1] > end) { end = Math.min(cps.length, spans[0][1] + 20); start = Math.max(0, end - width); }
  const out = [];
  for (const [s, e, k] of spans) if (e > start && s < end) out.push([Math.max(s, start) - start, Math.min(e, end) - start, k]);
  return { cps: cps.slice(start, end), spans: out, l: start > 0, r: end < cps.length };
}

// ---------------------------------------------------------------- location chips
function chipFor(key, val, big) {
  const L = I18N[S.lang];
  if (key === "part") return h("span", { class: "chip part" + (big ? " big" : "") }, h("b", { text: L.part_[val] || val }));
  if (key === "area") return h("span", { class: "chip part" + (big ? " big" : "") }, h("b", { text: L.area_[val] || val }));
  if (key === "hidden") return h("span", { class: "chip part" + (big ? " big" : "") }, h("b", { text: L.hidden_ }));
  let v = val;
  if (NUMERIC.has(key) && typeof val === "number") v = nf().format(val);
  return h("span", { class: "chip" + (big ? " big" : "") }, h("i", { text: T("loc_" + key) }), h("b", { dir: "auto", text: String(v) }));
}
function locChips(hit, big) {
  const loc = hit.loc || {};
  const keys = Object.keys(loc).sort((a, b) => (LOC_ORDER.indexOf(a) + 99) % 99 - (LOC_ORDER.indexOf(b) + 99) % 99);
  return h("div", { class: "locs" }, keys.map(k => chipFor(k, loc[k], big)));
}

// ---------------------------------------------------------------- results list
const listEl = () => $("#list");
function visibleHitIdx(res) {
  const out = [];
  res.hits.forEach((hit, i) => {
    if (S.kwFilter.size && !hit.s.some(s => S.kwFilter.has(s[2]))) return;
    out.push(i);
  });
  return out;
}
function fileVisible(res) {
  if (S.readerFilter.size && !S.readerFilter.has(res.folder ? "folder" : (res.reader || "name"))) return false;
  if (!visibleHitIdx(res).length) return false;
  const q = ($("#rfilter").value || "").trim().toLowerCase();
  if (q && !(res.path.toLowerCase().includes(q) || res.hits.some(x => x.t.toLowerCase().includes(q)))) return false;
  return true;
}
function computeView() {
  let v = S.results.filter(fileVisible);
  const sort = $("#rsort").value;
  if (sort === "path") v.sort((a, b) => a.path.localeCompare(b.path));
  else if (sort === "hits") v.sort((a, b) => b.hits.length - a.hits.length);
  else if (sort === "mtime") v.sort((a, b) => b.mtime.localeCompare(a.mtime));
  S.view = v;
}
function readerLabel(key) {
  const r = S.readers.find(x => x.key === key);
  return r ? (S.lang === "fa" ? r.label_fa : r.label) : key;
}
function fileEl(res, idx) {
  const nameHit = res.hits.find(x => x.loc && x.loc.part === (res.folder ? "folder name" : "file name"));
  const nameNode = nameHit ? frag(Array.from(nameHit.t), nameHit.s) : res.name;
  const isOpen = S.open[res.id] ?? (idx < S.defOpen);
  const vis = visibleHitIdx(res);
  const dots = h("span", { class: "dots" });
  res.kw.forEach((n, k) => { if (n) { const i = h("i", { title: S.keywords[k] || "" }); i.style.setProperty("--h", hue(k)); dots.append(i); } });
  const badge = h("span", { class: "badge", text: res.folder ? T("dir_badge") : (res.ext || "—") });
  badge.style.setProperty("--bh", BADGE_HUE[res.folder ? "folder" : res.reader] ?? 220);
  const ul = h("ul", { class: "hits" });
  const card = h("div", { class: "file" + (isOpen ? " open" : ""), "data-f": res.id },
    h("div", { class: "fhead", onclick: () => { const o = !card.classList.contains("open"); card.classList.toggle("open", o); S.open[res.id] = o; } },
      h("span", { class: "chev" }, "▸"),
      badge,
      h("div", { class: "fmeta" }, h("div", { class: "fname", dir: "auto" }, nameNode), h("div", { class: "fpath", text: res.dir, title: res.path })),
      h("div", { class: "fstat" },
        h("span", {}, h("span", { class: "count", text: nfg().format(vis.length) + (res.truncated ? "+" : "") }), " ", dots),
        res.folder ? null : h("span", { class: "meta" },
          h("span", { dir: "ltr", text: fmtSize(res.size) }), h("span", { dir: "ltr", text: res.mtime }),
          res.reader ? h("span", { dir: "auto", text: readerLabel(res.reader) }) : null))),
    ul);
  fillHits(ul, res, vis);
  return card;
}
function fillHits(ul, res, vis) {
  const limit = S.shown[res.id] || 6;
  ul.replaceChildren();
  for (const i of vis.slice(0, limit)) ul.append(hitEl(res, i));
  if (vis.length > limit) {
    const n = Math.min(50, vis.length - limit);
    ul.append(h("li", { class: "more", text: T("more_hits", { n: nfg().format(vis.length - limit) }), onclick: () => { S.shown[res.id] = limit + 50; fillHits(ul, res, vis); } }));
  } else if (res.truncated) ul.append(h("li", { class: "more", style: "color:var(--muted);cursor:default", text: T("truncated") }));
  if (S.sel && S.sel.fid === res.id) markSel();
}
function hitEl(res, hi) {
  const hit = res.hits[hi];
  const sn = snippet(hit.t, hit.s);
  return h("li", { class: "hit", "data-f": res.id, "data-h": hi, onclick: () => select(res.id, hi) },
    locChips(hit, false),
    h("div", { class: "snip", dir: "auto" }, sn.l ? h("span", { class: "ell", text: "… " }) : null, frag(sn.cps, sn.spans), sn.r ? h("span", { class: "ell", text: " …" }) : null));
}
function renderChunk() {
  const list = listEl();
  const end = Math.min(S.view.length, S.rendered + 60);
  for (let i = S.rendered; i < end; i++) { const c = fileEl(S.view[i], i); S.cards.set(S.view[i].id, c); list.append(c); }
  S.rendered = end;
}
function renderResults() {
  computeView();
  S.rendered = 0; S.cards.clear();
  listEl().replaceChildren();
  renderChunk();
  $("#welcome").hidden = S.results.length > 0 || S.running || !!S.lastSnap;
  updateEmpty();
}
function appendResults(newOnes) {
  const filtering = S.kwFilter.size || S.readerFilter.size || ($("#rfilter").value || "").trim() || $("#rsort").value !== "found";
  if (filtering) { renderResults(); return; }
  const before = S.view.length;
  S.view.push(...newOnes);
  if (S.rendered === before) renderChunk();   // everything so far is on screen: show the new cards too
  updateEmpty();
}
function updateEmpty() {
  let e = $("#noneFound");
  const show = !S.running && S.lastSnap && !S.view.length && !S.lastSnap.error;
  if (show && !e) listEl().after(h("div", { class: "empty", id: "noneFound" }, h("big", { text: T("none_found") })));
  if (!show && e) e.remove();
}
const io = new IntersectionObserver(es => {
  if (es[0].isIntersecting && S.rendered < S.view.length) {
    renderChunk();
    const s = $("#sentinel"); io.unobserve(s); io.observe(s);   // re-check: may still be in view
  }
}, { rootMargin: "800px" });

// ---------------------------------------------------------------- selection + detail
function ensureRendered(fid) {
  while (!S.cards.has(fid) && S.rendered < S.view.length) renderChunk();
}
function markSel() {
  $$("li.hit.sel").forEach(x => x.classList.remove("sel"));
  if (!S.sel) return;
  const li = $(`li.hit[data-f="${S.sel.fid}"][data-h="${S.sel.hi}"]`);
  if (li) li.classList.add("sel");
  return li;
}
function select(fid, hi) {
  S.sel = { fid, hi };
  ensureRendered(fid);
  const card = S.cards.get(fid);
  if (card) {
    if (!card.classList.contains("open")) { card.classList.add("open"); S.open[fid] = true; }
    const res = S.byId[fid];
    const vis = visibleHitIdx(res);
    if (vis.indexOf(hi) >= (S.shown[fid] || 6)) { S.shown[fid] = vis.indexOf(hi) + 1; fillHits($("ul.hits", card), res, vis); }
  }
  const li = markSel();
  if (li) li.scrollIntoView({ block: "nearest" });
  renderDetail();
}
function step(delta) {
  if (!S.view.length) return;
  if (!S.sel) { const r = S.view[0]; const v = visibleHitIdx(r); if (v.length) select(r.id, v[0]); return; }
  let vi = S.view.findIndex(r => r.id === S.sel.fid);
  if (vi < 0) return;
  let res = S.view[vi], vis = visibleHitIdx(res), pos = vis.indexOf(S.sel.hi) + delta;
  for (;;) {
    if (pos >= 0 && pos < vis.length) { select(res.id, vis[pos]); return; }
    vi += delta;
    if (vi < 0 || vi >= S.view.length) return;
    res = S.view[vi]; vis = visibleHitIdx(res); pos = delta > 0 ? 0 : vis.length - 1;
  }
}
function copyText(s) {
  const done = () => { const b = $("#copybtn"); if (b) { const old = b.textContent; b.textContent = T("d_copied"); setTimeout(() => (b.textContent = old), 1200); } };
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(s).then(done, () => { });
  else { const t = h("textarea", { style: "position:fixed;opacity:0" }); t.value = s; document.body.append(t); t.select(); try { document.execCommand("copy"); done(); } catch (e) { /* ignore */ } t.remove(); }
}
function previewSrc(res, hit) {
  const q = new URLSearchParams({ page: hit.loc.page || 1, frame: hit.loc.frame || 1, w: 1400 });
  return `/api/preview/${S.jobId}/${res.id}?${q}`;
}
function previewEl(res, hit) {
  const wrap = h("div", { class: "pv" });
  const img = h("img", { src: previewSrc(res, hit), alt: "", loading: "lazy" });
  wrap.append(img);
  if (hit.bbox && hit.img) {
    const [x, y, w, hh] = hit.bbox, [W, H] = hit.img, pad = 4;
    const box = h("div", { class: "box" });
    box.style.cssText = `left:${(Math.max(0, x - pad) / W) * 100}%;top:${(Math.max(0, y - pad) / H) * 100}%;width:${((w + pad * 2) / W) * 100}%;height:${((hh + pad * 2) / H) * 100}%`;
    wrap.append(box);
  }
  return wrap;
}
function renderDetail() {
  const dc = $("#dcontent");
  if (!S.sel) { dc.hidden = true; $("#dempty").hidden = false; return; }
  const res = S.byId[S.sel.fid], hit = res.hits[S.sel.hi];
  $("#dempty").hidden = true; dc.hidden = false;
  const vis = visibleHitIdx(res);
  const nameHit = res.hits.find(x => x.loc && x.loc.part === "file name");
  const file = `/api/file/${S.jobId}/${res.id}`;
  const head = h("div", { class: "dhead" },
    h("h2", { dir: "auto" }, nameHit ? frag(Array.from(nameHit.t), nameHit.s) : res.name),
    h("div", { class: "path", text: res.path }),
    h("div", { style: "margin-top:8px" }, locChips(hit, true)),
    h("div", { class: "actions" },
      res.folder ? null : h("a", { class: "btn sm", href: file, target: "_blank", rel: "noopener", text: T("d_open") }),
      res.folder ? null : h("a", { class: "btn sm", href: file + "?dl=1", text: T("d_dl") }),
      h("button", { class: "btn sm", id: "copybtn", type: "button", text: T("d_copy"), onclick: () => copyText(res.path) }),
      h("div", { class: "nav" },
        h("button", { class: "btn sm", type: "button", text: "↑", title: "k", onclick: () => step(-1) }),
        h("span", { text: `${nf().format(vis.indexOf(S.sel.hi) + 1)} ${T("of")} ${nf().format(vis.length)}` }),
        h("button", { class: "btn sm", type: "button", text: "↓", title: "j", onclick: () => step(1) }))));
  const body = h("div", { class: "dbody" });
  const cps = Array.from(hit.t);
  const full = h("div", { class: "full", dir: "auto" }, hit.cl ? "… " : null, frag(cps, hit.s), hit.cr ? " …" : null);
  const sec1 = h("div", {}, h("h4", { text: T("d_matched") }), full);
  if (hit.alt) sec1.append(h("div", { class: "info", text: T("alt_info", { how: hit.alt }) }));
  body.append(sec1);
  if (hit.ctx && hit.ctx.length) {
    const tb = h("table", { class: "ctx" });
    for (const c of hit.ctx) {
      tb.append(h("tr", { class: c.hit ? "hit" : "" },
        h("td", { class: "l", text: c.l }),
        h("td", { class: "t", dir: "auto" }, c.cl ? "… " : null, frag(Array.from(c.t), c.s), c.cr ? " …" : null)));
    }
    body.append(h("div", {}, h("h4", { text: T("d_context") }), tb));
  }
  const canPrev = !res.folder && ((hit.bbox && hit.img) || res.reader === "ocr" || res.ext === "pdf");
  if (canPrev) {
    const holder = h("div", {});
    if (hit.bbox || res.reader === "ocr") holder.append(previewEl(res, hit));
    else holder.append(h("button", { class: "btn sm", type: "button", text: T("d_showpage") + (hit.loc.page ? " " + nf().format(hit.loc.page) : ""), onclick: e => e.currentTarget.replaceWith(previewEl(res, hit)) }));
    body.append(h("div", {}, h("h4", { text: T("d_preview") }), holder));
  }
  dc.replaceChildren(head, body);
  $("#detail").scrollTop = 0;
}

// ---------------------------------------------------------------- progress / legend
function updateStatus() {
  const s = S.lastSnap;
  if (!s) return;
  const g = nfg();
  const stLabel = { queued: T("st_scanning"), enumerating: T("st_enum"), running: T("st_scanning"), done: T("st_done"), cancelled: T("st_cancel"), error: T("st_error") }[s.state];
  const bar = $("#bar");
  bar.classList.toggle("indet", s.state === "enumerating" || s.state === "queued");
  $("i", bar).style.width = (s.total ? Math.round((s.scanned / s.total) * 100) : 0) + "%";
  const st = $("#status");
  fill(st,
    h("span", {}, h("b", { text: stLabel }), s.state === "running" || s.state === "done" || s.state === "cancelled" ? ` ${g.format(s.scanned)} / ${g.format(s.total)} ${T("files")}` : ""),
    h("span", {}, h("b", { text: g.format(s.hit_count) }), " " + T("matches")),
    h("span", {}, h("b", { text: g.format(s.files_matched) }), " " + T("with_matches")),
    h("span", { text: g.format(s.elapsed) + " " + T("sec") }),
    s.limit_reached ? h("span", { style: "color:var(--danger)", text: T("limit") }) : null,
    s.error ? h("span", { style: "color:var(--danger)", text: s.error }) : null,
    s.current && s.current.length && s.state === "running" ? h("span", { class: "cur", text: s.current[s.current.length - 1] }) : null);
  // keyword legend
  S.keywords = s.keywords || S.keywords;
  const lg = $("#legend");
  lg.replaceChildren(...S.keywords.map((k, i) => {
    const c = h("span", { class: "kw" + (S.kwFilter.has(i) ? " on" : ""), title: k, onclick: () => { S.kwFilter.has(i) ? S.kwFilter.delete(i) : S.kwFilter.add(i); renderResults(); updateStatus(); } },
      h("i"), h("span", { dir: "auto", text: k }), h("em", { text: g.format(s.kw_counts[i] || 0) }));
    c.style.setProperty("--h", hue(i));
    return c;
  }));
  // module chips
  const counts = {};
  for (const r of S.results) { const key = r.folder ? "folder" : (r.reader || "name"); counts[key] = (counts[key] || 0) + 1; }
  $("#mchips").replaceChildren(...Object.entries(counts).map(([k, n]) =>
    h("button", { type: "button", class: S.readerFilter.has(k) ? "on" : "", text: `${k === "folder" ? T("dir_badge") : k === "name" ? I18N[S.lang].part_["file name"] : readerLabel(k)} · ${g.format(n)}`,
      onclick: () => { S.readerFilter.has(k) ? S.readerFilter.delete(k) : S.readerFilter.add(k); renderResults(); updateStatus(); } })));
  const wn = (s.warnings || 0) + Object.values(s.skipped || {}).reduce((a, b) => a + b, 0);
  const wb = $("#warns");
  wb.hidden = !wn;
  wb.textContent = `${T("warnings")} · ${g.format(wn)}`;
  $("#export").hidden = !s.hit_count;
  $("#export").href = `/api/export/${s.id}.csv`;
}

// ---------------------------------------------------------------- search flow
function settings() {
  const o = {};
  for (const f of FIELDS) {
    const el = document.getElementById(f);
    if (!el) continue;
    o[f] = el.type === "checkbox" ? el.checked : el.value;
  }
  o.readers = $$("#mods input[type=checkbox]:checked").map(x => x.value);
  return o;
}
function persist() { store.set("settings", settings()); }
function showError(msg) { $("#errbox").replaceChildren(msg ? h("div", { class: "err", text: msg }) : ""); }
async function startSearch() {
  showError("");
  const s = settings();
  persist();
  const body = {
    path: s.path, keywords: s.keywords.split(/\r?\n/).filter(x => x.trim()), mode: s.mode, logic: s.logic,
    ignore_case: s.ignore_case, persian_norm: s.persian_norm, search_names: s.search_names, search_content: s.search_content,
    include_folders: s.search_names, recursive: s.recursive, skip_hidden: s.skip_hidden, sniff_unknown: s.sniff_unknown,
    readers: s.readers, extensions: s.extensions, max_hits: s.max_hits, max_size_mb: s.max_size_mb,
    max_seconds: s.max_seconds, workers: s.workers, ocr_langs: s.ocr_langs,
  };
  if (!body.path.trim()) return showError(T("err_path"));
  let r, data;
  try { r = await fetch("/api/search", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }); data = await r.json(); }
  catch (e) { return showError(String(e)); }
  if (!r.ok) return showError(data.error || "Error");
  // reset
  S.runId++;
  Object.assign(S, { jobId: data.id, running: true, results: [], byId: {}, view: [], rendered: 0, next: 0, sel: null, shown: {}, open: {}, lastSnap: null, kwFilter: new Set(), readerFilter: new Set() });
  S.cards.clear(); S.defOpen = 12;
  listEl().replaceChildren(); $("#noneFound")?.remove();
  $("#welcome").hidden = true; $("#progress").hidden = false;
  $("#go").hidden = true; $("#stop").hidden = false;
  renderDetail();
  poll(S.runId);
}
async function poll(runId) {
  let lastFull = 0;
  while (runId === S.runId) {
    let snap;
    try { snap = await (await fetch(`/api/jobs/${S.jobId}?since=${S.next}`)).json(); }
    catch (e) { await sleep(1000); continue; }
    if (runId !== S.runId) return;
    S.lastSnap = snap;
    if (snap.results.length) {
      for (const r of snap.results) { S.byId[r.id] = r; S.results.push(r); }
      S.next = snap.next;
      appendResults(snap.results);
    }
    const finished = !["queued", "enumerating", "running"].includes(snap.state);
    if (finished && !snap.more) {
      S.running = false;
      $("#go").hidden = false; $("#stop").hidden = true;
      if (snap.error) showError(snap.error);
      updateStatus(); updateEmpty();
      return;
    }
    updateStatus();
    if (!snap.more) await sleep(snap.state === "enumerating" ? 400 : 650);
  }
}
async function cancelSearch() { if (S.jobId) await fetch(`/api/jobs/${S.jobId}/cancel`, { method: "POST" }); }

// ---------------------------------------------------------------- readers list
function renderMods(selected) {
  const box = $("#mods");
  // keep the user's current ticks when re-rendering (language switch); first render uses saved / default state
  const sel = selected || (S.modsRendered ? new Set($$("#mods input:checked").map(x => x.value)) : null);
  S.modsRendered = true;
  box.replaceChildren(...S.readers.map(r => {
    const on = sel ? sel.has(r.key) : r.default_on;
    const label = S.lang === "fa" ? r.label_fa : r.label;
    const cb = h("input", { type: "checkbox", value: r.key, checked: on && r.available, disabled: !r.available, onchange: () => { syncOcr(); persist(); } });
    cb.checked = !!(on && r.available);
    return h("label", { class: "mod" + (r.available ? "" : " off"), title: r.description + (r.reason ? " — " + r.reason : "") },
      cb, h("span", {}, h("b", { text: label }), r.slow ? h("span", { class: "pill warn", text: T("slow") }) : null,
        !r.available ? h("span", { class: "pill warn", text: T("unavailable") }) : null,
        h("span", { class: "exts", text: r.exts.slice(0, 16).join(" ") + (r.exts.length > 16 ? " …" : "") })));
  }));
  syncOcr();
}
function syncOcr() {
  const on = !!$('#mods input[value="ocr"]:checked');
  $("#ocr-opts").hidden = !on;
  const w = $("#ocr-warn");
  if (S.meta.ocr_langs && !S.meta.persian_ocr && on) { w.hidden = false; w.textContent = T("ocr_nofas"); }
  else w.hidden = true;
}

// ---------------------------------------------------------------- language / theme
function applyLang(lang) {
  S.lang = lang;
  const root = document.documentElement;
  root.lang = lang; root.dir = lang === "fa" ? "rtl" : "ltr";
  $$("[data-i]").forEach(e => { e.textContent = T(e.dataset.i); });
  $$("[data-ph]").forEach(e => { e.placeholder = T(e.dataset.ph); });
  $("#lang-en").setAttribute("aria-pressed", lang === "en");
  $("#lang-fa").setAttribute("aria-pressed", lang === "fa");
  document.title = T("title");
  store.set("lang", lang);
  if (S.readers.length) renderMods();
  if (S.results.length) { renderResults(); }
  if (S.lastSnap) updateStatus();
  if (S.sel) renderDetail();
}
function applyTheme(t) {
  document.documentElement.dataset.theme = t;
  store.set("theme", t);
}

// ---------------------------------------------------------------- dialogs
let browsePath = "";
async function loadDir(path) {
  const r = await fetch("/api/browse?path=" + encodeURIComponent(path || ""));
  const d = await r.json();
  if (!r.ok) { $("#b-list").replaceChildren(h("div", { class: "err", text: d.error })); return; }
  browsePath = d.path;
  $("#b-path").textContent = d.path;
  const sep = S.meta.sep || "/";
  const join = n => d.path.endsWith(sep) ? d.path + n : d.path + sep + n;
  fill($("#b-list"),
    d.parent ? h("div", { class: "dir", onclick: () => loadDir(d.parent), text: T("up") }) : null,
    ...d.dirs.map(n => h("div", { class: "dir", onclick: () => loadDir(join(n)) }, "📁", h("span", { dir: "auto", text: n }))));
}
async function showWarnings() {
  const d = await (await fetch(`/api/jobs/${S.jobId}/warnings`)).json();
  const body = $("#warn-body");
  fill(body,
    Object.keys(d.skipped).length ? h("div", { class: "warnrow" }, h("b", { text: T("skipped") + ": " }), Object.entries(d.skipped).map(([k, v]) => `${k}: ${v}`).join(" · ")) : null,
    ...d.warnings.map(w => h("div", { class: "warnrow" }, w.msg, h("code", { text: w.path }))));
  $("#dlg-warn").showModal();
}

// ---------------------------------------------------------------- splitters
function initSplit(id, cssVar, which) {
  const el = document.getElementById(id);
  const saved = store.get(cssVar);
  if (saved) document.documentElement.style.setProperty(cssVar, saved);
  el.addEventListener("pointerdown", ev => {
    ev.preventDefault(); el.setPointerCapture(ev.pointerId); el.classList.add("drag");
    const rtl = document.documentElement.dir === "rtl";
    const target = which === 1 ? $("#side") : $("#detail");
    const startW = target.getBoundingClientRect().width, x0 = ev.clientX;
    const move = e => {
      let dx = (e.clientX - x0) * (rtl ? -1 : 1);
      if (which === 2) dx = -dx;
      const w = Math.max(260, Math.min(window.innerWidth * 0.7, startW + dx));
      document.documentElement.style.setProperty(cssVar, w + "px");
    };
    const up = () => { el.classList.remove("drag"); el.removeEventListener("pointermove", move); el.removeEventListener("pointerup", up); store.set(cssVar, document.documentElement.style.getPropertyValue(cssVar)); };
    el.addEventListener("pointermove", move); el.addEventListener("pointerup", up);
  });
}

// ---------------------------------------------------------------- init
async function init() {
  const saved = store.get("settings", {});
  const lang = store.get("lang", (navigator.language || "en").startsWith("fa") ? "fa" : "en");
  applyTheme(store.get("theme", "auto"));
  for (const f of FIELDS) {
    const el = document.getElementById(f);
    if (!el || !(f in saved)) continue;
    if (el.type === "checkbox") el.checked = !!saved[f]; else el.value = saved[f];
    el.addEventListener("change", persist);
  }
  for (const f of FIELDS) { const el = document.getElementById(f); if (el) el.addEventListener("change", persist); }
  try {
    const meta = await (await fetch("/api/readers")).json();
    S.meta = meta; S.readers = meta.readers;
    if (!saved.path) $("#path").value = meta.home;
    if (!saved.ocr_langs) $("#ocr_langs").value = meta.ocr_default || "";
    $("#ocr-list").replaceChildren(...meta.ocr_langs.map(l => h("option", { value: l })));
    $("#workers").value = saved.workers || Math.min(6, meta.cpu);
    renderMods(saved.readers ? new Set(saved.readers) : null);
  } catch (e) { showError("Cannot reach the server: " + e); }
  applyLang(lang);

  $("#lang-en").onclick = () => applyLang("en");
  $("#lang-fa").onclick = () => applyLang("fa");
  $("#theme").onclick = () => { const cur = document.documentElement.dataset.theme; applyTheme(cur === "auto" ? "dark" : cur === "dark" ? "light" : "auto"); };
  $("#go").onclick = startSearch;
  $("#stop").onclick = cancelSearch;
  $("#keywords").addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") startSearch(); });
  $("#path").addEventListener("keydown", e => { if (e.key === "Enter") startSearch(); });
  $("#mods-all").onclick = () => { $$("#mods input:not(:disabled)").forEach(c => (c.checked = true)); syncOcr(); persist(); };
  $("#mods-none").onclick = () => { $$("#mods input").forEach(c => (c.checked = false)); syncOcr(); persist(); };
  $("#rfilter").addEventListener("input", () => { clearTimeout(S.timer); S.timer = setTimeout(renderResults, 180); });
  $("#rsort").onchange = renderResults;
  $("#expand").onclick = () => { S.defOpen = 1e9; S.open = {}; $$(".file").forEach(c => c.classList.add("open")); };
  $("#collapse").onclick = () => { S.defOpen = 0; S.open = {}; $$(".file").forEach(c => c.classList.remove("open")); };
  $("#warns").onclick = showWarnings;
  $("#browse").onclick = () => { $("#dlg-browse").showModal(); loadDir($("#path").value); };
  $("#b-use").onclick = () => { $("#path").value = browsePath; persist(); $("#dlg-browse").close(); };
  $$("[data-close]").forEach(b => (b.onclick = () => b.closest("dialog").close()));
  io.observe($("#sentinel"));
  document.addEventListener("keydown", e => {
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === "j" || e.key === "ArrowDown") { e.preventDefault(); step(1); }
    else if (e.key === "k" || e.key === "ArrowUp") { e.preventDefault(); step(-1); }
  });
  initSplit("split1", "--w1", 1);
  initSplit("split2", "--w2", 2);
}
init();
