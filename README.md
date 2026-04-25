<div align="center">
  <h1>🚦 Smart Traffic Monitoring System</h1>
  <p>A real-time, AI-powered traffic monitoring and dynamic routing system.</p>

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-2.0%2B-black.svg)](https://flask.palletsprojects.com/)
[![YOLOv8](https://img.shields.io/badge/YOLO-v8-green.svg)](https://github.com/ultralytics/ultralytics)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

  <!-- Placeholder for a Hero Image or GIF. Create an 'assets' folder and add your image! -->
  <img src="assets/demo.gif" alt="Smart Traffic Demo" width="80%">
</div>

## 📖 About The Project

This project uses computer vision to analyze traffic camera feeds, detect various vehicles (including emergency vehicles), calculate traffic density, and suggest optimal driving routes to avoid congestion.

## 📸 Screenshots

|                    Object Detection & Counting                    |                       Live Web Dashboard                        |
| :---------------------------------------------------------------: | :-------------------------------------------------------------: |
| <img src="assets/detection.png" alt="Detection Demo" width="400"> | <img src="assets/dashboard.png" alt="Dashboard UI" width="400"> |
|      _Real-time YOLOv8 bounding boxes and confidence scores_      |       _Dynamic routing, density stats, and MJPEG stream_        |

## ✨ Key Features

- 📷 **Real-time Vehicle Detection & Counting:** Utilizes YOLOv8 to detect and track different vehicle types (cars, buses, trucks, motorcycles) crossing a designated counting line.
- 🚑 **Emergency Vehicle Priority:** Automatically detects ambulances and fire trucks, overriding traffic signals to grant them immediate priority (GREEN signal).
- 📊 **Dynamic Traffic Density Calculation:** Classifies current traffic density as LOW, MEDIUM, or HIGH based on the active number of vehicles in the frame.
- 🚥 **Smart Traffic Signals:** Automatically adjusts simulated traffic signal states based on local density and emergency vehicle presence.
- 🗺️ **Route Optimization:** Integrates with the Mappls API to provide real-time alternative routes and ETAs if the primary route is congested.
- 🌐 **Web Dashboard:** A Flask-based web interface to stream the annotated live camera feed, view real-time statistics, and manage start/destination routing locations.

## 🛠️ Technologies Used

- **AI/ML:** Ultralytics YOLOv8 (Object Detection)
- **Backend:** Python 3, Flask (Web Server), OpenCV (Computer Vision)
- **External APIs:** Mappls API (MapmyIndia Routing), OpenStreetMap Nominatim (Geocoding)

## 🚀 Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/FInal_Road_traffic.git
cd FInal_Road_traffic
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set your Mappls API Key

Get a Mappls REST API key from MapmyIndia and set it as an environment variable in your terminal:

- **Windows (CMD):** `set MAPPLS_API_KEY=your_api_key_here`
- **Windows (PowerShell):** `$env:MAPPLS_API_KEY="your_api_key_here"`
- **Linux/macOS:** `export MAPPLS_API_KEY="your_api_key_here"`

## 🖥️ Usage

Start the Flask application server:

```bash
python app.py
```

Then, open your web browser and navigate to `http://localhost:5000` to view the dashboard. By default, it will attempt to use your primary webcam (source `0`). To test with a pre-recorded video, modify the `video_source` variable in `app.py` to point to an `.mp4` file.
