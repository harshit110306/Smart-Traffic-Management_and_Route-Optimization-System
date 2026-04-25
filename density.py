LOW_DENSITY_THRESHOLD = 5
MEDIUM_DENSITY_THRESHOLD = 15

def calculate_density(vehicle_count: int) -> str:
    """Calculates traffic density state based on the number of vehicles in frame."""
    if vehicle_count < LOW_DENSITY_THRESHOLD:
        return "LOW"
    elif vehicle_count < MEDIUM_DENSITY_THRESHOLD:
        return "MEDIUM"
    else:
        return "HIGH"