#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask后端API服务器
提供图片检测接口
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import cv2
import numpy as np
from ultralytics import YOLO
import os
import math
import base64
from io import BytesIO
from PIL import Image

app = Flask(__name__)

# 手动添加CORS头，确保所有请求都能通过
# 使用set而不是add，避免重复添加
@app.after_request
def after_request(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET,PUT,POST,DELETE,OPTIONS'
    return response

# 不使用flask-cors，避免重复添加CORS头
# CORS(app)  # 已注释，使用上面的after_request代替

# 设置testpic文件夹路径
TESTPIC_DIR = os.path.join(os.path.dirname(__file__), "testpic")

# 加载模型
MODEL_PATH = os.path.join(os.path.dirname(__file__), "best.pt")
model = YOLO(MODEL_PATH)

# 菜品名称映射
DISH_NAME_MAP = {
    1: "草原熊猫羊（大份）",  # xiongmiaoyang
    5: "牧场金樽凝脂肥牛",    # fat_beef
    6: "金牌嫩牛胸"           # beef_brisket
}

# 类别定义
CLS_LONG_PLATE = 0
CLS_PANDA_SHEEP = 1
CLS_CARDS = [2, 3]
CLS_PLATE = 4
CLS_LEAF = 7

def get_visual_angle_and_length(w, h, angle_rad):
    """计算视觉角度和长度"""
    angle_deg = math.degrees(angle_rad)
    if w < h:
        visual_angle = angle_deg + 90
        length = h
    else:
        visual_angle = angle_deg
        length = w
    return visual_angle % 180, length

def is_center_inside(inner_box_points, outer_box_points):
    """判断点是否在多边形内"""
    center = np.mean(inner_box_points, axis=0)
    center_tuple = (float(center[0]), float(center[1]))
    contour = np.array(outer_box_points, dtype=np.float32)
    result = cv2.pointPolygonTest(contour, center_tuple, False)
    return result >= 0

def check_quality_rules(detected_objects, xiongmiaoyang_count):
    """检查质量规则，返回问题列表"""
    errors = []
    
    plates = [r for r in detected_objects if r['cls_id'] == CLS_PLATE]
    cards = [r for r in detected_objects if r['cls_id'] in CLS_CARDS]
    leaves = [r for r in detected_objects if r['cls_id'] == CLS_LEAF]
    
    # 规则：只要检测到 xiongmiaoyang，就认为“未检测到夹持卡片”，记作 1 项问题
    # （与是否存在 card 无关，始终算作一个独立问题）
    if xiongmiaoyang_count > 0:
        errors.append("未检测到夹持卡片")
    
    # 检查缺少绿叶 - 需要检测到plate才检查
    if plates:
        main_plate = max(plates, key=lambda x: x['conf'])
        has_leaf_inside = False
        for leaf in leaves:
            if is_center_inside(leaf['points'], main_plate['points']):
                has_leaf_inside = True
                break
        if not has_leaf_inside:
            errors.append("未识别到绿叶")
    
    # 检查角度错误 - 需要同时有plate和card
    if plates and cards:
        main_plate = max(plates, key=lambda x: x['conf'])
        main_card = max(cards, key=lambda x: x['conf'])
        
        angle_p, _ = get_visual_angle_and_length(main_plate['w'], main_plate['h'], main_plate['rot_rad'])
        angle_c, _ = get_visual_angle_and_length(main_card['w'], main_card['h'], main_card['rot_rad'])
        
        deviation = abs(abs(angle_p - angle_c) - 90)
        if deviation > 90:
            deviation = abs(deviation - 180)
        
        if deviation > 20:
            errors.append("装饰物未平行于长边")
    
    # 检查肉卷片数 - 只要有xiongmiaoyang就检查数量
    if xiongmiaoyang_count > 0:
        if xiongmiaoyang_count < 37:
            errors.append("肉卷片数过少")
        elif xiongmiaoyang_count > 42:
            errors.append("肉卷片数过多")
    
    return errors

def draw_results(img, detected_objects, counts_info):
    """绘制检测结果"""
    canvas = img.copy()
    
    COLOR_MAP = {
        0: (128, 0, 128),   # long_plate (Purple)
        1: (255, 192, 203), # xiongmiaoyang (Pink)
        2: (255, 0, 0),     # label_blue (Blue)
        3: (0, 255, 0),     # label_green (Green)
        4: (0, 0, 255),     # plate (Red)
        5: (255, 165, 0),   # fat_beef (Orange)
        6: (139, 69, 19),  # beef_brisket (Brown)
        7: (0, 255, 255),  # sheep_leaf (Yellow)
    }
    
    LABEL_MAP = {
        0: "long_plate",
        1: "xiongmiaoyang",
        2: "label_blue",
        3: "label_green",
        4: "plate",
        5: "fat_beef",
        6: "beef_brisket",
        7: "sheep_leaf"
    }
    
    FONT = cv2.FONT_HERSHEY_SIMPLEX
    FONT_SCALE = 0.6
    THICKNESS = 2
    
    for r in detected_objects:
        cls_id = r['cls_id']
        pts = r['points']
        cx, cy, w, h, rot_rad = r['cx'], r['cy'], r['w'], r['h'], r['rot_rad']
        conf = r['conf']
        
        color = COLOR_MAP.get(cls_id, (255, 255, 255))
        
        label_name = LABEL_MAP.get(cls_id, str(cls_id))
        label_text = f"{label_name} ({conf:.2f})"
        
        # 画旋转框
        cv2.polylines(canvas, [pts], True, color, 2)
        
        # 画长边指示线
        _, visual_len = get_visual_angle_and_length(w, h, rot_rad)
        draw_angle_rad = rot_rad
        if w < h:
            draw_angle_rad += math.pi / 2
        
        draw_len = visual_len / 2.0
        dx = draw_len * math.cos(draw_angle_rad)
        dy = draw_len * math.sin(draw_angle_rad)
        
        pt1 = (int(cx - dx), int(cy - dy))
        pt2 = (int(cx + dx), int(cy + dy))
        cv2.line(canvas, pt1, pt2, (255, 255, 255), 2)
        cv2.circle(canvas, (int(cx), int(cy)), 4, color, -1)
        
        # 画标签
        top_point = min(pts, key=lambda p: p[1])
        cv2.putText(canvas, label_text, (top_point[0], top_point[1] - 5), FONT, FONT_SCALE, color, THICKNESS)
    
    # 画计数信息
    for idx, info in enumerate(counts_info):
        text_size = cv2.getTextSize(info, FONT, 1.0, 2)[0]
        text_x = canvas.shape[1] - text_size[0] - 20
        text_y = 40 + idx * 40
        cv2.putText(canvas, info, (text_x, text_y), FONT, 1.0, (0, 0, 255), 2)
    
    return canvas

def image_to_base64(img):
    """将图片转换为base64字符串"""
    _, buffer = cv2.imencode('.jpg', img)
    img_base64 = base64.b64encode(buffer).decode('utf-8')
    return f"data:image/jpeg;base64,{img_base64}"

@app.route('/api/detect', methods=['POST', 'OPTIONS'])
def detect():
    """图片检测接口"""
    if request.method == 'OPTIONS':
        response = jsonify({})
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        return response
    
    try:
        if 'file' not in request.files:
            return jsonify({'error': '没有上传文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': '文件名为空'}), 400
        
        # 读取图片
        file_bytes = file.read()
        nparr = np.frombuffer(file_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            return jsonify({'error': '无法读取图片'}), 400
        
        # 模型推理
        results_obj = model.predict(
            img,
            conf=0.3,
            iou=0.4,
            verbose=False
        )[0]
        
        # 提取检测结果
        detected_objects = []
        detected_dishes = []  # 检测到的菜品列表
        
        if results_obj.obb is not None:
            for i in range(len(results_obj.obb)):
                cls_id = int(results_obj.obb.cls[i])
                conf = float(results_obj.obb.conf[i])
                cx, cy, w, h, rot_rad = results_obj.obb.xywhr[i].tolist()
                points = results_obj.obb.xyxyxyxy[i].cpu().numpy().astype(np.int32)
                
                detected_objects.append({
                    "cls_id": cls_id,
                    "conf": conf,
                    "cx": cx,
                    "cy": cy,
                    "w": w,
                    "h": h,
                    "rot_rad": rot_rad,
                    "points": points
                })
                
                # 记录检测到的菜品
                if cls_id in DISH_NAME_MAP:
                    dish_name = DISH_NAME_MAP[cls_id]
                    if dish_name not in detected_dishes:
                        detected_dishes.append(dish_name)
        
        # 统计各菜品数量
        xiongmiaoyang_count = sum(1 for o in detected_objects if o['cls_id'] == 1)
        fat_beef_count = sum(1 for o in detected_objects if o['cls_id'] == 5)
        beef_brisket_count = sum(1 for o in detected_objects if o['cls_id'] == 6)
        
        # 判断是否检测到目标菜品（xiongmiaoyang, fat_beef, beef_brisket）
        has_target_dish = (xiongmiaoyang_count > 0) or (fat_beef_count > 0) or (beef_brisket_count > 0)
        
        # 如果没有检测到目标菜品，直接返回特殊结果
        if not has_target_dish:
            # 生成计数信息（空）
            counts_info = []
            
            # 绘制结果图片（即使没有目标菜品，也绘制其他检测到的对象）
            result_img = draw_results(img, detected_objects, counts_info)
            result_image_base64 = image_to_base64(result_img)
            
            result = {
                'filename': file.filename,
                'dishName': ["未识别到目标菜品"],
                'basicInfo': "",
                'problems': [],
                'qualityStatus': "",
                'resultImage': result_image_base64
            }
            print(f"检测完成: {file.filename}, 未识别到目标菜品")
            response = jsonify(result)
            return response
        
        # 如果检测到目标菜品，继续正常流程
        # 生成计数信息
        counts_info = []
        if xiongmiaoyang_count > 0:
            counts_info.append(f"XiongMaoYang: {xiongmiaoyang_count}")
        if fat_beef_count > 0:
            counts_info.append(f"FatBeef: {fat_beef_count}")
        if beef_brisket_count > 0:
            counts_info.append(f"BeefBrisket: {beef_brisket_count}")
        
        # 检查质量问题
        errors = check_quality_rules(detected_objects, xiongmiaoyang_count)
        
        # 绘制结果图片
        result_img = draw_results(img, detected_objects, counts_info)
        result_image_base64 = image_to_base64(result_img)
        
        # 生成基础信息
        basic_info = ""
        if xiongmiaoyang_count > 0:
            basic_info = f"识别出肉卷{xiongmiaoyang_count}片"
        
        # 问题说明
        if len(errors) == 0:
            problems = ["无"]
        else:
            problems = errors  # 已经是中文问题列表
        
        # 合格性判定
        problem_count = len(errors)
        if problem_count == 0:
            quality_status = "合格"
        elif problem_count == 1:
            quality_status = "轻微不合格"
        elif problem_count == 2:
            quality_status = "一般不合格"
        else:
            quality_status = "严重不合格"
        
        # 如果没有检测到菜品，使用默认值（理论上不会到这里，因为上面已经判断了has_target_dish）
        if not detected_dishes:
            detected_dishes = ["未识别到菜品"]
        
        result = {
            'filename': file.filename,
            'dishName': detected_dishes,  # 菜品种类列表
            'basicInfo': basic_info,
            'problems': problems,
            'qualityStatus': quality_status,
            'resultImage': result_image_base64
        }
        print(f"检测完成: {file.filename}, 菜品: {detected_dishes}, 问题: {problems}")
        response = jsonify(result)
        # CORS头已在after_request中统一设置，这里不需要重复添加
        return response
    
    except Exception as e:
        import traceback
        error_msg = str(e)
        traceback.print_exc()
        print(f"检测错误: {error_msg}")
        response = jsonify({'error': error_msg})
        # CORS头已在after_request中统一设置，这里不需要重复添加
        return response, 500

@app.route('/api/test-images', methods=['GET', 'OPTIONS'])
def get_test_images():
    """获取testpic文件夹中的图片列表"""
    if request.method == 'OPTIONS':
        response = jsonify({})
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        return response
    
    images = []
    
    if os.path.exists(TESTPIC_DIR):
        for filename in sorted(os.listdir(TESTPIC_DIR)):
            if filename.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                images.append({
                    'filename': filename,
                    'path': f'/api/testpic/{filename}'
                })
    
    response = jsonify({'images': images})
    # CORS头已在after_request中统一设置，这里不需要重复添加
    return response

@app.route('/api/testpic/<filename>', methods=['GET'])
def serve_test_image(filename):
    """提供testpic文件夹中的图片"""
    return send_from_directory(TESTPIC_DIR, filename)

@app.route('/health', methods=['GET'])
def health():
    """健康检查接口"""
    return jsonify({'status': 'ok', 'message': 'API服务正常运行'})

if __name__ == '__main__':
    print("启动Flask API服务器...")
    print(f"模型路径: {MODEL_PATH}")
    app.run(host='127.0.0.1', port=5001, debug=True)

