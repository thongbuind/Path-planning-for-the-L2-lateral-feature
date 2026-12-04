"use strict";
/*
 * TẠM THỜI: khung script bên cạnh sân khấu (tỉ lệ 1:4).
 * Xoá file này, thẻ <script src="script-panel.js">, <aside id="script"> và khối CSS "TẠM THỜI" trong index.html
 * khi hoàn thiện; engine (deck.js) không phụ thuộc vào đây.
 *
 * Phím S: bật/tắt khung.  ?script=right: đặt khung bên phải.  ?script=off: tắt ngay từ đầu.
 */
(() => {
  const panel = document.getElementById("script");
  const mode = new URLSearchParams(location.search).get("script");
  if (mode === "right") document.body.classList.add("script-right");
  if (mode === "off") document.body.classList.add("script-off");
  document.addEventListener("keydown", ev => {
    if (ev.key.toLowerCase() === "s" && !ev.metaKey && !ev.ctrlKey && !ev.altKey) {
      document.body.classList.toggle("script-off");
      window.dispatchEvent(new Event("resize"));
    }
  });

  let shownScene = -1;
  Deck.onChange((s, n, scenes) => {
    const sc = scenes[s];
    if (s !== shownScene) {
      shownScene = s;
      /* nhãn "g.b" = slide g, ý b: mỗi lần bấm hiện một ý */
      panel.innerHTML = '<div class="meta"></div><ol>' + sc.steps.map((st, i) =>
        '<li data-n="' + i + '"><span class="no">' + (st.g === -1 ? "Slide 0 · Tiêu đề" :
          "Slide " + (st.g + 1) + " · ý " + (st.b + 1)) + "</span>" + st.say + "</li>").join("") + "</ol>";
      panel.querySelectorAll("li").forEach(li => li.addEventListener("click", () => Deck.go(s, +li.dataset.n, true, false)));
    }
    panel.querySelector(".meta").innerHTML = "<b>Cụm " + s + "</b> · " + sc.name +
      " · lần bấm " + (n + 1) + "/" + sc.steps.length;
    panel.querySelectorAll("li").forEach((li, i) => li.classList.toggle("cur", i === n));
    const cur = panel.querySelector("li.cur");
    if (cur) panel.scrollTo({ top: Math.max(0, cur.offsetTop - 80), behavior: "smooth" });
  });
})();
