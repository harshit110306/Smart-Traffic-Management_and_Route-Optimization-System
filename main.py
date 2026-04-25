import cv2
import os
import threading
import time

from vehicle_detector import VehicleDetector
from vehicle_counter import VehicleCounter
from density import calculate_density
from signal_control import signal_state

class TrafficMonitor:
    """Main controller for processing video frames, detecting vehicles, and controlling signals."""
    
    def __init__(self, video_source, model_path):
        self.detector = VehicleDetector(model_path)
        self.counter = VehicleCounter()
        self.video_source = video_source
        self.cap = cv2.VideoCapture(video_source)
        # Try to reduce the internal buffer to get the most recent frames and reduce lag
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self.frame = None
        self.ret = False
        self.running = False
        self.lock = threading.Lock()
        
        if self.cap.isOpened():
            self.ret, self.frame = self.cap.read()
            self.running = True
            self.thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.thread.start()
        else:
            raise IOError(f"Cannot open video source {video_source}")

    def _capture_loop(self):
        """Continuously captures frames from the camera in a background thread to prevent lag."""
        while self.running:
            if self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()
                with self.lock:
                    self.ret = ret
                    self.frame = frame
            else:
                time.sleep(0.01)

    def toggle_camera(self, is_on, source=0):
        """Turns the camera on or off."""
        with self.lock:
            if not is_on:
                self.running = False
                if self.cap is not None and self.cap.isOpened():
                    self.cap.release()
            else:
                if not self.running or self.cap is None or not self.cap.isOpened():
                    self.cap = cv2.VideoCapture(source)
                    if self.cap.isOpened():
                        self.ret, self.frame = self.cap.read()
                        self.running = True
                        self.counter.counted_ids.clear()
                        self.counter.vehicle_count = 0
                        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
                        self.thread.start()
                    else:
                        raise IOError(f"Cannot open video source {source}")

    def _process_frame(self, frame):
        """Processes a single frame for vehicle detection and counting."""
        results = self.detector.detect(frame)

        vehicles_in_frame = 0
        ambulance_detected = False
        annotated_frame = frame.copy()

        # If detections with tracking IDs exist
        if results.boxes is not None and results.boxes.id is not None:
            vehicles_in_frame, ambulance_detected = self.counter.count(
                results.boxes.xyxy,
                results.boxes.cls,
                results.boxes.id,
                self.detector.model.names
            )

            # Custom annotation to show ONLY the class name and confidence score
            if results.boxes.conf is not None:
                for box, cls, conf in zip(results.boxes.xyxy, results.boxes.cls, results.boxes.conf):
                    label_name = self.detector.model.names[int(cls)]
                    
                    # Only draw bounding boxes for specific vehicle classes
                    if label_name in self.counter.VEHICLE_CLASSES:
                        x1, y1, x2, y2 = map(int, box)
                        label_text = f"{label_name} {float(conf):.2f}"
                        
                        cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                        
                        # Draw text background and text, ensuring it stays visible on screen
                        (w, h), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                        text_y = max(20, y1)
                        cv2.rectangle(annotated_frame, (x1, text_y - 20), (x1 + w, text_y), (0, 255, 0), -1)
                        cv2.putText(annotated_frame, label_text, (x1, text_y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

        density = calculate_density(vehicles_in_frame)
        signal = signal_state(ambulance_detected, density)

        return annotated_frame, density, signal

    def _draw_overlays(self, frame, density, signal):
        """Draws informational text overlays on the frame."""
        # Draw counting reference line
        cv2.line(frame, (0, self.counter.line_y), (frame.shape[1], self.counter.line_y), (255, 0, 0), 3)

    def get_frame(self):
        """Reads a frame, processes it, and returns the annotated frame, density, and signal."""
        with self.lock:
            if not self.ret or self.frame is None:
                return None, None, None
            # Copy the frame so we don't hold the lock during YOLO processing
            frame_to_process = self.frame.copy()

        annotated_frame, density, signal = self._process_frame(frame_to_process)
        self._draw_overlays(annotated_frame, density, signal)
        return annotated_frame, density, signal

    def run(self):
        """Main loop to process the video (standalone execution)."""
        while True:
            annotated_frame, density, signal = self.get_frame()
            if annotated_frame is None:
                print("End of video or video read error.")
                break

            cv2.imshow("Smart Traffic Monitoring System", annotated_frame)

            if cv2.waitKey(1) == 27:  # 27 is the ESC key
                break

        self.cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    try:
        # Get the absolute path of the directory where this script is located
        script_dir = os.path.dirname(os.path.abspath(__file__))

        # Use camera index 0 for real-time feed. Change to 1, 2, etc. for other cameras.
        # To use a video file instead, change this to the file path, e.g.,
        # video_source = os.path.join(script_dir, "videos", "traffic.mp4")
        video_source = 0
        model_path = os.path.join(script_dir, "yolov8s.pt")

        if not os.path.exists(model_path):
            print(f"Warning: Model file not found at '{model_path}'. Ultralytics will attempt to auto-download it.")

        monitor = TrafficMonitor(video_source=video_source, model_path=model_path)
        monitor.run()
    except Exception as e:
        print(f"An error occurred: {e}")