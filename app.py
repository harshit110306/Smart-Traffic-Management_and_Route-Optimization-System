import os
import cv2
import requests
from flask import Flask, render_template, Response, jsonify, request
from main import TrafficMonitor
from route_optimizer import suggest_route, get_coordinates, set_coordinates

app = Flask(__name__)

PRESET_LOCATION_COORDS = {
    "gunupur": "82.4455,18.5504",
    "paralakhemundi": "83.4100,18.7784",
    "kasinagar": "82.7530,18.9875"
}

DEFAULT_ROUTE = ("Gunupur", "Paralakhemundi")

script_dir = os.path.dirname(os.path.abspath(__file__))

# Video source 0 is for the primary webcam. 
# Change this to a file path if needed: os.path.join(script_dir, "videos", "traffic.mp4")
video_source = 0
model_path = os.path.join(script_dir, "yolov8s.pt")

# Initialize the monitor globally
monitor = TrafficMonitor(video_source=video_source, model_path=model_path)

current_source_name = DEFAULT_ROUTE[0]
current_dest_name = DEFAULT_ROUTE[1]

# Global variables to store dashboard statistics
current_density = "UNKNOWN"
current_signal = "UNKNOWN"
vehicle_count = 0

def resolve_location(loc: str) -> str:
    """Converts a city/place name into 'Longitude,Latitude' format using Nominatim or fallback presets."""
    if not loc:
        return None
    loc = loc.strip()
    if not loc:
        return None

    # Accept raw lon,lat coordinates directly
    parts = [part.strip() for part in loc.split(',')]
    if len(parts) == 2:
        try:
            float(parts[0])
            float(parts[1])
            return f"{parts[0]},{parts[1]}"
        except ValueError:
            pass

    loc_key = loc.lower()
    for key, coords in PRESET_LOCATION_COORDS.items():
        if loc_key == key or loc_key.startswith(key):
            return coords

    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": loc, "format": "json", "limit": 1}
    headers = {"User-Agent": "SmartTrafficApp/1.0"}
    try:
        response = requests.get(url, params=params, headers=headers, timeout=5)
        if response.status_code == 200 and len(response.json()) > 0:
            data = response.json()[0]
            return f"{data['lon']},{data['lat']}"
    except Exception as e:
        print(f"Geocoding error: {e}")

    # Fallback to known local coordinates if geocoding fails
    return PRESET_LOCATION_COORDS.get(loc_key)


default_src = resolve_location(current_source_name)
default_dst = resolve_location(current_dest_name)
if default_src and default_dst:
    set_coordinates(default_src, default_dst)


def generate_frames():
    """Generator function to stream annotated video frames over HTTP."""
    global current_density, current_signal, vehicle_count
    while True:
        frame, density, signal = monitor.get_frame()
        if frame is None:
            break
            
        current_density = density
        current_signal = signal
        vehicle_count = monitor.counter.vehicle_count
        
        # Compress the frame as JPEG to send it over HTTP efficiently
        ret, buffer = cv2.imencode('.jpg', frame)
        if not ret:
            continue
            
        frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.route('/')
def index():
    """Renders the main dashboard UI."""
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    """Streams the camera feed via MJPEG."""
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/status')
def status():
    """Returns the current traffic status as JSON for the dashboard."""
    route_suggestion, route_coords = suggest_route(current_signal, current_density)
    src_coords, dst_coords = get_coordinates()
    return jsonify({
        'density': current_density,
        'signal': current_signal,
        'count': vehicle_count,
        'route': route_suggestion,
        'route_coords': route_coords,
        'source': src_coords,
        'dest': dst_coords,
        'route_label': f"{current_source_name} → {current_dest_name}"
    })

@app.route('/toggle_camera', methods=['POST'])
def toggle_camera():
    """Endpoint to turn the camera on or off."""
    global current_density, current_signal, vehicle_count
    data = request.get_json()
    action = data.get('action', 'on')
        
    try:
        if action == 'on':
            monitor.toggle_camera(True, video_source)
            return jsonify({'status': 'success', 'message': 'Camera turned ON'})
        else:
            monitor.toggle_camera(False)
            current_density, current_signal, vehicle_count = "UNKNOWN", "UNKNOWN", 0
            return jsonify({'status': 'success', 'message': 'Camera turned OFF'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/update_route', methods=['POST'])
def update_route():
    """Endpoint to update route coordinates dynamically from the dashboard."""
    global current_source_name, current_dest_name
    data = request.get_json()
    src = data.get('source')
    dst = data.get('dest')
    
    if src and dst:
        src_coords = resolve_location(src)
        dst_coords = resolve_location(dst)
        
        if src_coords and dst_coords:
            set_coordinates(src_coords, dst_coords)
            current_source_name = src.strip()
            current_dest_name = dst.strip()
            return jsonify({'status': 'success', 'message': 'Route updated'})
        return jsonify({'status': 'error', 'message': 'Could not find one or both locations on the map. Try a different city.'}), 400
        
    return jsonify({'status': 'error', 'message': 'Invalid inputs provided'}), 400

if __name__ == '__main__':
    # use_reloader=False is required so we don't open the webcam twice and block access
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)