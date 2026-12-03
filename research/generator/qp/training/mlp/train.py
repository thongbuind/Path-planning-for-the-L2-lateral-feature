"""Huấn luyện MLP luồng C (3×64 ReLU đối xứng gương, Physics-Informed Loss), chuẩn hóa đóng băng theo train,
chọn epoch theo validation in-domain. Báo loss train/validation/ngoài miền và sai số theo đơn vị vật lý
(jerk, gia tốc ngang a, lệch d trên 0–1 s và 3 s, tách riêng các pha quá độ / ổn định / FOLLOW).
"""

import argparse
import json

import numpy as np

import common
import model as mlp
from common import DT, N, OUT

CONFIG = {"hidden": [common.H, common.H, common.H], "activation": "relu", "mirror_symmetric": True,
          "epochs": 250, "batch": 128, "lr": 2e-3, "lr_final": 1e-5, "adam": [0.9, 0.999, 1e-8],
          "l2": 2e-3, "seed": 100, "lambda_a": 0.5, "lambda_d": 5.0, "d_scale": 0.02, "a_scale": 0.2,
          "transient_weight": 2.0, "step_weights": "early", "train_in_domain_only": True,
          "select": "d_err 0-1s p99 + jerk RMSE tren validation in-domain"}


def integrators() -> tuple[np.ndarray, np.ndarray]:
    """Ma trận tích phân exact từ jerk hằng từng đoạn ra d'' (M_a) và d (M_d)."""
    ma = np.zeros((N, N), dtype=np.float64)
    md = np.zeros((N, N), dtype=np.float64)
    for k in range(N):
        t = (k + 1) * DT
        for i in range(k + 1):
            tau = t - i * DT
            ma[k, i] = DT
            md[k, i] = ((tau ** 3) - ((tau - DT) ** 3)) / 6.0
    return ma, md


def step_weights(kind: str) -> np.ndarray:
    k = np.arange(N)
    if kind == "uniform":
        return np.ones(N)
    if kind == "early":  # Các bước đầu quyết định lệch d trên 0–1 s; tổng trọng số vẫn là N.
        w = 1.0 + 4.0 * np.exp(-k / 5.0)
        return w * N / w.sum()
    raise ValueError(kind)


def _sample_weights(x: np.ndarray, flags: np.ndarray | None, transient_weight: float) -> np.ndarray:
    w = np.ones(len(x), dtype=np.float64)
    if transient_weight == 1.0:
        return w
    from_old = x[:, 44] > 0.5
    recentering = x[:, 42] > 0.5
    follow = x[:, 43] > 0.5
    high_ay = np.max(np.abs(x[:, 21:28]), axis=1) > 1.5
    if flags is not None:
        from_old = from_old & (flags[:, 0] > 0.5)
    mask = (~from_old) | recentering | follow | high_ay
    w[mask] = transient_weight
    return w


def load(path=OUT / "dataset.npz") -> dict:
    with np.load(path) as d:
        return {k: d[k] for k in d.files}


def out_scale_of(y: np.ndarray) -> np.ndarray:
    """σ nhãn đối xứng gương (trung bình 0): căn của trung bình y²; sàn 1e-3 m/s³."""
    return np.maximum(np.sqrt(np.mean(y.astype(float) ** 2, axis=0)), 1e-3)


def _slice_stats(pred: np.ndarray, y: np.ndarray, d_err: np.ndarray, a_err: np.ndarray) -> dict:
    if len(y) == 0:
        return {"n": 0}
    win = d_err[:, :10].max(axis=1)
    return {
        "n": int(len(y)),
        "jerk_rmse": float(np.sqrt(np.mean((pred - y) ** 2))),
        "d_err_0_1s_p50_mm": float(np.percentile(win, 50) * 1e3),
        "d_err_0_1s_p95_mm": float(np.percentile(win, 95) * 1e3),
        "d_err_0_1s_p99_mm": float(np.percentile(win, 99) * 1e3),
        "d_err_0_1s_max_mm": float(win.max() * 1e3),
        "d_err_3s_p50_mm": float(np.percentile(d_err[:, -1], 50) * 1e3),
        "d_err_3s_p99_mm": float(np.percentile(d_err[:, -1], 99) * 1e3),
        "a_err_max_p99": float(np.percentile(a_err.max(axis=1), 99)),
    }


def metrics(params, norm, scale, x, y, start, drive=None) -> dict:
    if len(x) == 0:
        return {"n": 0}
    pred = mlp.forward(params, norm, x, scale)
    inside = mlp.in_domain(norm, x)
    dn = (pred - y) / scale
    ma, _ = integrators()
    d_err = np.abs(common.integrate(start, pred) - common.integrate(start, y))
    a_err = np.abs((pred - y) @ ma.T)
    win = d_err[:, :10].max(axis=1)  # t = 0,1 … 1,0 s
    out = {"n": int(len(x)), "loss": float(np.mean(np.sum(dn * dn, axis=1))),
           "loss_in_domain": float(np.mean(np.sum(dn[inside] ** 2, axis=1))) if inside.any() else None,
           "in_domain_share": float(inside.mean()),
           "jerk_rmse": float(np.sqrt(np.mean((pred - y) ** 2))),
           "d_err_0_1s_p50": float(np.percentile(win, 50)), "d_err_0_1s_p99": float(np.percentile(win, 99)),
           "d_err_0_1s_max": float(win.max()), "d_err_3s_p50": float(np.percentile(d_err[:, -1], 50)),
           "label_jerk_rms": float(np.sqrt(np.mean(y ** 2)))}
    if drive is not None:
        dd = np.abs(common.integrate(start, drive) - common.integrate(start, y))[:, :10].max(axis=1)
        out["drive150_d_err_0_1s_p50"] = float(np.percentile(dd, 50))
        out["drive150_d_err_0_1s_p99"] = float(np.percentile(dd, 99))
    zero = np.abs(common.integrate(start, np.zeros_like(y)) - common.integrate(start, y))[:, :10].max(axis=1)
    out["zero_jerk_d_err_0_1s_p50"] = float(np.percentile(zero, 50))
    if inside.any():
        in_stats = _slice_stats(pred[inside], y[inside], d_err[inside], a_err[inside])
        out["in_domain"] = {
            "jerk_rmse": in_stats["jerk_rmse"],
            "d_err_0_1s_p50": float(np.percentile(win[inside], 50)),
            "d_err_0_1s_p95": float(np.percentile(win[inside], 95)),
            "d_err_0_1s_p99": float(np.percentile(win[inside], 99)),
            "d_err_0_1s_max": float(win[inside].max()),
            "d_err_3s_p50": float(np.percentile(d_err[inside, -1], 50)),
            "d_err_3s_p99": float(np.percentile(d_err[inside, -1], 99)),
            "a_err_max_p99": in_stats["a_err_max_p99"],
            "zero_jerk_d_err_0_1s_p50": float(np.percentile(zero[inside], 50)),
            "zero_jerk_d_err_0_1s_p99": float(np.percentile(zero[inside], 99)),
            "slices": {
                "cold_no_old": _slice_stats(pred[inside & (x[:, 44] < 0.5)], y[inside & (x[:, 44] < 0.5)],
                                            d_err[inside & (x[:, 44] < 0.5)], a_err[inside & (x[:, 44] < 0.5)]),
                "steady_from_old": _slice_stats(pred[inside & (x[:, 44] > 0.5)], y[inside & (x[:, 44] > 0.5)],
                                                d_err[inside & (x[:, 44] > 0.5)], a_err[inside & (x[:, 44] > 0.5)]),
                "follow": _slice_stats(pred[inside & (x[:, 43] > 0.5)], y[inside & (x[:, 43] > 0.5)],
                                       d_err[inside & (x[:, 43] > 0.5)], a_err[inside & (x[:, 43] > 0.5)]),
                "recentering": _slice_stats(pred[inside & (x[:, 42] > 0.5)], y[inside & (x[:, 42] > 0.5)],
                                            d_err[inside & (x[:, 42] > 0.5)], a_err[inside & (x[:, 42] > 0.5)]),
                "high_ay": _slice_stats(pred[inside & (np.max(np.abs(x[:, 21:28]), axis=1) > 1.5)],
                                        y[inside & (np.max(np.abs(x[:, 21:28]), axis=1) > 1.5)],
                                        d_err[inside & (np.max(np.abs(x[:, 21:28]), axis=1) > 1.5)],
                                        a_err[inside & (np.max(np.abs(x[:, 21:28]), axis=1) > 1.5)]),
            },
        }
    return out


def train(data: dict, config: dict = CONFIG, log=print) -> dict:
    import torch

    split = data["split"]
    tr, va, od = (split == "train"), (split == "validation"), (split == "ood")
    x = data["x"].astype(float)
    y = data["y"].astype(float)
    start = data["start"].astype(float)
    flags = data.get("flags")
    norm = mlp.normaliser(x[tr])
    scale = out_scale_of(y[tr])
    rng = np.random.default_rng(config["seed"])
    init_p = mlp.init(rng)

    fit = (tr & mlp.in_domain(norm, x)) if config["train_in_domain_only"] else tr
    sel = va & mlp.in_domain(norm, x)
    sw_all = _sample_weights(x, flags, float(config.get("transient_weight", 2.0)))

    torch.manual_seed(int(config["seed"]))
    dtype = torch.float64
    mean_t = torch.tensor(norm["mean"], dtype=dtype)
    inv_std_t = torch.tensor(norm["inv_std"], dtype=dtype)
    scale_t = torch.tensor(scale, dtype=dtype)
    ma_np, md_np = integrators()
    ma_t = torch.tensor(ma_np, dtype=dtype)
    md_t = torch.tensor(md_np, dtype=dtype)
    wj_t = torch.tensor(step_weights(config["step_weights"]), dtype=dtype)
    wd_np = np.where(np.arange(N) < 10, 5.0, 0.5)
    wd_np = wd_np * N / wd_np.sum()
    wd_t = torch.tensor(wd_np, dtype=dtype)
    wa_t = torch.tensor(step_weights(config["step_weights"]), dtype=dtype)

    tp = {k: torch.tensor(v, dtype=dtype, requires_grad=True) for k, v in init_p.items()}
    opt = torch.optim.AdamW(list(tp.values()), lr=float(config["lr"]),
                            betas=(float(config["adam"][0]), float(config["adam"][1])),
                            eps=float(config["adam"][2]), weight_decay=float(config["l2"]))
    epochs = int(config["epochs"])
    batch_sz = int(config["batch"])
    steps_per_epoch = int(np.ceil(fit.sum() / batch_sz))
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, epochs * steps_per_epoch),
                                                       eta_min=float(config["lr_final"]))

    x_fit = torch.tensor(x[fit], dtype=dtype)
    xm_fit = torch.tensor(mlp.mirror(x[fit]), dtype=dtype)
    y_fit = torch.tensor(y[fit], dtype=dtype)
    sw_fit = torch.tensor(sw_all[fit], dtype=dtype)

    x_val = torch.tensor(x[sel], dtype=dtype)
    xm_val = torch.tensor(mlp.mirror(x[sel]), dtype=dtype)
    y_val = torch.tensor(y[sel], dtype=dtype)

    def forward_t(xr: torch.Tensor, xmr: torch.Tensor) -> torch.Tensor:
        def branch(r: torch.Tensor) -> torch.Tensor:
            xn = (r - mean_t) * inv_std_t
            h1 = torch.relu(xn @ tp["w1"].T + tp["b1"])
            h2 = torch.relu(h1 @ tp["w2"].T + tp["b2"])
            return torch.relu(h2 @ tp["w3"].T + tp["b3"])
        return (0.5 * (branch(xr) - branch(xmr)) @ tp["w4"].T) * scale_t

    lam_a = float(config.get("lambda_a", 1.0))
    lam_d = float(config.get("lambda_d", 2.0))
    d_scale = float(config.get("d_scale", 0.02))
    a_scale = float(config.get("a_scale", 0.2))

    def batch_loss(pred: torch.Tensor, yb: torch.Tensor, sw: torch.Tensor) -> torch.Tensor:
        err = pred - yb
        err_j = err / scale_t
        lj = torch.sum(wj_t * (err_j * err_j), dim=1)
        ea = (err @ ma_t.T) / a_scale
        la = torch.sum(wa_t * (ea * ea), dim=1)
        ed = (err @ md_t.T) / d_scale
        ld = torch.sum(wd_t * (ed * ed), dim=1)
        return torch.mean(sw * (lj + lam_a * la + lam_d * ld))

    best, history = None, []
    n_fit = len(x_fit)
    for epoch in range(epochs):
        perm = torch.randperm(n_fit)
        for s in range(steps_per_epoch):
            idx_b = perm[s * batch_sz:(s + 1) * batch_sz]
            opt.zero_grad()
            pred_b = forward_t(x_fit[idx_b], xm_fit[idx_b])
            loss = batch_loss(pred_b, y_fit[idx_b], sw_fit[idx_b])
            loss.backward()
            opt.step()
            sched.step()
        with torch.no_grad():
            pt = forward_t(x_fit, xm_fit)
            lt = float(batch_loss(pt, y_fit, sw_fit))
            pv = forward_t(x_val, xm_val)
            lv = float(batch_loss(pv, y_val, torch.ones(len(x_val), dtype=dtype)))
            ev = pv - y_val
            d01 = torch.abs(ev @ md_t[:10].T).max(dim=1).values
            p99_mm = float(torch.quantile(d01, 0.99)) * 1e3
            p50_mm = float(torch.quantile(d01, 0.50)) * 1e3
            jrmse = float(torch.sqrt(torch.mean(ev * ev)))
            # Tiêu chí chọn epoch: kết hợp p99 lệch 0-1s [m] và jerk RMSE.
            score = (p99_mm / 100.0) + jrmse
        history.append({"epoch": epoch + 1, "train": lt, "validation": lv,
                        "val_d01_p50_mm": p50_mm, "val_d01_p99_mm": p99_mm, "val_jerk_rmse": jrmse})
        if (epoch + 1) % 25 == 0 or epoch == 0 or epoch + 1 == epochs:
            log(f"epoch {epoch + 1:3d}: train {lt:.3f} val {lv:.3f} | p50={p50_mm:.2f}mm p99={p99_mm:.2f}mm jRMSE={jrmse:.4f}")
        if best is None or score < best[0]:
            best = (score, epoch + 1, {k: p.detach().cpu().numpy().copy() for k, p in tp.items()})

    params = best[2]
    result = {"config": config, "history": history, "best_epoch": best[1], "params": params, "norm": norm,
              "out_scale": scale}
    result["metrics"] = {name: metrics(params, norm, scale, x[mk], y[mk], start[mk], data["drive"][mk].astype(float))
                         for name, mk in (("train", tr), ("validation", va), ("ood", od))}
    if od.any():
        fast = od & (data["speed"] > 138 / 3.6)
        result["metrics"]["ood_speed"] = metrics(params, norm, scale, x[fast], y[fast], start[fast])
        result["metrics"]["ood_other"] = metrics(params, norm, scale, x[od & ~fast], y[od & ~fast], start[od & ~fast])
    return result


def save(result: dict, path) -> None:
    flat = {f"p_{k}": v for k, v in result["params"].items()}
    flat.update({f"n_{k}": v for k, v in result["norm"].items()})
    flat["out_scale"] = result["out_scale"]
    np.savez(path, **flat, meta=json.dumps({k: result[k] for k in ("config", "history", "best_epoch", "metrics")}))


def load_model(path) -> dict:
    with np.load(path) as d:
        return {"params": {k[2:]: d[k] for k in d.files if k.startswith("p_")},
                "norm": {k[2:]: d[k] for k in d.files if k.startswith("n_")},
                "out_scale": d["out_scale"], "meta": json.loads(str(d["meta"]))}


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the stream-C MLP (numpy)")
    parser.add_argument("--out", default=str(OUT / "model.npz"))
    parser.add_argument("--set", action="append", default=[], help="key=value (JSON) ghi đè CONFIG")
    args = parser.parse_args()
    config = dict(CONFIG)
    for item in args.set:
        key, value = item.split("=", 1)
        config[key] = json.loads(value)
    import slots
    with slots.hold(1, "mlp train"):
        result = train(load(), config)
    save(result, args.out)
    metrics_file = OUT / (str(args.out).rsplit("/", 1)[-1].replace(".npz", "") + "_metrics.json")
    if args.out == str(OUT / "model.npz"):
        metrics_file = OUT / "train_metrics.json"
    metrics_file.write_text(json.dumps({k: result[k] for k in ("config", "history", "best_epoch",
                                                                                "metrics")}, indent=1), encoding="utf-8")
    print(json.dumps(result["metrics"], indent=1))


if __name__ == "__main__":
    main()
