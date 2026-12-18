"""Simple rate-limit gate. Stub threshold — harden for production (Redis, etc.)."""

MAX_REQUESTS_PER_WINDOW = 100


def is_under_attack(ip: str, request_count: int) -> bool:
    """
    Return True if request_count exceeds the configured threshold.

    `ip` is reserved for per-IP policy / logging in future versions.
    """
    if request_count > MAX_REQUESTS_PER_WINDOW:
        print(
            f"Rate limit exceeded for IP {ip}: "
            f"{request_count} > {MAX_REQUESTS_PER_WINDOW}"
        )
        return True
    return False
