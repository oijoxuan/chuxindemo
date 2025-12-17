import cv2
import numpy as np
from ultralytics import YOLO
import sys
import os
import glob
import math

# --- 1. 配置区域 (基于新映射) ---

# 颜色映射 (BGR)
COLOR_MAP = {
    0: (128, 0, 128),   # long_plate (Purple)
    1: (255, 192, 203), # xiongmiaoyang (Pink)
    2: (255, 0, 0),     # label_blue (Blue)
    3: (0, 255, 0),     # label_green (Green)
    4: (0, 0, 255),     # plate (Red)
    7: (0, 255, 255),   # sheep_leaf (Yellow)
}

# 标签映射 (包含所有类别，包括菜品)
LABEL_MAP = {
    0: "long_plate",
    1: "xiongmiaoyang",  # 熊喵羊
    2: "label_blue",
    3: "label_green",
    4: "plate",
    5: "fat_beef",       # 肥牛
    6: "beef_brisket",   # 牛胸
    7: "sheep_leaf"
}

# 目标类别 ID 列表 (用于 model.predict 筛选) - 包含所有类别
TARGET_CLASS_IDS = list(LABEL_MAP.keys()) 

# 类别定义 (用于逻辑判断)
CLS_LONG_PLATE = 0
CLS_PANDA_SHEEP = 1
CLS_CARDS = [2, 3]
CLS_PLATE = 4
CLS_LEAF = 7

FONT = cv2.FONT_HERSHEY_SIMPLEX
FONT_SCALE = 0.6
THICKNESS = 2

# 额外的文件夹名称
ARCHIVE_FOLDER_NAME = "long_plate_archive"

class YOLOv8_PT_QC:
    def __init__(self, model_path, conf_thresh=0.4, iou_thresh=0.7):
        self.conf_threshold = conf_thresh
        self.iou_threshold = iou_thresh
        
        try:
            self.model = YOLO(model_path)
            print(f"成功加载模型: {model_path}")
        except Exception as e:
            print(f"加载模型失败: {e}")
            sys.exit(1)

    def get_visual_angle_and_length(self, w, h, angle_rad):
        # 选出长轴
        angle_deg = math.degrees(angle_rad)
        if w < h:
            visual_angle = angle_deg + 90
            length = h
        else:
            visual_angle = angle_deg
            length = w
        return visual_angle % 180, length

    def is_center_inside(self, inner_box_points, outer_box_points):
        center = np.mean(inner_box_points, axis=0)
        center_tuple = (float(center[0]), float(center[1]))
        contour = np.array(outer_box_points, dtype=np.float32)
        result = cv2.pointPolygonTest(contour, center_tuple, False)
        return result >= 0

    def check_quality_rules(self, results):
        # 质检逻辑 (继续检查卡片/绿叶/角度错误)
        errors = []
        
        plates = [r for r in results if r['cls_id'] == CLS_PLATE]
        cards = [r for r in results if r['cls_id'] in CLS_CARDS]
        leaves = [r for r in results if r['cls_id'] == CLS_LEAF]
        
        if not plates: return errors

        # 未放置绿叶
        main_plate = max(plates, key=lambda x: x['conf'])
        has_leaf_inside = False
        for leaf in leaves:
            if self.is_center_inside(leaf['points'], main_plate['points']):
                has_leaf_inside = True
                break
        if not has_leaf_inside:
            errors.append("error_missing_leaf")

        # 位置错误 (角度不垂直)
        if plates and cards:
            main_card = max(cards, key=lambda x: x['conf'])
            
            angle_p, _ = self.get_visual_angle_and_length(main_plate['w'], main_plate['h'], main_plate['rot_rad'])
            angle_c, _ = self.get_visual_angle_and_length(main_card['w'], main_card['h'], main_card['rot_rad'])
            
            deviation = abs(abs(angle_p - angle_c) - 90)
            if deviation > 90: deviation = abs(deviation - 180)
                
            if deviation > 60: # 偏差大于 60 度 
                errors.append("error_wrong_angle")
                
        return errors

    def draw_results(self, img, results, counts_info):
        """
        绘制检测结果（包含置信度和条件计数）。
        """
        canvas = img.copy()
        for r in results:
            cls_id = r['cls_id']
            pts = r['points']
            cx, cy, w, h, rot_rad = r['cx'], r['cy'], r['w'], r['h'], r['rot_rad']
            conf = r['conf']
            
            color = COLOR_MAP.get(cls_id, (255, 255, 255))
            
            # 包含置信度
            label_name = LABEL_MAP.get(cls_id, str(cls_id))
            label_text = f"{label_name} ({conf:.2f})"
            
            # 画旋转框
            cv2.polylines(canvas, [pts], True, color, 2)
            
            # 画长边指示线
            _, visual_len = self.get_visual_angle_and_length(w, h, rot_rad)
            draw_angle_rad = rot_rad
            if w < h: draw_angle_rad += math.pi / 2 
            
            draw_len = visual_len / 2.0
            dx = draw_len * math.cos(draw_angle_rad)
            dy = draw_len * math.sin(draw_angle_rad)
            
            pt1 = (int(cx - dx), int(cy - dy))
            pt2 = (int(cx + dx), int(cy + dy))
            cv2.line(canvas, pt1, pt2, (255, 255, 255), 2)
            cv2.circle(canvas, (int(cx), int(cy)), 4, color, -1)
            
            # 画标签 (找最高点写标签)
            top_point = min(pts, key=lambda p: p[1])
            cv2.putText(canvas, label_text, (top_point[0], top_point[1] - 5), FONT, FONT_SCALE, color, THICKNESS)

        # 画 Xiongmiaoyang 数量
        for idx, info in enumerate(counts_info):
            text_size = cv2.getTextSize(info, FONT, 1.0, 2)[0]
            # 右上角坐标
            text_x = canvas.shape[1] - text_size[0] - 20
            text_y = 40 + idx * 40
            cv2.putText(canvas, info, (text_x, text_y), FONT, 1.0, (0, 0, 255), 2)
            
        return canvas

    def process_image(self, img_path, output_root_folder, target_class_ids):
        orig_img = cv2.imread(img_path)
        if orig_img is None:
            return

        # 推理：先不限制类别，检测所有类别
        results_obj = self.model.predict(
            orig_img, 
            conf=self.conf_threshold, 
            iou=self.iou_threshold,
            verbose=False
        )[0]
        
        if results_obj.obb is None:
            # 调试：检查是否检测到任何结果
            base_filename = os.path.basename(img_path)
            if "20251108152500" in base_filename:
                print(f"调试: {base_filename} - 未检测到任何目标 (OBB为None)")
            return

        # 提取 OBB 数据到字典列表
        detected_objects = []
        is_long_plate_present = False
        
        base_filename = os.path.basename(img_path)
        
        for i in range(len(results_obj.obb)):
            cls_id = int(results_obj.obb.cls[i])
            conf = float(results_obj.obb.conf[i])
            cx, cy, w, h, rot_rad = results_obj.obb.xywhr[i].tolist()
            points = results_obj.obb.xyxyxyxy[i].cpu().numpy().astype(np.int32)
            
            detected_objects.append({
                "cls_id": cls_id, "conf": conf, "cx": cx, "cy": cy, "w": w, "h": h,
                "rot_rad": rot_rad, "points": points
            })
            
            if cls_id == CLS_LONG_PLATE:
                is_long_plate_present = True

        # --- 计数逻辑  ---
        counts_info = []
        # 统计 XiongMiaoYang 数量 (ID 1) - 无论是否有long_plate都统计
        panda_count = sum(1 for o in detected_objects if o['cls_id'] == CLS_PANDA_SHEEP)
        if panda_count > 0:
            counts_info.append(f"XiongMaoYang: {panda_count}")
        
        # 统计肥牛数量 (ID 5)
        fat_beef_count = sum(1 for o in detected_objects if o['cls_id'] == 5)
        if fat_beef_count > 0:
            counts_info.append(f"FatBeef: {fat_beef_count}")
        
        # 统计牛胸数量 (ID 6)
        beef_brisket_count = sum(1 for o in detected_objects if o['cls_id'] == 6)
        if beef_brisket_count > 0:
            counts_info.append(f"BeefBrisket: {beef_brisket_count}")

        # --- 质检逻辑 ---
        errors = self.check_quality_rules(detected_objects)
        
        # 绘制结果
        drawn_img = self.draw_results(orig_img, detected_objects, counts_info) 
        
        # --- 文件保存逻辑 ---
        base_filename = os.path.basename(img_path)
        
        # 归档 long_plate 的图片
        if is_long_plate_present:
            archive_dir = os.path.join(output_root_folder, ARCHIVE_FOLDER_NAME)
            os.makedirs(archive_dir, exist_ok=True)
            cv2.imwrite(os.path.join(archive_dir, base_filename), drawn_img)
        
        # 如果没有long_plate但有菜品检测结果，也保存到结果文件夹
        if not is_long_plate_present and detected_objects:
            # 创建all_results文件夹保存所有检测结果
            all_results_dir = os.path.join(output_root_folder, "all_results")
            os.makedirs(all_results_dir, exist_ok=True)
            cv2.imwrite(os.path.join(all_results_dir, base_filename), drawn_img)

        # 归档 QC 错误图片
        if errors:
            for err_type in errors:
                save_dir = os.path.join(output_root_folder, err_type)
                os.makedirs(save_dir, exist_ok=True)
                cv2.imwrite(os.path.join(save_dir, base_filename), drawn_img)
            return errors
        
        return []

    def process_folder(self, input_folder, output_root_folder):
        print(f"开始处理: {input_folder}")
        
        # 预先创建错误文件夹
        error_types = ["error_missing_leaf", "error_wrong_angle"]
        for folder in error_types:
            os.makedirs(os.path.join(output_root_folder, folder), exist_ok=True)
        
        # 确保归档文件夹也存在
        os.makedirs(os.path.join(output_root_folder, ARCHIVE_FOLDER_NAME), exist_ok=True)

        image_paths = []
        for fmt in ["*.jpg", "*.jpeg", "*.png", "*.bmp"]:
            image_paths.extend(glob.glob(os.path.join(input_folder, fmt)))
            
        print(f"共找到 {len(image_paths)} 张图像，目标检测类别: {TARGET_CLASS_IDS}")
        
        total_errors = 0
        
        for p in image_paths:
            errors = self.process_image(p, output_root_folder, TARGET_CLASS_IDS)
            total_errors += len(errors)
        
        print(f"处理完成，总计发现 {total_errors} 个错误实例。")


# --- 主程序入口 ---
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='出餐口识别项目 - 使用YOLOv8 OBB模型进行目标检测和质检')
    parser.add_argument('--model', type=str, default='best.pt', help='模型文件路径 (默认: best.pt)')
    parser.add_argument('--input', type=str, required=True, help='输入图片文件夹路径')
    parser.add_argument('--output', type=str, default='output', help='输出结果文件夹路径 (默认: output)')
    parser.add_argument('--conf', type=float, default=0.6, help='置信度阈值 (默认: 0.6)')
    parser.add_argument('--iou', type=float, default=0.4, help='IOU阈值 (默认: 0.4)')
    
    args = parser.parse_args()
    
    # 获取模型文件的绝对路径
    if not os.path.isabs(args.model):
        args.model = os.path.join(os.path.dirname(__file__), args.model)
    
    print(f"模型路径: {args.model}")
    print(f"输入文件夹: {args.input}")
    print(f"输出文件夹: {args.output}")
    print(f"置信度阈值: {args.conf}")
    print(f"IOU阈值: {args.iou}")
    
    qc = YOLOv8_PT_QC(args.model, conf_thresh=args.conf, iou_thresh=args.iou)
    qc.process_folder(args.input, args.output)