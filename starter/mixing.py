"""CP5 · Trộn dữ liệu cùng ngân sách, ràng buộc bảo vệ F1, hiệu chuẩn ngưỡng và kiểm tra ECE."""
from __future__ import annotations

import numpy as np


def expected_calibration_error(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Tính sai số hiệu chuẩn kỳ vọng ECE (Expected Calibration Error — nối Buổi 05 & 09).

    Chia đoạn [0, 1] thành `n_bins` khoảng đều nhau. Với mỗi khoảng b có `n_b > 0` mẫu:
        `ECE = sum_b (n_b / N) * |acc(b) - conf(b)|`
    trong đó `acc(b)` là tỷ lệ nhãn thật y=1 trong khoảng b, `conf(b)` là xác suất dự đoán trung bình trong khoảng b.
    Lưu ý: phải nhân trọng số `n_b / N` cho từng khoảng, KHÔNG lấy trung bình cộng đều qua các khoảng!
    """
    y = np.asarray(y_true, dtype=float).ravel()
    p = np.clip(np.asarray(y_prob, dtype=float).ravel(), 0.0, 1.0)
    n = len(y)
    if n == 0:
        return 0.0
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    errs = []
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        m = (p >= lo) & (p <= hi if i == n_bins - 1 else p < hi)
        if int(np.sum(m)) > 0:
            errs.append(float(np.sum(m)) / n * abs(float(np.mean(y[m])) - float(np.mean(p[m]))))
    return float(np.sum(errs))


def make_same_budget_mix(
    real_X: np.ndarray,
    real_y: np.ndarray,
    synth_X: np.ndarray,
    synth_y: np.ndarray,
    alpha: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Tạo tập huấn luyện hỗn hợp có TỔNG TRỌNG SỐ cố định bằng đúng `B = len(real_y)`.

    Quy tắc (Slide 76 & 80 — so sánh cùng ngân sách cập nhật):
        - `alpha` phải nằm trong [0.0, 0.95] (ném `ValueError` nếu nằm ngoài đoạn).
        - Nếu `alpha <= 0.0` hoặc `len(synth_y) == 0`:
          trả về `(real_X.copy(), real_y.copy(), np.ones(len(real_y), dtype=float))`.
        - Nếu `alpha > 0.0` và `len(synth_y) > 0`:
          ghép nối `[real_X, synth_X]` và `[real_y, synth_y]` với trọng số sao cho tổng trọng số thật bằng
          `(1 - alpha) * B` và tổng trọng số tổng hợp bằng `alpha * B` (phân đều trong mỗi nguồn).
    """
    if not 0.0 <= alpha <= 0.95:
        raise ValueError("alpha must be in [0.0, 0.95]")
    if alpha <= 0 or not len(synth_y):
        return real_X.copy(), real_y.copy(), np.ones(len(real_y), dtype=float)
    B = len(real_y)
    return (np.vstack([real_X, synth_X]), np.concatenate([real_y, synth_y]),
            np.concatenate([np.full(B, 1 - alpha), np.full(len(synth_y), alpha * B / len(synth_y))]))


def select_mix_ratio(sweep_rows: list[dict], max_day_drop: float = 0.02) -> dict:
    """Chọn tỷ lệ trộn `alpha` tối ưu trên tập kiểm định thật với ràng buộc bảo vệ cả F1 lẫn Recall ban ngày.

    Mỗi phần tử trong `sweep_rows` là một dict có:
        `{"alpha": float, "day_clear_f1": float, "day_clear_recall": float, "night_rain_recall": float}`.
    (Nếu bản ghi không có `day_clear_f1`, dùng `day_clear_recall` làm chỉ số bảo vệ thay thế.)

    Quy tắc:
        1. Dòng gốc (baseline) là dòng có `alpha` nhỏ nhất (thường là `0.0`).
        2. Ngưỡng bảo vệ ban ngày: chỉ số bảo vệ `guard = day_clear_f1` không được tụt quá `max_day_drop`
           so với dòng gốc (`guard + 1e-12 >= base_guard - max_day_drop`), VÀ `day_clear_recall` cũng không tụt quá `max_day_drop`.
        3. Trong các dòng hợp lệ (`eligible`), chọn dòng có `night_rain_recall` lớn nhất; nếu hoà (chênh <= 1e-9),
           ưu tiên `alpha` nhỏ hơn.

    Trả về dict gồm:
        `selected_alpha`, `baseline_day_clear_f1`, `min_allowed_day_clear_f1`,
        `selected_night_rain_recall`, `selected_day_clear_f1`, `selected_day_clear_recall`,
        `eligible_alphas`, `rejected_alphas`.
    """
    if not sweep_rows:
        raise ValueError("sweep_rows must not be empty")
    rows = sorted(sweep_rows, key=lambda r: r["alpha"])
    base = rows[0]
    guard = lambda r: r.get("day_clear_f1", r["day_clear_recall"])
    eligible = [r for r in rows if guard(r) + 1e-12 >= guard(base) - max_day_drop
                and r["day_clear_recall"] + 1e-12 >= base["day_clear_recall"] - max_day_drop]
    best = eligible[0]
    for row in eligible[1:]:
        if row["night_rain_recall"] > best["night_rain_recall"] + 1e-9:
            best = row
    return {"selected_alpha": best["alpha"], "baseline_day_clear_f1": guard(base),
            "min_allowed_day_clear_f1": guard(base) - max_day_drop,
            "selected_night_rain_recall": best["night_rain_recall"],
            "selected_day_clear_f1": guard(best), "selected_day_clear_recall": best["day_clear_recall"],
            "eligible_alphas": [r["alpha"] for r in eligible],
            "rejected_alphas": [r["alpha"] for r in rows if r not in eligible]}


def calibrate_decision_threshold(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    slice_ids: np.ndarray,
    max_day_fpr: float = 0.05,
) -> dict:
    """Tìm ngưỡng quyết định `threshold*` trong lưới [0.15, 0.85] (bước 0.05, tức 15 mốc) trên tập kiểm định thật.

    Mục tiêu: tối đa hoá F1 trên lát cắt `night_rain` (mã 3) với ràng buộc tỷ lệ báo động giả ban ngày
    (`FPR = FP / (FP + TN)` trên `day_clear`, mã 0) phải `<= max_day_fpr`.
    Nếu không ngưỡng nào thoả `max_day_fpr`, chọn ngưỡng có `day_clear_fpr` nhỏ nhất.
    Khi hoà F1 đêm mưa (chênh <= 1e-9), ưu tiên ngưỡng gần `0.50` hơn.

    Trả về dict: `{"threshold": float, "night_rain_f1": float, "night_rain_recall": float, "day_clear_fpr": float}`.
    """
    from starter.audit import slice_metrics
    y, p, slices = map(np.asarray, (y_true, y_prob, slice_ids))
    day_neg = (slices == 0) & (y == 0)
    rows = []
    for threshold in np.linspace(0.15, 0.85, 15):
        nr = slice_metrics(y, p, slices, threshold)["per_slice"]["night_rain"]
        fpr = float(np.mean(p[day_neg] >= threshold)) if day_neg.any() else 0.0
        rows.append({"threshold": float(threshold), "night_rain_f1": nr["f1"],
                     "night_rain_recall": nr["recall"], "day_clear_fpr": fpr})
    eligible = [r for r in rows if r["day_clear_fpr"] <= max_day_fpr]
    if not eligible:
        minimum = min(r["day_clear_fpr"] for r in rows)
        eligible = [r for r in rows if r["day_clear_fpr"] == minimum]
    best_f1 = max(r["night_rain_f1"] for r in eligible)
    ties = [r for r in eligible if best_f1 - r["night_rain_f1"] <= 1e-9]
    return min(ties, key=lambda r: (round(abs(r["threshold"] - 0.5), 12), r["threshold"]))


def build_v2_recipe(
    real_train_X: np.ndarray,
    real_train_y: np.ndarray,
    real_train_slices: np.ndarray,
    real_val_X: np.ndarray,
    real_val_y: np.ndarray,
    real_val_slices: np.ndarray,
    real_unlabeled_nr: np.ndarray,
    gen_pack: dict,
    sim_embs: np.ndarray,
    sim_labels: np.ndarray,
) -> dict:
    """[THỬ THÁCH MỞ · CHẤM BẰNG GÓI RELEASE CUỐI BUỔI] Tự thiết kế trọn gói công thức huấn luyện `det-v2`.

    Bối cảnh thực chiến (không cho sẵn công thức hay tham số cứng):
        Cuối buổi, giảng viên sẽ phát hành gói dữ liệu ẩn (`t4d27-final-eval-pack.zip`) trên GitHub Releases
        chứa các tình huống vận hành khắc nghiệt hơn nhiều so với dữ liệu mẫu (có thể gặp tỷ lệ nhiễu nhãn
        ảo giác cao hơn, dữ liệu sim hỏng nặng hơn, lệch lớp cực đoan, độ rớt cảm biến cao hoặc nhóm ban ngày
        rất nhạy với báo động giả).

    Nhiệm vụ:
        Từ dữ liệu đầu vào (được phép dùng mọi hàm đã viết ở `starter/` và `lib.model.train_detector_head`),
        hãy tự thiết kế chiến lược làm sạch, cân bằng, thích nghi miền, trộn dữ liệu và hiệu chuẩn ngưỡng
        để trả về một bộ tham số mô hình tổng quát tốt trên tập kiểm tra ẩn chưa biết trước:
            `{"w": np.ndarray (D,), "b": float, "threshold": float}`

    Tiêu chí chấm phân bậc liên tục trên gói Release cuối buổi:
        - Tối đa hoá `night_rain` F1 trên tập kiểm tra ẩn,
        - Bảo vệ `day_clear` F1 không tụt quá ngưỡng,
        - Giữ sai số hiệu chuẩn `ECE` thấp (không đoán quá tự tin sai lệch).
    """
    from lib.model import train_detector_head
    from starter import audit, curation, label_trust, sim_adapt

    # All choices use real validation only; no held-out test labels are needed.
    trusted, _ = label_trust.filter_label_trust(gen_pack)
    trusted &= np.isfinite(gen_pack["emb"]).all(axis=1)
    curated, _ = curation.dedup_and_decontaminate(gen_pack["emb"], trusted, real_val_X)
    sx, sy, _ = sim_adapt.sanitize_sim_pool(sim_embs, sim_labels)
    sources = []
    if curated.any():
        sources.append((gen_pack["emb"][curated], gen_pack["label"][curated]))
    if len(sy):
        gap = sim_adapt.estimate_real_gap(sx, real_unlabeled_nr)
        sources.append((sim_adapt.apply_targeted_dr(sx, gap, seed=12), sy))
    pools = list(sources)
    if len(sources) > 1:
        pools.append((np.vstack([s[0] for s in sources]), np.concatenate([s[1] for s in sources])))
    baseline = train_detector_head(real_train_X, real_train_y)
    base_metrics = audit.slice_metrics(real_val_y, baseline.predict_proba(real_val_X), real_val_slices)
    base_day = base_metrics["per_slice"]["day_clear"]
    best, best_threshold, best_utility = baseline, 0.5, -np.inf
    # Small fixed search avoids tailoring the recipe to a particular student ID.
    candidates = [(baseline, 0.0)]
    for X, y in pools:
        for alpha in (0.15, 0.30, 0.45, 0.65):
            Xm, ym, wm = make_same_budget_mix(real_train_X, real_train_y, X, y, alpha)
            candidates.append((train_detector_head(Xm, ym, wm), alpha))
    for head, alpha in candidates:
        probs = head.predict_proba(real_val_X)
        ece = expected_calibration_error(real_val_y, probs)
        for threshold in np.linspace(0.15, 0.85, 15):
            metrics = audit.slice_metrics(real_val_y, probs, real_val_slices, threshold)["per_slice"]
            day, night = metrics["day_clear"], metrics["night_rain"]
            if (day["f1"] + 1e-12 < base_day["f1"] - 0.02
                    or day["recall"] + 1e-12 < base_day["recall"] - 0.02):
                continue
            utility = night["f1"] - 0.20 * ece - 0.002 * alpha - 0.001 * abs(threshold - 0.5)
            if utility > best_utility + 1e-9:
                best, best_threshold, best_utility = head, float(threshold), utility
    return {"w": best.w.copy(), "b": float(best.b), "threshold": best_threshold}
