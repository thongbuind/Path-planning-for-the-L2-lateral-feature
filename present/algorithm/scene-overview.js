"use strict";

const sections = {
  quintic: {
    planner: "HWA / LCC",
    title: "Quintic",
    detail: "Đa thức bậc năm theo thời lượng",
    color: "q",
    say: "Cụm 1 trình bày Quintic trong HWA / LCC planner. Phần 1 là cơ chế đa thức bậc năm, tìm kiếm thời lượng T và ranh giới với tầng kiểm T10. Phần 2 là kết quả đánh giá trên bộ regression HWA / LCC.",
  },
  qp: {
    planner: "HWA / LCC · Lab",
    title: "QP (MLP warm start)",
    detail: "Tối ưu jerk có ràng buộc, khởi tạo bằng MLP",
    color: "p",
    say: "Cụm 2 trình bày QP với MLP warm start trong lab của HWA / LCC planner. Phần 1 đi qua bài toán QP dạng nén, bộ giải ADMM và kiến trúc huấn luyện–suy luận của MLP. Phần 2 là kết quả đối chiếu theo cặp với Quintic trên bộ regression.",
  },
  elk: {
    planner: "LKA / ELK",
    title: "Quintic 2 pha",
    detail: "Chặn đà trôi và đưa xe về tâm",
    color: "e",
    say: "Cụm 3 tách riêng cho LKA / ELK planner. Phần 1 giải thích vì sao một quintic đơn không đủ, cách tách hai pha và nhánh về tâm hai tốc độ cho ELK xe làn bên. Phần 2 là kết quả từ PP-TS-026, PP-TS-030 và bộ kiểm đầy đủ 26/11.",
  },
};

function addSectionTitle(scene, section) {
  const { planner, title, detail, color, say } = section;
  scene.intro(say);
  scene.add(
    '<div class="section-title" style="--accent:' + cvar(color) + '">' +
    '<div class="opening-kicker" style="margin-bottom:8px">' + planner + '</div>' +
    '<h2>' + title + '</h2>' +
    '<div class="opening-detail">' + detail + '</div>' +
    '</div>',
    { x: 160, y: 290, in: -1, out: 0, delay: .08, dur: .5, cls: "instant-exit" }
  );
}

(() => {
  const overview = Deck.scene("overview", "Tổng quan");

  overview.add(
    '<div class="opening-kicker">Tổng quan · 2 planner độc lập</div>' +
    '<h1 class="overview-title">Thuật toán sinh đường</h1>',
    { x: 160, y: 112, delay: .08, dur: .5 }
  );

  /* Sơ đồ kiến trúc 2 planner tách biệt (40 Hz) — căn giữa trang tổng quan */
  const arch =
    '<g class="fade" data-in="0" style="--d:.18s">' +
      '<rect x="2" y="136" width="248" height="148" rx="14" fill="var(--surface)" stroke="var(--hair)"/>' +
      txt(126, 198, "Môi trường & Làn", "lab", "middle", 'style="fill:var(--ink);font-size:17px"') +
      txt(126, 228, "w_L, κ, v_x, xe làn bên", "labm", "middle") +

      '<path d="M250,188 C306,188 306,112 362,112" fill="none" stroke="var(--q)" stroke-width="2.5"/>' +
      '<polygon points="362,112 351,106 351,118" fill="var(--q)"/>' +
      '<path d="M250,232 C306,232 306,308 362,308" fill="none" stroke="var(--elk)" stroke-width="2.5"/>' +
      '<polygon points="362,308 351,302 351,314" fill="var(--elk)"/>' +

      '<rect x="364" y="18" width="552" height="186" rx="16" fill="var(--bg)" stroke="var(--q)" stroke-width="2.5"/>' +
      txt(390, 56, "HWA / LCC Planner", "lab", "start", 'style="fill:var(--q);font-size:17px"') +
      txt(892, 56, "40 Hz · Bám tâm & Đổi làn", "labm", "end") +
      '<rect x="390" y="78" width="212" height="102" rx="11" fill="var(--surface)" stroke="var(--q)" stroke-width="1.5"/>' +
      txt(496, 122, "1 · Quintic", "lab", "middle", 'style="fill:var(--q);font-size:16px"') +
      txt(496, 150, "Sản xuất hiện tại", "labm", "middle") +
      '<rect x="618" y="78" width="274" height="102" rx="11" fill="var(--surface)" stroke="var(--p)" stroke-width="1.5" stroke-dasharray="6 4"/>' +
      txt(755, 122, "2 · QP (MLP warm start)", "lab", "middle", 'style="fill:var(--p);font-size:16px"') +
      txt(755, 150, "Nhánh thử nghiệm (Lab)", "labm", "middle") +

      '<rect x="364" y="216" width="552" height="186" rx="16" fill="var(--bg)" stroke="var(--elk)" stroke-width="2.5"/>' +
      txt(390, 254, "LKA / ELK Planner", "lab", "start", 'style="fill:var(--elk);font-size:17px"') +
      txt(892, 254, "40 Hz · Can thiệp khẩn cấp", "labm", "end") +
      '<rect x="390" y="276" width="502" height="102" rx="11" fill="var(--surface)" stroke="var(--elk)" stroke-width="1.5"/>' +
      txt(641, 320, "3 · Quintic 2 pha", "lab", "middle", 'style="fill:var(--elk);font-size:16px"') +
      txt(641, 348, "Chặn đà trôi pha 1 → Về tâm 1 / 2 tốc độ pha 2", "labm", "middle") +

      '<path d="M916,112 C972,112 972,188 1028,188" fill="none" stroke="var(--q)" stroke-width="2.5"/>' +
      '<polygon points="1028,188 1017,182 1017,194" fill="var(--q)"/>' +
      '<path d="M916,308 C972,308 972,232 1028,232" fill="none" stroke="var(--elk)" stroke-width="2.5"/>' +
      '<polygon points="1028,232 1017,226 1017,238" fill="var(--elk)"/>' +

      '<rect x="1030" y="136" width="248" height="148" rx="14" fill="var(--surface)" stroke="var(--hair)"/>' +
      txt(1154, 198, "Đường dẫn & Tốc độ", "lab", "middle", 'style="fill:var(--ink);font-size:17px"') +
      txt(1154, 228, "Tầng kiểm T9 / T10 → MPC", "labm", "middle") +
    '</g>';
  overview.add(svg(1280, 420, arch, "Sơ đồ hai planner HWA/LCC và LKA/ELK tách biệt"), { x: 160, y: 274 });

  overview.step(
    "Bộ slide gồm bốn cụm: Cụm 0 tổng quan kiến trúc hai planner độc lập ở 40 Hz, Cụm 1 trình bày Quintic của HWA / LCC, Cụm 2 trình bày QP với MLP warm start trong lab của HWA / LCC, và Cụm 3 tách riêng Quintic hai pha của LKA / ELK. Mỗi cụm kỹ thuật chia rành mạch Phần 1 (thuật toán tổng quát) và Phần 2 (kết quả đánh giá)."
  );
})();
