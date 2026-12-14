"""Conservative device identification from the advertised product name."""

def identify_tracker(local_name: str | None) -> tuple[str, str] | None:
    if isinstance(local_name, str) and local_name.casefold() == 'battery tracker+':
        return ('Antigravity Batteries', 'Battery Tracker Plus')
    return None
