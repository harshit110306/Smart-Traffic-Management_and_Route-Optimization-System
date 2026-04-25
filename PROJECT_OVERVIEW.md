# Project Overview: Smart Traffic Monitoring System

This document provides a comprehensive overview of the Smart Traffic Monitoring System, detailing the system architecture, the technology stack, and a breakdown of how each technology is utilized within the project components.

## 1. System Architecture Pipeline

The system operates as a real-time pipeline consisting of the following stages:

1. **Video Ingestion:** Capturing live frames from a local webcam or video file.
2. **AI Inference:** Passing frames through a deep learning model to detect and classify vehicles.
3. **Tracking & Counting:** Identifying when specific vehicles cross a designated virtual line on the screen.
4. **State Calculation:** Determining traffic density (LOW, MEDIUM, HIGH) and dynamic signal states (e.g., granting GREEN to an ambulance).
5. **Route Optimization:** Querying external mapping APIs to find optimal alternative routes based on current traffic density.
6. **Web Presentation:** Serving the annotated video feed and dashboard statistics to a user's web browser.

---

## 2. Technologies Used & Their Application

### **Ultralytics YOLOv8 (AI Object Detection)**

- **What it is:** A state-of-the-art, real-time object detection algorithm.
- **Where it is used:** `main.py`, `vehicle_detector.py`
- **How it is used:** We use the lightweight `yolov8s.pt` (Small) model to analyze video frames. It detects bounding boxes, calculates confidence scores, and assigns tracking IDs for various vehicle classes (`car`, `bus`, `truck`, `motorcycle`, `ambulance`, etc.).

### **OpenCV - cv2 (Computer Vision)**

- **What it is:** An open-source computer vision and machine learning software library.
- **Where it is used:** `main.py`, `app.py`, `vehicle_counter.py`
- **How it is used:**
  - **Video Capture:** Reads frames from the camera or `.mp4` files (`cv2.VideoCapture`).
  - **Annotation:** Draws bounding boxes, labels, and the counting reference line on the frames (`cv2.rectangle`, `cv2.putText`, `cv2.line`).
  - **Streaming:** Encodes the processed frames into JPEG format (`cv2.imencode`) so they can be streamed over HTTP via Flask.

### **Flask (Web Framework)**

- **What it is:** A lightweight WSGI web application framework for Python.
- **Where it is used:** `app.py`
- **How it is used:** Acts as the backend server. It serves the HTML dashboard UI (`render_template`), provides REST API endpoints (`/status`, `/update_route`) for the frontend to fetch real-time data, and hosts the MJPEG video stream (`/video_feed`).

### **Mappls API by MapmyIndia (Routing API)**

- **What it is:** A commercial mapping and routing API specifically optimized for Indian road networks.
- **Where it is used:** `route_optimizer.py`
- **How it is used:** Calculates real-world driving routes, ETAs (Estimated Time of Arrival), and distances. If the local traffic density is HIGH or RED, it automatically requests alternative bypass routes by setting `"alternatives": "true"`.

### **OpenStreetMap Nominatim (Geocoding API)**

- **What it is:** An open-source search engine for OpenStreetMap data.
- **Where it is used:** `app.py` (in `resolve_location()`)
- **How it is used:** Converts human-readable city or place names (e.g., "Gunupur") entered in the dashboard into literal Longitude/Latitude coordinates required by the Mappls routing API.

### **Python Threading (Concurrency)**

- **What it is:** Standard Python library for running multiple threads (tasks) concurrently.
- **Where it is used:** `main.py`
- **How it is used:** Runs the video capture loop (`_capture_loop`) in a separate background daemon thread. This ensures that the camera's hardware buffer is constantly emptied, preventing massive video lag while the main thread waits for the heavy YOLOv8 AI inference to finish.

---

## 3. Core Component Breakdown

Here is how the distinct files in the project interact with one another:

- **`app.py`**: The entry point of the application. It initializes the Flask server, binds the web routes, handles API requests from the frontend dashboard, and manages the global state (source/destination locations).
- **`main.py` (TrafficMonitor)**: The orchestrator for the AI pipeline. It grabs frames from the camera thread, passes them to the YOLO detector, sends the detections to the counter, calculates density/signals, and draws the final overlays on the image.
- **`vehicle_counter.py` (VehicleCounter)**: Contains the logical rules for tracking. It maintains a memory (`counted_ids` set) of vehicles that have already crossed the virtual Y-coordinate line so they aren't counted twice. It also flags if an emergency vehicle is detected.
- **`route_optimizer.py`**: The external communication layer for navigation. It securely fetches the API key from environment variables, queries the Mappls API, formats the GeoJSON coordinate responses for the frontend map, and implements a 60-second caching mechanism to avoid rate-limiting.
- **`density.py` & `signal_control.py`** _(Helper Modules)_: Contain pure functions to calculate the density string (LOW/MEDIUM/HIGH) based on integer counts, and determine the traffic signal state (e.g., forcing a GREEN override if `ambulance_detected` is True).

---

## 4. Future Scalability

- **Database Integration:** Currently, data is kept in memory. Adding SQLite or PostgreSQL could allow storing historical traffic patterns.
- **Multi-Camera Support:** The architecture supports expanding to multiple instances of `TrafficMonitor` running on different `video_source` inputs (e.g., 4 cameras for a 4-way intersection).
- **Hardware Acceleration:** The YOLOv8 model currently runs on the CPU. It can be easily optimized to run on a GPU (CUDA/MPS) or Edge TPU by modifying the Ultralytics initialization parameters for drastically improved FPS.
