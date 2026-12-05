"use strict";

window.renderRequizNotation = (() => {
  const markup = /\\\(([\s\S]+?)\\\)|\\\[([\s\S]+?)\\\]|\{smiles:([^{}\r\n]{1,300})\}/g;
  const scripts = new Map();

  function loadScript(path) {
    if (!scripts.has(path)) {
      const pending = new Promise((resolve, reject) => {
        const script = document.createElement("script");
        script.src = path;
        script.onload = resolve;
        script.onerror = () => {
          script.remove();
          scripts.delete(path);
          reject(new Error("Notation renderer unavailable"));
        };
        document.head.append(script);
      });
      scripts.set(path, pending);
    }
    return scripts.get(path);
  }

  async function drawMath(target, source, display) {
    if (!document.getElementById("requiz-katex-css")) {
      const css = document.createElement("link");
      css.id = "requiz-katex-css";
      css.rel = "stylesheet";
      css.href = "/assets/math/katex.min.css";
      document.head.append(css);
    }
    await loadScript("/assets/math/katex.min.js");
    if (source.includes("\\ce") || source.includes("\\pu")) await loadScript("/assets/math/mhchem.min.js");
    if (!target.isConnected) return;
    const rendered = document.createElement("span");
    katex.render(source, rendered, { displayMode: display, trust: false, maxExpand: 100, maxSize: 12 });
    target.replaceChildren(rendered);
  }

  async function drawStructure(target, source) {
    if (!/^[A-Za-z0-9@+\-()[\]%=#:\/\\.*>]+$/.test(source)) return;
    await loadScript("/assets/smiles-drawer.min.js");
    if (!target.isConnected) return;
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const drawer = new SmilesDrawer.SmiDrawer({
      width: 320, height: 110, scale: 0, bondLength: 20, fontSizeLarge: 9, padding: 8
    });
    drawer.draw(source, svg, "light", rendered => {
      if (!target.isConnected) return;
      rendered.setAttribute("role", "img");
      rendered.setAttribute("aria-label", "Chemical structure: " + source);
      target.replaceChildren(rendered);
    }, () => {});
  }

  return function render(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const text = node.textContent;
      const matches = Array.from(text.matchAll(markup));
      if (!matches.length) continue;
      const parts = document.createDocumentFragment();
      const jobs = [];
      let offset = 0;
      for (const [index, match] of matches.entries()) {
        if (index >= 12) break;
        const [original, inline, display, smiles] = match;
        parts.append(text.slice(offset, match.index));
        const target = document.createElement("span");
        target.className = smiles ? "chemical-structure" : display ? "math-block" : "math-inline";
        target.textContent = smiles || original;
        parts.append(target);
        jobs.push(smiles
          ? () => drawStructure(target, smiles.trim())
          : () => drawMath(target, inline ?? display, display !== undefined));
        offset = match.index + original.length;
      }
      parts.append(text.slice(offset));
      node.replaceWith(parts);
      for (const job of jobs) job().catch(() => {}); // Keep the source visible if rendering fails.
    }
  };
})();
