"""A small bounded Nelder-Mead optimizer for tuning smoothing parameters."""


def nelder_mead(func, start, bounds, step=0.15, max_iter=250, tol=1e-9):
    """Minimize func(list) inside box bounds; returns (best_point, best_value).

    Points are clipped into the bounds before every evaluation, which keeps
    smoothing weights valid without a constrained solver.
    """
    n = len(start)

    def clip(p):
        """Force every coordinate of p into its (low, high) bounds."""
        return [min(max(v, lo), hi) for v, (lo, hi) in zip(p, bounds)]

    simplex = [clip(start)]
    for i in range(n):
        p = list(simplex[0])
        lo, hi = bounds[i]
        p[i] = p[i] + step * (hi - lo) if p[i] + step * (hi - lo) <= hi else p[i] - step * (hi - lo)
        simplex.append(clip(p))
    scores = [func(p) for p in simplex]
    for _ in range(max_iter):
        order = sorted(range(n + 1), key=scores.__getitem__)
        simplex, scores = [simplex[i] for i in order], [scores[i] for i in order]
        if abs(scores[-1] - scores[0]) <= tol * (abs(scores[0]) + tol):
            break
        centroid = [sum(p[j] for p in simplex[:-1]) / n for j in range(n)]
        worst = simplex[-1]

        def move(coef):
            """Return centroid + coef * (worst - centroid), clipped to the bounds.

            A negative coef lands on the far side of the centroid from the worst
            point (reflection is -1, expansion -2); a positive coef moves toward it.
            """
            return clip([c + coef * (w - c) for c, w in zip(centroid, worst)])

        refl = move(-1.0)
        f_refl = func(refl)
        if f_refl < scores[0]:
            exp = move(-2.0)
            f_exp = func(exp)
            simplex[-1], scores[-1] = (exp, f_exp) if f_exp < f_refl else (refl, f_refl)
        elif f_refl < scores[-2]:
            simplex[-1], scores[-1] = refl, f_refl
        else:
            con = move(-0.5 if f_refl < scores[-1] else 0.5)
            f_con = func(con)
            if f_con < min(f_refl, scores[-1]):
                simplex[-1], scores[-1] = con, f_con
            else:  # shrink toward best
                best = simplex[0]
                simplex = [best] + [clip([b + 0.5 * (p - b) for b, p in zip(best, q)])
                                    for q in simplex[1:]]
                scores = [scores[0]] + [func(p) for p in simplex[1:]]
    i = min(range(n + 1), key=scores.__getitem__)
    return simplex[i], scores[i]
