"""English version of the dashboard: translates the generated Vietnamese HTML (text nodes and aria labels only).

build.py --lang en runs the page through translate(). Exact text nodes are looked up in EXACT, dynamic sentences go
through RULES, and what remains is patched with SUBS. Decimal commas become points and "9 475" becomes "9,475".
translate() returns the HTML and the list of text nodes it could not translate (checked by build.py).
"""

import html
import re

EXACT = {
    # titles and kickers
    "Generator T7 của LCC planner": "T7 path generators of the LCC planner",
    "Tổng quan": "Overview", "Tổng": "Over", "quan": "view", "Mở đầu": "Introduction",
    "An toàn và bám làn": "Safety and lane keeping", "Độ êm": "Smoothness",
    "Linh hoạt giữa vehicle profile": "Flexibility across vehicle profiles",
    "Trượt requirement": "Requirement failures", "Chi phí phần cứng": "Hardware cost",
    "Số vòng và độ chính xác": "Iterations and accuracy", "Mức tác động của hiệu chỉnh": "Effect of the correction",
    "An toàn, bám làn và độ êm": "Safety, lane keeping and smoothness", "Chi phí và độ tin cậy": "Cost and reliability",
    "An toàn × độ êm": "Safety × smoothness", "Bám làn × độ êm": "Lane keeping × smoothness",
    "Độ êm × thời gian tính": "Smoothness × compute time", "Độ tin cậy × an toàn": "Reliability × safety",
    # ledes
    "Cùng một bản build và một bộ calibration chạy trên ba vehicle profile.": "One build and one calibration set, run on three vehicle profiles.",
    "Ít vòng hơn thì nhanh hơn, nhưng lệch khỏi nghiệm hội tụ bao nhiêu?": "Fewer iterations are faster, but how far do they drift from the converged solution?",
    "Cùng trục với phần QP; xám là QP khởi tạo nguội của phần 2.": "Same axes as the QP part; grey is the cold-start QP from part 2.",
    "Hiệu chỉnh đổi path ở bao nhiêu phần chu kỳ?": "In what share of cycles does the correction change the path?",
    "Một đa thức bậc 5 nối trạng thái hiện tại của xe với tâm làn.": "A degree-5 polynomial joining the vehicle's current state to the lane centre.",
    "Tối ưu chuỗi jerk 30 bước, có ràng buộc gia tốc ngang, jerk và hành lang.": "Optimises a 30-step jerk sequence under lateral acceleration, jerk and corridor constraints.",
    "Quintic cộng một hiệu chỉnh ngang như người lái cắt cua.": "Quintic plus a lateral correction, like a driver cutting a corner.",
    "Giữ khung QP; MLP thêm vào hoặc thay thế một khâu.": "The QP framework stays; the MLP adds to or replaces one stage.",
    "Bảy thuật toán đặt cạnh nhau trên cùng phần test.": "Seven algorithms side by side on the same test part.",
    # cards
    "Công thức": "Formula", "Cách làm": "How it works", "Bài toán": "Problem",
    "Hai cách chọn đỉnh và biên độ": "Two ways to pick peak and amplitude",
    "Ba chỗ MLP thêm vào hoặc thay thế": "Three places the MLP adds or replaces", "Huấn luyện": "Training",
    "Cách đọc": "How to read", "Cấu hình đại diện": "Representative configurations",
    # quintic
    "Sáu điều kiện, sáu hệ số,": "Six conditions, six coefficients,", "giải đóng": "closed-form solution",
    ", không lặp. Chưa đạt giới hạn a_y hoặc jerk thì tăng": ", no iteration. If the a_y or jerk limit is not met, increase",
    "từng 0,25 s tới": "in 0.25 s steps up to", "đầu": "start", "cuối": "end", "cũ": "old",
    "đích: d* , 0, 0": "target: d*, 0, 0", "trạng thái đo: d₀, ḋ₀, d̈₀": "measured state: d₀, ḋ₀, d̈₀",
    "vạch trái": "left line", "vạch phải": "right line",
    "thời lượng T (T_hwa 3,0 s, T_recenter 3,5 s)": "duration T (T_hwa 3.0 s, T_recenter 3.5 s)",
    "Minh họa: d₀ = 0,7 m, ḋ₀ = +0,25 m/s, v = 25 m/s; trục ngang phóng đại.": "Illustration: d₀ = 0.7 m, ḋ₀ = +0.25 m/s, v = 25 m/s; lateral axis exaggerated.",
    "đa thức bậc 5": "degree-5 polynomial",
    # qp
    "với": "subject to", "| ≤ hành lang": "| ≤ corridor", "MỘT CHU KỲ CỦA QP": "ONE QP CYCLE",
    "Một vòng ADMM, lặp qp_iters lần (10 đến 150)": "One ADMM iteration, repeated qp_iters times (10 to 150)",
    "Khởi tạo nóng từ chu kỳ trước.": "Warm-started from the previous cycle.",
    "← giải KKT (khối 30 × 30)": "← solve KKT (30 × 30 block)", "← kẹp(": "← clip(", ") vào cận": ") to bounds",
    "biên hành lang": "corridor bound", "hành lang = bề rộng làn − bề rộng xe": "corridor = lane width − vehicle width",
    "biến của QP: jerk j₁ … j₃₀, mỗi bước 0,1 s": "QP variables: jerk j₁ … j₃₀, 0.1 s per step",
    "Minh họa: hình dạng quintic làm ví dụ; nghiệm thật do ADMM tìm trong hành lang.": "Illustration: a quintic shape as an example; the real solution is found by ADMM inside the corridor.",
    "ADMM, 10 đến 150 vòng": "ADMM, 10 to 150 iterations",
    # driver
    ", rồi xuống 0 tại": ", then falls to 0 at", "lên tới đỉnh": "rises to the peak",
    "(Land và Lee 1994): đỉnh khi xe tới tiếp điểm của tia nhìn trên vạch trong; chỉ đi vào trong cua.": "(Land and Lee 1994): peak when the vehicle reaches the tangent point of the line of sight on the inner line; only moves toward the inside of the curve.",
    ": chọn ứng viên có a_y dự báo nhỏ nhất, jerk trong dung sai.": ": picks the candidate with the smallest predicted a_y and jerk within tolerance.",
    "không có QP": "no QP", "T10 giữ nguyên giới hạn": "T10 limits unchanged",
    "vạch trong cua": "inner line of the curve", "vạch ngoài cua": "outer line of the curve",
    "t_p: xe tới tiếp điểm": "t_p: vehicle reaches tangent point",
    "hình dạng h(t): hai nửa smoothstep bậc 7": "shape h(t): two degree-7 smoothstep halves",
    "ứng viên của lấy mẫu a_y": "a_y-sampling candidates",
    "Minh họa: d₀ = −0,3 m (phía ngoài), A = 0,42 m. Trục ngang phóng đại.": "Illustration: d₀ = −0.3 m (outer side), A = 0.42 m. Lateral axis exaggerated.",
    "Lấy mẫu a_y": "a_y sampling", "chọn ứng viên theo a_y": "picks candidate by a_y", "đỉnh tại tiếp điểm": "peak at tangent point",
    # mlp
    "Đầu vào": "Inputs", "trạng thái, lane, offset": "state, lane, offset", "Dựng bài toán": "Build problem",
    "trọng số w, ràng buộc": "weights w, constraints", "Khởi tạo x⁰": "Initialise x⁰", "nghiệm chu kỳ trước": "previous-cycle solution",
    "ADMM, k vòng": "ADMM, k iterations", "giải KKT, kẹp, cập nhật": "KKT solve, clip, update",
    "tích phân thành path": "integrate to path", "MLP thêm vào": "MLP adds to", "hoặc thay thế": "or replaces",
    "28 đặc trưng": "28 features", "trạng thái, hành lang": "state, corridor", "② trọng số": "② weights",
    "thay w cố định": "replaces fixed w", "① jerk khởi tạo": "① initial jerk", "thay nghiệm chu kỳ trước": "replaces previous solution",
    "③ jerk trực tiếp": "③ direct jerk", "bỏ dựng bài toán và ADMM": "skips build and ADMM",
    "một MLP chung, huấn luyện trên nghiệm QP 1000 vòng": "one shared MLP, trained on 1000-iteration QP solutions",
    "① và ② vẫn giải QP; ③ không có QP (đối chứng)": "① and ② still solve a QP; ③ has no QP (control)",
    "không QP": "no QP", "trọng số": "weights",
    "140 kịch bản sinh riêng, 9 879 cửa sổ. Nhãn: nghiệm QP 1000 vòng. Không dùng dòng hay seed của bộ kiểm.": "140 purpose-generated scenarios, 9 879 windows. Labels: 1000-iteration QP solutions. No test-suite rows or seeds used.",
    "float32, C11, không heap": "float32, C11, no heap",
    # overview
    "Mỗi điểm là": "Each point is the", "trung bình toàn bộ phần test": "mean over the whole test part",
    "(50 đến 64 lượt) của một thuật toán. Trục thường, bắt đầu từ 0; mũi tên ở góc biểu đồ chỉ hướng tốt hơn. Từng lượt xem ở các phần sau.": "(50 to 64 runs) of one algorithm. Normal axes starting at 0; the arrow in the chart corner points toward better. Individual runs appear in the parts that follow.",
    "Thước đen là dung sai của study: hai điểm gần nhau hơn thước thì chưa phân biệt được.": "The black ruler is the study tolerance: points closer than the ruler cannot be told apart.",
    "jerk khởi tạo": "initial jerk", "Chọn trọng số": "Weight selection", "w theo tình huống": "w per situation",
    "Trực tiếp †": "Direct †", "không QP, đối chứng": "no QP, control",
    # names
    "150 vòng (mặc định)": "150 iterations (default)", "MLP chọn trọng số": "MLP weight selection",
    "MLP trực tiếp (đối chứng) †": "MLP direct (control) †", "MLP trực tiếp †": "MLP direct †",
    "QP khởi tạo nguội": "QP cold start", "QP khởi tạo nguội · phần 2": "QP cold start · part 2",
    "khởi tạo dịch thời gian": "time-shifted start",
    # strip charts
    "Khoảng cách tới vạch": "Distance to lane line", "PP-SWR-070 · DLC nhỏ nhất, m": "PP-SWR-070 · minimum DLC, m",
    "lớn hơn là an toàn hơn": "larger is safer", "Gia tốc ngang lớn nhất": "Peak lateral acceleration",
    "PP-SWR-068 · của xe, m/s²": "PP-SWR-068 · of the vehicle, m/s²", "nhỏ hơn là êm hơn": "smaller is smoother",
    "Lệch tâm làn của path": "Path offset from lane centre", "PP-SWR-050 · lớn nhất 0–1 s, m": "PP-SWR-050 · maximum over 0–1 s, m",
    "nhỏ hơn là sát tâm hơn": "smaller is closer to centre", "Jerk của path, RMS": "Path jerk, RMS",
    "Jerk của path, lớn nhất": "Path jerk, peak", "PP-SWR-004 · trung bình 0,5 s, m/s³": "PP-SWR-004 · 0.5 s mean, m/s³",
    "Jerk ngang của xe": "Vehicle lateral jerk", "PP-SWR-069 · lớn nhất, m/s³": "PP-SWR-069 · peak, m/s³",
    "Tốc độ quay vô lăng": "Steering wheel rate", "chạm vạch": "touching line",
    "mỗi chấm là một lượt test": "each dot is one test run", "trung bình": "mean",
    "khoảng trung bình qua lưới calibration": "range of means across the calibration grid", "giới hạn": "limit",
    "số bên phải: trung bình": "number on the right: mean", "xám: phần trước": "grey: previous part",
    "mỗi hàng ba làn, từ trên xuống: VP-0, VP-3, VP-5": "each row has three lanes, top to bottom: VP-0, VP-3, VP-5",
    "trung bình của profile": "mean per profile",
    "số bên phải: chênh lớn nhất giữa các profile": "number on the right: largest spread between profiles",
    "vạch đen gần nhau: ít phụ thuộc xe": "close ticks: little vehicle effect",
    "lượt xấu nhất": "worst run",
    # failures
    "lượt trượt ít nhất một requirement": "run fails at least one requirement", "đạt": "pass",
    "mỗi vạch là một lượt test, cùng thứ tự ở mọi hàng": "each bar is one test run, same order in every row",
    "Mã PP-SWR:": "PP-SWR codes:", "a_y path ở cua gắt ·": "path a_y in sharp curves ·", "Path liên tục ·": "Path continuity ·",
    "DLC và a_y ·": "DLC and a_y ·", "Giữ LCC khi vào lệch ·": "LCC stays on when engaging off-centre ·",
    "Lệch tránh xe lớn ·": "Offset away from large vehicle ·", "Không lệch về xe lớn ·": "No offset toward large vehicle ·",
    "Dời sớm trước xe lớn ·": "Shift early before large vehicle ·", "Coast sau FOLLOW": "Coast after FOLLOW",
    "Path liên tục": "Path continuity",
    "† LCC lái ít chu kỳ hơn mốc, chỉ số chỉ tính phần còn lái": "† LCC drove fewer cycles than the reference run; metrics only cover the cycles it drove",
    "mỗi điểm là trung bình các lượt test": "each point is the mean over test runs",
    "hình lồng nhau: kết quả gần như trùng": "nested shapes: nearly identical results",
    # cost
    "Thời gian tính": "Compute time", "p99 mỗi chu kỳ, ms; chu kỳ 25 ms": "p99 per cycle, ms; 25 ms cycle",
    "nhỏ hơn là nhẹ hơn; vạch: trung vị": "smaller is lighter; tick: median", "nhỏ hơn là nhẹ hơn": "smaller is lighter",
    "hết chu kỳ": "end of cycle", "Bộ nhớ state (RAM)": "State memory (RAM)", "Thư viện (flash)": "Library (flash)",
    "Trọng số MLP": "MLP weights", "KB, nằm trong thư viện": "KB, included in library",
    "thời gian đo trên laptop với 2 job, không chuyển thẳng sang ECU": "timing measured on a laptop with 2 jobs; does not transfer directly to the ECU",
    # iterations / activation
    "lệch so với nghiệm 1000 vòng, thang log": "deviation from the 1000-iteration solution, log scale",
    "p99 thời gian tính mỗi chu kỳ [ms]": "p99 compute time per cycle [ms]",
    "chấm lớn: lệch trung bình": "large dot: mean deviation",
    "chấm nhỏ: từng lượt vòng hở (lệch lớn nhất)": "small dot: each open-loop run (largest deviation)",
    "số cạnh chấm: số vòng ADMM": "number beside dot: ADMM iterations",
    "chu kỳ có path khác quintic, cấu hình mặc định": "cycles whose path differs from quintic, default configuration",
    # overview chart axes
    "DLC nhỏ nhất của xe [m] · lớn hơn là tốt hơn →": "Minimum vehicle DLC [m] · larger is better →",
    "jerk ngang lớn nhất của xe [m/s³] · ← nhỏ hơn là tốt hơn": "peak vehicle lateral jerk [m/s³] · ← smaller is better",
    "lệch tâm làn của path [m] · ← nhỏ hơn là tốt hơn": "path offset from lane centre [m] · ← smaller is better",
    "a_y lớn nhất của xe [m/s²] · ← nhỏ hơn là tốt hơn": "peak vehicle a_y [m/s²] · ← smaller is better",
    "p99 thời gian tính [ms] · ← nhỏ hơn là tốt hơn": "p99 compute time [ms] · ← smaller is better",
    "số lượt trượt requirement (trên 64) · ← nhỏ hơn là tốt hơn": "requirement-failing runs (out of 64) · ← smaller is better",
    "tốt hơn ↘": "better ↘", "tốt hơn ↗": "better ↗", "↖ tốt hơn": "↖ better", "↙ tốt hơn": "↙ better",
    # aria
    "họ thuật toán": "algorithm family", "QP trong hành lang": "QP inside the corridor",
    "kiến trúc QP và ba chỗ MLP thêm vào hoặc thay thế": "QP architecture and the three places the MLP adds or replaces",
    "lượt trượt requirement": "requirement-failing runs", "lệch so với nghiệm 1000 vòng theo p99": "deviation from the 1000-iteration solution versus p99",
    "quintic cộng hiệu chỉnh dạng driver model": "quintic plus a driver-model correction",
    "quintic nối trạng thái đầu với tâm làn": "quintic joining the initial state to the lane centre",
    "tỉ lệ chu kỳ có tác động": "share of cycles affected",
    "DLC nhỏ nhất của xe [m] và jerk ngang lớn nhất của xe [m/s³]": "Minimum vehicle DLC [m] and peak vehicle lateral jerk [m/s³]",
    "lệch tâm làn của path [m] và a_y lớn nhất của xe [m/s²]": "Path offset from lane centre [m] and peak vehicle a_y [m/s²]",
    "p99 thời gian tính [ms] và jerk ngang lớn nhất của xe [m/s³]": "p99 compute time [ms] and peak vehicle lateral jerk [m/s³]",
    "số lượt trượt requirement (trên 64) và DLC nhỏ nhất của xe [m]": "Requirement-failing runs (out of 64) and minimum vehicle DLC [m]",
}

# Câu động: (mẫu tiếng Việt, thay thế).
RULES = [
    (r"PP-TS-031 · phần test, (\d+) lượt mỗi cấu hình", r"PP-TS-031 · test part, \1 runs per configuration"),
    (r"^Phần (\d) / 4$", r"Part \1 / 4"),
    (r"^Phần (\d) · (.+)$", r"Part \1 · \2"),
    (r"^n = (\d+) lượt$", r"n = \1 runs"),
    (r"^(\d+) / (\d+) lượt$", r"\1 / \2 runs"),
    (r"^cao nhất, (VP-\d)$", r"highest, \1"),
    (r"^thấp nhất, (VP-\d)$", r"lowest, \1"),
    (r"^cả (\d+) cấu hình trong lưới: (.+)$", r"all \1 grid configurations: \2"),
    (r"^† (.+?): LCC lái ít chu kỳ hơn lượt chạy mốc ở (\d+)/(\d+) lượt \(nhiều nhất (\d+) chu kỳ\); chỉ số chỉ tính phần còn lái$",
     r"† \1: LCC drove fewer cycles than the reference run in \2/\3 runs (up to \4 cycles); metrics only cover the cycles it drove"),
    (r"^Đếm trên (.+?) chu kỳ của các lượt vòng hở: so từng chu kỳ với path của quintic_duration cùng đầu vào\.$",
     r"Counted over \1 cycles of the open-loop runs: each cycle compared with the quintic_duration path for the same input."),
    (r"^dung sai ngang ([\d,]+)$", r"tolerance x \1"),
    (r"^dung sai dọc ([\d,]+)$", r"tolerance y \1"),
]

# Mảnh nhỏ thay trong chữ còn lại (dài trước).
SUBS = [
    ("MLP trực tiếp (đối chứng)", "MLP direct (control)"), ("QP khởi tạo nguội", "QP cold start"),
    ("MLP chọn trọng số", "MLP weight selection"), ("phần 1", "part 1"), ("phần 2", "part 2"),
    ("Quintic · ", "Quintic · "), (" vòng", " iterations"),
]

_VIET = re.compile("[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.I)
_WORDS = re.compile(r"\b(?:quan|sau|của|cua|vòng|lượt|phần|trọng|hành|chu|kỳ)\b")


def _num(s: str) -> str:
    s = re.sub(r"(\d),(\d)", r"\1.\2", s)             # 0,25 -> 0.25
    return re.sub(r"(\d) (\d{3})(?!\d)", r"\1,\2", s)      # 9 475 -> 9,475


def _text(t: str, miss: list[str]) -> str:
    core = t.strip()
    if not core:
        return t
    lead, tail = t[:len(t) - len(t.lstrip())], t[len(t.rstrip()):]
    raw = html.unescape(core)
    out = EXACT.get(raw)
    if out is None:
        for pat, rep in RULES:
            if re.search(pat, raw):
                out = re.sub(pat, rep, raw)
                break
    if out is None:
        out = raw
    if out not in EXACT.values():
        for a, b in SUBS:
            out = out.replace(a, b)
    if out == raw and (_VIET.search(out) or _WORDS.search(out)):
        miss.append(raw)
    return lead + html.escape(_num(out), quote=False) + tail


def translate(page: str) -> tuple[str, list[str]]:
    """Dịch các text node và aria-label; bỏ qua khối <style>. Trả (html, các chữ chưa dịch)."""
    miss: list[str] = []
    head, _, rest = page.partition("</style>")
    rest = re.sub(r">([^<>]+)<", lambda m: ">" + _text(m.group(1), miss) + "<", rest)
    head = re.sub(r"<title>([^<]+)</title>", lambda m: "<title>" + _text(m.group(1), miss) + "</title>", head)

    def aria(m):
        return 'aria-label="' + _text(html.unescape(m.group(1)), miss) + '"'
    rest = re.sub(r'aria-label="([^"]*)"', aria, rest)
    out = head + "</style>" + rest
    return out.replace('<html lang="vi">', '<html lang="en">'), sorted(set(miss))
