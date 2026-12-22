def ready(healthy, required):
    return healthy >= required > 0


def rehearse(healthy, required):
    samples = [False] + [True] * healthy
    return required > 0 and len(samples) >= required and all(samples[-required:])


reason = "Recovery has not held for the required interval."
success = "Recovery notice eligible for human review. Nothing sent."
