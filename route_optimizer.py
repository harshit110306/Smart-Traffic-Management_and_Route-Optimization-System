import time
import requests
import os

# Mappls API Key (Replace with your actual static REST API key from MapmyIndia)
MAPPLS_API_KEY = os.environ.get("MAPPLS_API_KEY", "YOUR_MAPPLS_API_KEY")
# Default Coordinates for real-world routing (Longitude,Latitude)
SOURCE_COORDS = "77.2090,28.6139"  # Example: Location of this traffic camera
DEST_COORDS = "77.2249,28.6139"    # Example: Target destination

_cached_route_str = None
_cached_route_coords = None
_last_api_call = 0
CACHE_DURATION = 60  # Cache API response for 60 seconds to prevent rate-limiting

def set_coordinates(source: str, dest: str):
    """Updates the global route coordinates and clears the current API cache."""
    global SOURCE_COORDS, DEST_COORDS, _cached_route_str, _cached_route_coords, _last_api_call
    SOURCE_COORDS = source
    DEST_COORDS = dest
    _cached_route_str = None
    _cached_route_coords = None
    _last_api_call = 0

def get_coordinates() -> tuple:
    return SOURCE_COORDS, DEST_COORDS

def get_mappls_route(alternatives=False) -> tuple:
    """Calls Mappls Direction API to get ETA, Distance, and Route Coordinates."""
    global _cached_route_str, _cached_route_coords, _last_api_call
    
    # Use cached response if within CACHE_DURATION to avoid spamming the API
    if time.time() - _last_api_call < CACHE_DURATION and _cached_route_str is not None:
        return _cached_route_str, _cached_route_coords
        
    if MAPPLS_API_KEY == "YOUR_MAPPLS_API_KEY":
        return "API Key Missing", []

    url = f"https://apis.mappls.com/advancedmaps/v1/{MAPPLS_API_KEY}/route_adv/driving/{SOURCE_COORDS};{DEST_COORDS}"
    # Request geojson to get literal coordinates instead of encoded polyline
    params = {
        "alternatives": "true" if alternatives else "false",
        "geometries": "geojson"
    }

    try:
        # timeout=5 ensures the video stream doesn't freeze waiting for the network
        response = requests.get(url, params=params, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if "routes" in data and len(data["routes"]) > 0:
                # If alternative is requested and available, use index 1, else 0
                route_idx = 1 if alternatives and len(data["routes"]) > 1 else 0
                route = data["routes"][route_idx]

                duration = route.get("duration", 0) / 60  # convert seconds to minutes
                distance = route.get("distance", 0) / 1000 # convert meters to km
                
                _cached_route_str = f"ETA: {duration:.1f}m ({distance:.1f}km)"
                
                # Extract GeoJSON coordinates [lon, lat] and convert to Leaflet's [lat, lon]
                geometry = route.get("geometry", {})
                if isinstance(geometry, dict) and "coordinates" in geometry:
                    _cached_route_coords = [[pt[1], pt[0]] for pt in geometry["coordinates"]]
                else:
                    _cached_route_coords = []

                _last_api_call = time.time()
                return _cached_route_str, _cached_route_coords
        return "No Route Found", []
    except Exception as e:
        print(f"Error fetching Mappls route: {e}")
        return "Routing Error", []

def suggest_route(signal: str, density: str) -> tuple:
    """Provides a smart route recommendation and geometry based on current traffic state."""
    if signal == "UNKNOWN":
        return "UNKNOWN", []

    # We always fetch a route to draw on the map, even if yielding or showing caution.
    if "AMBULANCE" in signal:
        mappls_eta, coords = get_mappls_route(alternatives=False)
        return f"ROUTE 1 (Signal) | YIELD | {mappls_eta}", coords
    elif signal == "RED" or density == "HIGH":
        # Fetch real-time alternative route from Mappls API
        mappls_eta, coords = get_mappls_route(alternatives=True)
        return f"ROUTE 2 (Bypass) | REROUTE | {mappls_eta}", coords
    elif density == "MEDIUM":
        mappls_eta, coords = get_mappls_route(alternatives=False)
        return f"ROUTE 1 (Signal) | CAUTION | {mappls_eta}", coords
    else:
        # Fetch standard real-time route
        mappls_eta, coords = get_mappls_route(alternatives=False)
        return f"ROUTE 1 (Signal) | CLEAR | {mappls_eta}", coords