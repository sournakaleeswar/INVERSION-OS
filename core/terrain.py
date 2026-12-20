from typing import Any, Dict, List, Optional


def analyze_terrain_grid(grid: Optional[List[List[float]]]) -> Dict[str, Any]:
    """Compute a 5x5 terrain depression proxy (center vs surrounding rim)."""
    if not grid or not all(len(row) == len(grid) for row in grid):
        return {
            "available": False,
            "center_m": None,
            "mean_m": None,
            "min_m": None,
            "max_m": None,
            "relief_m": None,
            "depression_depth_m": None,
            "basin_score": None,
            "terrain_class": "UNKNOWN",
        }

    n = len(grid)
    mid = n // 2
    center = float(grid[mid][mid])
    flat = [float(v) for row in grid for v in row]
    rim = [
        float(grid[r][c])
        for r in range(n)
        for c in range(n)
        if not (r == mid and c == mid)
    ]
    mean_rim = sum(rim) / len(rim) if rim else center
    depression_depth = round(mean_rim - center, 2)
    relief = round(max(flat) - min(flat), 2)
    # Normalize depression depth (0 to 100 scale, saturating at 25 m local dip)
    basin_score = round(max(0.0, min(100.0, (depression_depth / 25.0) * 100.0)), 1)

    if depression_depth >= 10:
        terrain_class = "STRONG_BASIN_PROXY"
    elif depression_depth >= 3:
        terrain_class = "MILD_DEPRESSION_PROXY"
    elif depression_depth <= -5:
        terrain_class = "ELEVATED_RIDGE_PROXY"
    else:
        terrain_class = "FLAT_PLAIN_PROXY"

    return {
        "available": True,
        "center_m": round(center, 2),
        "mean_m": round(sum(flat) / len(flat), 2),
        "min_m": round(min(flat), 2),
        "max_m": round(max(flat), 2),
        "relief_m": relief,
        "depression_depth_m": depression_depth,
        "basin_score": basin_score,
        "terrain_class": terrain_class,
    }
