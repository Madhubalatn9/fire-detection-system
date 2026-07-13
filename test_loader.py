import sys
sys.path.append('.')
try:
    import os
    app_dir = os.path.abspath('backend')
    tflite_path = os.environ.get('YOLO_TFLITE_PATH', os.path.join(os.path.dirname(app_dir), 'best_int8.tflite'))
    from backend.models.tflite_yolo import TFLiteYOLODetector
    d = TFLiteYOLODetector(tflite_path)
    with open('test_out.txt', 'w', encoding='utf-8') as f:
        f.write('Loaded OK')
except Exception as e:
    import traceback
    with open('test_out.txt', 'w', encoding='utf-8') as f:
        f.write(traceback.format_exc())
