"""
TFLite YOLO Detector Wrapper
Loads a TensorFlow Lite model and performs inference returning a unified detection dict
"""
import time
import numpy as np
import os


class TFLiteYOLODetector:
    def __init__(self, model_path: str, class_names=None):
        """Load a TFLite model for inference"""
        try:
            from tensorflow.lite.python.interpreter import Interpreter
        except ImportError as e:
            raise RuntimeError(f"TensorFlow/TFLite not installed. Install: pip install tensorflow\nError: {e}")
        
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"TFLite model not found: {model_path}")

        self.model_path = model_path
        with open(model_path, 'rb') as f:
            model_content = f.read()
        self.interpreter = Interpreter(model_content=model_content)
        self.interpreter.allocate_tensors()

        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()

        # Default class mapping: 0->fire,1->smoke,2->spark (can be overridden)
        self.class_names = class_names or {0: 'fire', 1: 'smoke', 2: 'spark'}
        
        print(f"[OK] TFLite model loaded: {os.path.basename(model_path)}")
        print(f"  Input shape: {self.input_details[0]['shape']}")
        print(f"  Input dtype: {self.input_details[0]['dtype']}")
        print(f"  Outputs: {len(self.output_details)}")

    def _preprocess(self, frame: np.ndarray) -> np.ndarray:
        # Expecting frame as BGR (OpenCV). Convert to RGB.
        inp = frame[:, :, ::-1]
        _, h, w, c = (1,)+tuple(self.input_details[0]['shape'][1:])

        # Resize
        import cv2
        resized = cv2.resize(inp, (w, h))

        # Cast depending on expected dtype
        dtype = self.input_details[0]['dtype']
        if np.issubdtype(dtype, np.floating):
            resized = resized.astype(np.float32) / 255.0
        else:
            resized = resized.astype(dtype)

        # Add batch dim
        return np.expand_dims(resized, axis=0)

    def infer(self, frame: np.ndarray, conf_threshold: float = 0.3) -> dict:
        start = time.time()
        
        orig_h, orig_w = frame.shape[:2]
        model_h, model_w = self.input_details[0]['shape'][1], self.input_details[0]['shape'][2]

        input_data = self._preprocess(frame)

        # Set input tensor
        self.interpreter.set_tensor(self.input_details[0]['index'], input_data)
        self.interpreter.invoke()

        # Gather potential outputs
        out_tensors = {}
        for out in self.output_details:
            try:
                out_val = self.interpreter.get_tensor(out['index'])
                out_tensors[out['name']] = out_val
            except Exception:
                # Some interpreters don't populate names reliably
                out_tensors[str(out['index'])] = self.interpreter.get_tensor(out['index'])

        inference_time = (time.time() - start) * 1000

        detections = []
        fire_conf = 0

        # Check for YOLOv8 specific output format: [1, 4 + classes, anchors] e.g. (1, 8, 3549)
        yolov8_output = None
        for k, v in out_tensors.items():
            if v.ndim == 3 and v.shape[1] >= 4 and v.shape[2] > 1000:
                yolov8_output = v[0]
                break
        
        if yolov8_output is not None:
            # Transpose to [anchors, 4 + classes]
            yolov8_output = yolov8_output.T
            
            raw_boxes = []
            raw_scores = []
            raw_class_ids = []
            
            for row in yolov8_output:
                box = row[:4]
                class_scores = row[4:]
                if len(class_scores) == 0:
                    continue
                max_score = np.max(class_scores)
                
                if max_score >= conf_threshold:
                    class_id = np.argmax(class_scores)
                    cx, cy, w, h = box
                    
                    # YOLOv8 outputs cx, cy, w, h -> scale to original space
                    x1 = (cx - w / 2) * (orig_w / model_w)
                    y1 = (cy - h / 2) * (orig_h / model_h)
                    x2 = (cx + w / 2) * (orig_w / model_w)
                    y2 = (cy + h / 2) * (orig_h / model_h)
                    
                    raw_boxes.append([float(x1), float(y1), float(x2), float(y2)])
                    raw_scores.append(float(max_score))
                    raw_class_ids.append(class_id)
            
            # Simple NMS (Non-Maximum Suppression)
            if len(raw_boxes) > 0:
                import cv2
                # NMSBoxes expects [x, y, w, h]
                nms_boxes = [[b[0], b[1], b[2]-b[0], b[3]-b[1]] for b in raw_boxes]
                indices = cv2.dnn.NMSBoxes(nms_boxes, raw_scores, conf_threshold, 0.45)
                if len(indices) > 0:
                    for i in indices.flatten():
                        score = raw_scores[i]
                        cls_idx = raw_class_ids[i]
                        label = self.class_names.get(cls_idx, str(cls_idx))
                        x1, y1, x2, y2 = raw_boxes[i]
                        
                        detections.append({
                            "label": label,
                            "confidence": round(score, 3),
                            "bbox": [float(x1), float(y1), float(x2), float(y2)],
                            "area": round(abs((x2 - x1) * (y2 - y1)), 0)
                        })
                        if label == 'fire':
                            fire_conf = max(fire_conf, score)
                            
        else:
            # Fallback to standard TFLite parsing (boxes/scores/classes/num)
            boxes = None
            scores = None
            classes = None

            for k, v in out_tensors.items():
                if v.ndim == 3 and v.shape[-1] == 4:
                    boxes = v[0]
                elif v.ndim == 3 and v.shape[-1] == 1 and v.dtype != np.float32:
                    classes = v[0].squeeze(-1)
                elif v.ndim == 2 and v.shape[0] == 1 and v.shape[1] <= 1000:
                    scores = v[0]
                elif v.ndim == 1 and v.shape[0] <= 1000:
                    if scores is None:
                        scores = v
                    else:
                        classes = v

            if boxes is not None and scores is not None:
                for i, box in enumerate(boxes):
                    score = float(scores[i])
                    if score < conf_threshold:
                        continue

                    cls_idx = int(classes[i]) if classes is not None else 0
                    label = self.class_names.get(cls_idx, str(cls_idx))

                    # Standard TFLite often outputs [ymin, xmin, ymax, xmax] normalized
                    y1, x1, y2, x2 = box.tolist()
                    if all(0 <= v <= 1 for v in [y1, x1, y2, x2]):
                        x1 *= orig_w
                        y1 *= orig_h
                        x2 *= orig_w
                        y2 *= orig_h
                    else:
                        x1 *= (orig_w / model_w)
                        y1 *= (orig_h / model_h)
                        x2 *= (orig_w / model_w)
                        y2 *= (orig_h / model_h)

                    detections.append({
                        "label": label,
                        "confidence": round(score, 3),
                        "bbox": [float(x1), float(y1), float(x2), float(y2)],
                        "area": round(abs((x2 - x1) * (y2 - y1)), 0)
                    })

                    if label == 'fire':
                        fire_conf = max(fire_conf, score)

        # If unable to parse standard outputs, return raw tensors for debugging
        result = {
            "detections": detections,
            "fire_conf": round(fire_conf, 3),
            "smoke_conf": 0,
            "spark_conf": 0,
            "has_detection": len(detections) > 0,
            "inference_time_ms": inference_time,
            "raw_outputs": {k: (v.shape if isinstance(v, np.ndarray) else type(v)) for k, v in out_tensors.items()},
            "timestamp": time.time()
        }

        return result
