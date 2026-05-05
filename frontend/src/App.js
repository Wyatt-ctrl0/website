import React, { useEffect, useMemo, useRef, useState } from "react";
import "./App.css";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "";
const API = `${BACKEND_URL}/api`;

/* ─── Templates exposed in the preview tabs ─── */
const TEMPLATES = [
  { key: "index", label: "Home", template: "index" },
  { key: "product", label: "Product (PDP)", template: "product" },
  { key: "collection", label: "Collection", template: "collection" },
  { key: "cart", label: "Cart", template: "cart" },
  { key: "list-collections", label: "All Drops", template: "list-collections" },
  { key: "page.contact", label: "Contact", template: "page.contact" },
  { key: "search", label: "Search", template: "search" },
  { key: "blog", label: "Journal", template: "blog" },
  { key: "article", label: "Article", template: "article" },
  { key: "page", label: "Page (CMS)", template: "page" },
  { key: "404", label: "404", template: "404" },
  { key: "password", label: "Password", template: "password" },
  { key: "customers.login", label: "Sign in", template: "customers.login" },
  { key: "customers.register", label: "Register", template: "customers.register" },
  { key: "customers.account", label: "Account", template: "customers.account" },
  { key: "customers.order", label: "Order", template: "customers.order" },
  { key: "customers.addresses", label: "Addresses", template: "customers.addresses" },
  { key: "customers.reset_password", label: "Reset password", template: "customers.reset_password" },
];

const DEVICES = [
  { id: "desktop", label: "Desktop · 1440", width: 1440 },
  { id: "tablet", label: "Tablet · 820", width: 820 },
  { id: "mobile", label: "Mobile · 390", width: 390 },
];

function classNames(...xs) {
  return xs.filter(Boolean).join(" ");
}

/* ─── Top chrome (logo + actions) ─── */
function TopBar({ onDownload, onShowInstall, onShowCheck }) {
  return (
    <header className="kn-topbar">
      <div className="kn-topbar-left">
        <svg className="kn-logo" width="28" height="28" viewBox="0 0 100 100" fill="none">
          <path d="M 50 6 C 76 18 87 35 87 52 L 50 94 L 13 52 C 13 35 24 18 50 6 Z" stroke="#C9A227" strokeWidth="6" strokeLinejoin="round"/>
          <circle cx="50" cy="40" r="8" stroke="#C9A227" strokeWidth="6"/>
          <line x1="50" y1="48" x2="50" y2="74" stroke="#C9A227" strokeWidth="6"/>
          <path d="M 39 64 L 50 76 L 61 64" stroke="#C9A227" strokeWidth="6"/>
        </svg>
        <div>
          <div className="kn-eyebrow">KnackDrops · Shopify Theme</div>
          <div className="kn-title">Theme Preview &amp; Builder</div>
        </div>
      </div>
      <div className="kn-topbar-right">
        <button className="kn-btn-ghost" onClick={onShowCheck} data-testid="btn-check">
          <span className="kn-dot kn-dot-ok" /> Compatibility
        </button>
        <button className="kn-btn-ghost" onClick={onShowInstall} data-testid="btn-install">Install instructions</button>
        <a className="kn-btn-primary" href={`${API}/theme.zip`} download="knackdrops-theme.zip" data-testid="btn-download">
          Download theme.zip
        </a>
      </div>
    </header>
  );
}

/* ─── Left tab rail — pages ─── */
function PageTabs({ active, setActive, productHandles, productHandle, setProductHandle }) {
  return (
    <div className="kn-tabs">
      <div className="kn-tabs-label">Templates</div>
      {TEMPLATES.map((t) => (
        <button
          key={t.key}
          onClick={() => setActive(t.key)}
          className={classNames("kn-tab", active === t.key && "is-active")}
          data-testid={`tab-${t.key}`}
        >
          <span className="kn-tab-dot" />
          {t.label}
        </button>
      ))}
      {active === "product" && productHandles.length > 0 && (
        <div className="kn-product-picker">
          <label>Product</label>
          <select
            value={productHandle}
            onChange={(e) => setProductHandle(e.target.value)}
            data-testid="product-picker"
          >
            {productHandles.map((p) => (
              <option key={p.handle} value={p.handle}>{p.title}</option>
            ))}
          </select>
        </div>
      )}
    </div>
  );
}

/* ─── Right control rail (device toggles + URL display) ─── */
function DeviceBar({ device, setDevice, url, onRefresh }) {
  return (
    <div className="kn-devicebar">
      <div className="kn-devicebar-left">
        {DEVICES.map((d) => (
          <button
            key={d.id}
            onClick={() => setDevice(d.id)}
            className={classNames("kn-chip", device === d.id && "is-active")}
            data-testid={`device-${d.id}`}
          >
            {d.label}
          </button>
        ))}
      </div>
      <div className="kn-url">
        <span className="kn-url-label">PREVIEW URL</span>
        <span className="kn-url-val" title={url}>{url}</span>
      </div>
      <button className="kn-chip" onClick={onRefresh} data-testid="btn-refresh">Refresh</button>
    </div>
  );
}

/* ─── The actual rendered iframe ─── */
function PreviewFrame({ url, device }) {
  const w = DEVICES.find((d) => d.id === device)?.width || 1440;
  return (
    <div className="kn-frame-wrap" data-device={device}>
      <div className="kn-frame-shell" style={{ width: w }}>
        <div className="kn-frame-bar">
          <span className="kn-frame-dot" /><span className="kn-frame-dot" /><span className="kn-frame-dot" />
          <span className="kn-frame-bar-url">{url}</span>
        </div>
        <iframe
          key={url + device}
          className="kn-frame"
          title="Shopify theme preview"
          src={url}
          data-testid="preview-iframe"
        />
      </div>
    </div>
  );
}

/* ─── File browser tab ─── */
function renderTreeNode(node, opts, depth) {
  const { onPick, picked, openMap, toggle } = opts;
  if (node.type === "file") {
    const isActive = picked === node.path;
    const cls = "kn-file" + (isActive ? " is-active" : "");
    return (
      <button
        key={node.path}
        className={cls}
        style={{ paddingLeft: 12 + depth * 14 }}
        onClick={() => onPick(node.path)}
        data-testid={"file-" + node.path}
      >
        <span className="kn-file-icon" />{node.name}
      </button>
    );
  }
  const id = node.name || "theme";
  const open = openMap[id] !== false && depth < 6;
  return (
    <div key={id + depth}>
      <button
        className="kn-folder"
        style={{ paddingLeft: 8 + depth * 14 }}
        onClick={() => toggle(id)}
      >
        <span className={"kn-folder-arrow" + (open ? " is-open" : "")}>▸</span>
        {id}
      </button>
      {open && (node.children || []).map((c) => renderTreeNode(c, opts, depth + 1))}
    </div>
  );
}

function FilesPanel() {
  const [tree, setTree] = useState(null);
  const [picked, setPicked] = useState("layout/theme.liquid");
  const [fileText, setFileText] = useState("");
  const [loading, setLoading] = useState(false);
  const [openMap, setOpenMap] = useState({});

  useEffect(() => {
    fetch(`${API}/theme/tree`).then((r) => r.json()).then(setTree).catch(() => {});
  }, []);

  useEffect(() => {
    if (!picked) return;
    setLoading(true);
    fetch(`${API}/theme/file?path=${encodeURIComponent(picked)}`)
      .then((r) => r.text())
      .then((t) => setFileText(t))
      .finally(() => setLoading(false));
  }, [picked]);

  const toggle = (id) => setOpenMap((m) => ({ ...m, [id]: m[id] === false }));

  return (
    <div className="kn-files">
      <div className="kn-files-tree">
        {tree ? renderTreeNode(tree, { onPick: setPicked, picked, openMap, toggle }, 0) : <div className="kn-files-loading">Loading…</div>}
      </div>
      <div className="kn-files-viewer">
        <div className="kn-files-header">
          <span className="kn-files-path">{picked}</span>
          <span className="kn-files-bytes">{fileText.length.toLocaleString()} chars</span>
        </div>
        <pre className="kn-files-code" data-testid="file-content">{loading ? "Loading…" : fileText}</pre>
      </div>
    </div>
  );
}

/* ─── Compatibility / theme-check modal ─── */
function CheckModal({ onClose }) {
  const [data, setData] = useState(null);
  useEffect(() => {
    fetch(`${API}/theme/check`).then((r) => r.json()).then(setData);
  }, []);
  return (
    <div className="kn-modal" onClick={onClose}>
      <div className="kn-modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="kn-modal-head">
          <div>
            <div className="kn-eyebrow">— Compatibility</div>
            <h2>Shopify Theme Check</h2>
          </div>
          <button className="kn-modal-close" onClick={onClose} aria-label="Close">×</button>
        </div>
        {!data ? <div>Running checks…</div> : (
          <>
            <div className="kn-check-summary">
              <div className="kn-check-stat kn-stat-ok"><strong>{data.summary.passes}</strong><span>passing</span></div>
              <div className="kn-check-stat kn-stat-warn"><strong>{data.summary.warnings}</strong><span>warnings</span></div>
              <div className="kn-check-stat kn-stat-err"><strong>{data.summary.errors}</strong><span>errors</span></div>
            </div>
            <div className="kn-check-list">
              {data.rules.map((r, i) => (
                <div key={i} className={classNames("kn-check-row", !r.ok && "is-bad", "kn-sev-" + r.severity)}>
                  <span className="kn-check-state">{r.ok ? "✓" : "✕"}</span>
                  <div>
                    <div className="kn-check-rule">{r.rule}</div>
                    <div className="kn-check-msg">{r.message}{r.path ? ` · ${r.path}` : ""}</div>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

/* ─── Install instructions modal ─── */
function InstallModal({ onClose }) {
  return (
    <div className="kn-modal" onClick={onClose}>
      <div className="kn-modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="kn-modal-head">
          <div>
            <div className="kn-eyebrow">— Upload to Shopify</div>
            <h2>Install instructions</h2>
          </div>
          <button className="kn-modal-close" onClick={onClose} aria-label="Close">×</button>
        </div>
        <ol className="kn-install-list">
          <li><strong>Download the theme</strong> using the “Download theme.zip” button — this is the file you’ll upload to Shopify.</li>
          <li>Sign in to your <strong>Shopify Admin</strong>.</li>
          <li>Navigate to <strong>Online Store → Themes</strong>.</li>
          <li>Click <strong>Add theme → Upload zip file</strong>, then choose <code>knack-drops-theme.zip</code>.</li>
          <li>Once it appears in your Theme Library, click <strong>Customize</strong> to open the Theme Editor.</li>
          <li>In the Editor, set your <strong>Featured product</strong> for the Hero (split) section, your <strong>Collection</strong> for the Drops grid section, and review brand colors / fonts under <strong>Theme settings</strong>.</li>
          <li>Click <strong>Preview</strong> to confirm everything looks right, then <strong>Publish</strong>.</li>
          <li>If you want a Drop 001 collection, create a Shopify <strong>Collection</strong> and add your products. Optionally set product metafields under namespace <code>knack</code> (drop_number, object_number, subtitle, ship_by, total_stock, specs, tester_notes) for richer cards and PDPs.</li>
          <li>Pages — create CMS pages titled <em>About</em> and <em>Contact</em>; the Contact page automatically uses <code>templates/page.contact.json</code>.</li>
          <li>Promo modal — if you don’t want it, toggle off in Theme Editor → Header group → Promo modal.</li>
        </ol>
        <div className="kn-install-note">
          <strong>Required:</strong> Online Store 2.0 (any current Shopify plan supports it). The theme uses JSON templates, section groups, and app blocks per Shopify’s current guidelines.
        </div>
      </div>
    </div>
  );
}

/* ─── Main app ─── */
export default function App() {
  const [active, setActive] = useState("index");
  const [device, setDevice] = useState("desktop");
  const [products, setProducts] = useState([]);
  const [productHandle, setProductHandle] = useState("stoneware-mug-12oz");
  const [view, setView] = useState("preview"); // preview | files
  const [showInstall, setShowInstall] = useState(false);
  const [showCheck, setShowCheck] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    fetch(`${API}/products`)
      .then((r) => r.json())
      .then((d) => {
        setProducts(d || []);
        if (d && d[0]) setProductHandle(d[0].handle);
      })
      .catch(() => {});
  }, []);

  const previewUrl = useMemo(() => {
    const t = TEMPLATES.find((x) => x.key === active);
    if (!t) return "";
    if (active === "product") return `${API}/preview/product/${productHandle}?_=${refreshKey}`;
    return `${API}/preview/${t.template}?_=${refreshKey}`;
  }, [active, productHandle, refreshKey]);

  return (
    <div className="kn-app">
      <TopBar
        onDownload={() => {}}
        onShowInstall={() => setShowInstall(true)}
        onShowCheck={() => setShowCheck(true)}
      />

      <div className="kn-viewswitch">
        <button onClick={() => setView("preview")} className={classNames("kn-vs", view === "preview" && "is-active")} data-testid="view-preview">Preview</button>
        <button onClick={() => setView("files")} className={classNames("kn-vs", view === "files" && "is-active")} data-testid="view-files">Theme files</button>
      </div>

      {view === "preview" && (
        <div className="kn-layout">
          <aside className="kn-side">
            <PageTabs
              active={active}
              setActive={setActive}
              productHandles={products}
              productHandle={productHandle}
              setProductHandle={setProductHandle}
            />
          </aside>
          <main className="kn-main">
            <DeviceBar
              device={device}
              setDevice={setDevice}
              url={previewUrl}
              onRefresh={() => setRefreshKey((k) => k + 1)}
            />
            <PreviewFrame url={previewUrl} device={device} />
          </main>
        </div>
      )}

      {view === "files" && (
        <main className="kn-main kn-main-files">
          <FilesPanel />
        </main>
      )}

      {showInstall && <InstallModal onClose={() => setShowInstall(false)} />}
      {showCheck && <CheckModal onClose={() => setShowCheck(false)} />}
    </div>
  );
}
