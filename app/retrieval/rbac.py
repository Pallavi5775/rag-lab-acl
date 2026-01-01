from datetime import datetime, timezone

def build_search_filter(user_roles: list[str]) -> str:
    base_filter = "status eq 'active'"

    if not user_roles:
        return f"{base_filter} and false"

    role_filter = " or ".join(
        [f"roles/any(r: r eq '{role}')" for role in user_roles]
    )

    # ISO-8601 UTC string (lexicographically sortable)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    return (
        f"{base_filter} "
        f"and ({role_filter}) "
    )


