const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { execFileSync } = require("node:child_process");

const site = __dirname;
const docs = path.join(site, "..", "docs");
const benchmark = JSON.parse(execFileSync("python3", [path.join(site, "latest_benchmark.py")], { encoding: "utf8" }));
const studyFigure = "research/studies/PP-TS-013-comfort-line/sample-r171-sbend.png";
const output = path.join(site, "dist");
const data = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(site, "cards.js"), "utf8"), data);
const reports = data.window.SPEC_CARDS.filter(card => card.kind === "doc");
const repository = (process.env.SPEC_WEB_GITHUB_REPOSITORY || "").trim();
if (repository && !/^[a-z\d][a-z\d-]{0,38}\/(?!\.{1,2}$)[a-z\d_.-]{1,100}$/i.test(repository)) {
  throw new Error("SPEC_WEB_GITHUB_REPOSITORY cần có dạng owner/repo");
}

const staging = fs.mkdtempSync(path.join(site, ".dist-"));
try {
  fs.mkdirSync(path.join(staging, "en"));
  fs.mkdirSync(path.join(staging, "vi"));
  for (const file of ["app.js", "cards.js", "docmd.js", "diagrams.js", "style.css", "reviews.js", "reviews.css", "en/strings.js"]) {
    fs.copyFileSync(path.join(site, file), path.join(staging, file));
  }
  const wasmDir = path.resolve(process.env.PP_STATIC_WASM_DIR || path.join(site, "..", "build", "wasm"));
  const wasmArtifacts = ["pp_planner_quintic.js", "pp_planner_quintic.wasm", "pp_planner_qp.js", "pp_planner_qp.wasm"];
  const hasWasm = wasmArtifacts.every(f => fs.existsSync(path.join(wasmDir, f)));
  if (process.env.SPEC_WEB_REQUIRE_WASM === "1" && !hasWasm) {
    throw new Error("Thiếu pp_planner_{quintic,qp}.{js,wasm} trong " + wasmDir);
  }
  let wasmTag = "";
  if (hasWasm) {
    const simDest = path.join(staging, "simulation");
    fs.cpSync(path.join(site, "simulation"), simDest, {
      recursive: true,
      filter: src => path.basename(src) !== "README.md",
    });
    const wasmOut = path.join(simDest, "wasm");
    fs.mkdirSync(wasmOut, { recursive: true });
    for (const f of wasmArtifacts) {
      fs.copyFileSync(path.join(wasmDir, f), path.join(wasmOut, f));
    }
    execFileSync("python3", [path.join(site, "..", "tools", "pack_browser_bundle.py"), "--out", wasmOut], { stdio: "inherit" });
    const hash = crypto.createHash("sha256");
    for (const p of [
      ...wasmArtifacts.map(f => path.join(wasmOut, f)),
      path.join(wasmOut, "py-bundle.zip"),
      path.join(simDest, "js", "wasm-worker.js"),
      path.join(simDest, "js", "browser-api.js"),
    ]) {
      hash.update(fs.readFileSync(p));
    }
    wasmTag = hash.digest("hex").slice(0, 10);
    const preloadTags = [
      `<link rel="preload" as="script" href="wasm/pp_planner_quintic.js?v=${wasmTag}">`,
      `<link rel="preload" as="fetch" crossorigin href="wasm/pp_planner_quintic.wasm?v=${wasmTag}">`,
      `<link rel="preload" as="script" href="wasm/pp_planner_qp.js?v=${wasmTag}">`,
      `<link rel="preload" as="fetch" crossorigin href="wasm/pp_planner_qp.wasm?v=${wasmTag}">`,
      `<link rel="preload" as="fetch" crossorigin href="wasm/py-bundle.zip?v=${wasmTag}">`,
    ].join("\n");
    const simHtmlPath = path.join(simDest, "index.html");
    const simHtml = fs.readFileSync(simHtmlPath, "utf8")
      .replace("<html ", '<html data-static data-build="' + wasmTag + '" ')
      .replace("</head>", preloadTags + "\n</head>")
      .replace('src="js/browser-api.js"', 'src="js/browser-api.js?v=' + wasmTag + '"');
    fs.writeFileSync(simHtmlPath, simHtml);
  } else {
    console.warn("Cảnh báo: chưa có " + wasmDir + "/pp_planner_{quintic,qp}.wasm — dùng trang hướng dẫn tĩnh.");
    fs.cpSync(path.join(site, "simulation-static"), path.join(staging, "simulation"), { recursive: true });
  }
  fs.copyFileSync(path.join(docs, "en", "versions.json"), path.join(staging, "en", "versions.json"));
  for (const file of ["index.html", "report.html", "home/index.html", "technical-documents/index.html", "benchmark/index.html", "path-planner/index.html"]) {
    let html = fs.readFileSync(path.join(site, file), "utf8")
      .replace("<html ", "<html data-static ")
      .replace('<meta name="github-repository" content="">', '<meta name="github-repository" content="' + repository + '">');
    if (wasmTag && file !== "index.html" && file !== "report.html") {
      const wasmBase = (file === "benchmark/index.html" ? "../" : "") + "simulation/wasm/";
      const prefetchScript = `<script>
window.addEventListener("load", function () {
  if (navigator.connection && navigator.connection.saveData) return;
  var run = window.requestIdleCallback || function (fn) { return setTimeout(fn, 900); };
  run(function () {
    ["${wasmBase}catalog.json?v=${wasmTag}", "${wasmBase}pp_planner_quintic.js?v=${wasmTag}", "${wasmBase}pp_planner_quintic.wasm?v=${wasmTag}", "${wasmBase}pp_planner_qp.js?v=${wasmTag}", "${wasmBase}pp_planner_qp.wasm?v=${wasmTag}", "${wasmBase}py-bundle.zip?v=${wasmTag}", "https://cdn.jsdelivr.net/pyodide/v0.27.5/full/pyodide.js"].forEach(function (u) {
      fetch(u, { mode: u.indexOf("https://") === 0 ? "cors" : "same-origin" }).catch(function () {});
    });
  });
});
</script>`;
      html = html
        .replace("</head>", '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>\n</head>')
        .replace("</body>", prefetchScript + "\n</body>");
    }
    const destination = path.join(staging, file);
    fs.mkdirSync(path.dirname(destination), { recursive: true });
    fs.writeFileSync(destination, html);
  }
  const benchmarkOutput = path.join(staging, "benchmark", "run");
  fs.mkdirSync(benchmarkOutput);
  const hasEnglish = ["report-en.html", "report-en-details.html"].every(file => fs.existsSync(path.join(benchmark.run, file)));
  for (const file of ["report.html", "report-details.html", "report-en.html", "report-en-details.html", "results.jsonl", "generation.json", "conformance.json"]) {
    const sourceFile = !hasEnglish && file.startsWith("report-en") ? file.replace("-en", "") : file;
    fs.copyFileSync(path.join(file.startsWith("report") ? benchmark.run : benchmark.data, sourceFile), path.join(benchmarkOutput, file));
  }
  fs.mkdirSync(path.join(benchmarkOutput, "suite"));
  for (const file of ["results.jsonl", "generation.json", "conformance.json"]) {
    fs.copyFileSync(path.join(benchmark.data, file), path.join(benchmarkOutput, "suite", file));
  }
  const figureOutput = path.join(staging, studyFigure);
  fs.mkdirSync(path.dirname(figureOutput), { recursive: true });
  fs.copyFileSync(path.join(site, "..", studyFigure), figureOutput);
  for (const { doc } of reports) {
    if (!/^[a-z0-9][a-z0-9-]{0,63}$/.test(doc)) throw new Error("ID báo cáo không hợp lệ: " + doc);
    const file = doc + ".md";
    fs.copyFileSync(path.join(docs, "vi", file), path.join(staging, "vi", file));
    const translation = path.join(docs, "en", file);
    if (fs.existsSync(translation)) fs.copyFileSync(translation, path.join(staging, "en", file));
  }
  fs.writeFileSync(path.join(staging, ".nojekyll"), "");
  fs.rmSync(output, { recursive: true, force: true });
  fs.renameSync(staging, output);
} finally {
  fs.rmSync(staging, { recursive: true, force: true });
}

console.log("Bản tĩnh: " + output);
