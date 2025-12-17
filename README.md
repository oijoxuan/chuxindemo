# 前后端完整系统使用说明

## 系统架构

- **后端**: Flask API服务器 (Python)
- **前端**: React + TypeScript + Vite
- **模型**: YOLOv8 OBB模型 (best.pt)

## 快速开始

### 1. 安装后端依赖

```bash
cd /Users/xuan/Downloads/demotest
pip install -r requirements_api.txt
```

### 2. 启动后端API服务器（终端1）

```bash
# 方法1: 在demotest文件夹中使用启动脚本
./start_api.sh

# 方法2: 在demotest文件夹中直接运行
python3 api_server.py
```

后端服务器将在 `http://localhost:5000` 启动

### 3. 在Image_Recognition_Demo文件夹中启动前端开发服务器（终端2）

```bash
cd Image_Recognition_Demo
npm install  # 首次运行需要安装依赖
npm run dev
```

前端将在 `http://localhost:5173` 启动（Vite默认端口）

## 功能说明

### 1. 上传图片
- **方式1**: 点击上传区域，选择本地图片文件
- **方式2**: 点击"从testpic文件夹选择图片"，从testpic文件夹中选择测试图片

### 2. 开始检测
- 点击"开始检测"按钮
- 系统会调用best.pt模型进行检测
- 显示检测进度动画

### 3. 检测结果

每张图片的检测结果包含：

#### 3.1 结果标题
- 格式: `{文件名}检测结果`
- 例如: `20251108152500.jpg检测结果`

#### 3.2 菜品种类
显示检测到的菜品名称：
- **xiongmiaoyang** → "草原熊猫羊（大份）"
- **fat_beef** → "牧场金樽凝脂肥牛"
- **beef_brisket** → "金牌嫩牛胸"

#### 3.3 基础信息
- 当检测到xiongmiaoyang时显示: `识别出肉卷{X数量}片`
- 未检测到xiongmiaoyang时不显示基础信息

#### 3.4 问题说明
可能的问题：
- **未识别到绿叶** (error_missing_leaf)
- **装饰物未平行于长边** (error_wrong_angle)
- **肉卷片数过少** (数量 < 37)
- **肉卷片数过多** (数量 > 42)
- **未检测到夹持卡片** （采集到的熊猫羊均为未放置卡片的负样本）
- **无** (没有问题)

#### 3.5 合格性判定
- **合格**: 0个问题
- **轻微不合格**: 1个问题
- **一般不合格**: 2个问题
- **严重不合格**: 3个或以上问题

#### 3.6 结果图片
显示带标注的检测结果图片，包含：
- 检测框（不同类别不同颜色）
- 长边指示线
- 类别标签和置信度
- 计数信息

## API接口说明

### POST /api/detect
图片检测接口

**请求**:
- Content-Type: multipart/form-data
- 参数: `file` (图片文件)

**响应**:
```json
{
  "filename": "20251108152500.jpg",
  "dishName": ["草原熊猫羊（大份）"],
  "basicInfo": "识别出肉卷40片",
  "problems": ["无"],
  "qualityStatus": "合格",
  "resultImage": "data:image/jpeg;base64,..."
}
```

### GET /api/test-images
获取testpic文件夹中的图片列表

**响应**:
```json
{
  "images": [
    {
      "filename": "20251108152500.jpg",
      "path": "/api/testpic/20251108152500.jpg"
    }
  ]
}
```

### GET /api/testpic/<filename>
获取testpic文件夹中的图片文件

### GET /health
健康检查接口

## 文件结构

```
demotest/
├── api_server.py              # Flask后端API服务器
├── requirements_api.txt        # 后端依赖
├── start_api.sh               # 启动脚本
├── best.pt                    # YOLOv8模型文件
├── testpic/                   # 测试图片文件夹
│   └── *.jpg
├── Image_Recognition_Demo/     # 前端项目
│   ├── src/
│   │   ├── App.tsx
│   │   └── components/
│   │       └── DetectionPage.tsx
│   └── package.json
└── 系统使用说明.md            # 本文档
```

## 注意事项

1. **端口冲突**: 确保5000端口（后端）和5173端口（前端）未被占用
2. **CORS**: 后端已配置CORS，允许前端跨域请求
3. **模型文件**: 确保best.pt文件在项目根目录
4. **测试图片**: testpic文件夹中的图片可以通过API访问

## 故障排除

### 后端无法启动
- 检查Python版本（需要Python 3.8+）
- 检查依赖是否安装完整: `pip install -r requirements_api.txt`
- 检查模型文件是否存在

### 前端无法连接后端
- 检查后端是否启动: `curl http://localhost:5000/health`
- 检查API_BASE_URL是否正确（默认: http://localhost:5000）
- 检查浏览器控制台是否有CORS错误

### 检测结果不正确
- 检查模型文件是否正确
- 调整置信度阈值（当前为0.3）
- 检查图片格式是否支持

## 开发说明

### 修改菜品名称映射
编辑 `api_server.py` 中的 `DISH_NAME_MAP`:
```python
DISH_NAME_MAP = {
    1: "草原熊猫羊（大份）",
    5: "牧场金樽凝脂肥牛",
    6: "金牌嫩牛胸"
}
```

### 修改问题判定规则
编辑 `api_server.py` 中的 `check_quality_rules` 函数

### 修改合格性判定标准
编辑 `api_server.py` 中检测结果生成部分的合格性判定逻辑

## predict代码解析
这是一个基于YOLOv8 OBB（Oriented Bounding Box）模型的出餐口识别和质量检测项目。

## 项目功能

1. **目标检测**: 使用训练好的YOLOv8模型检测出餐口场景中的多个目标类别
2. **角度计算**: 计算检测到的目标（特别是卡片）的偏移角度
3. **质量检测**: 自动检测出餐口摆放是否符合规范

## 检测类别

项目可以检测以下6个类别：

- **long_plate** (ID: 0) - 长盘，紫色
- **xiongmiaoyang** (ID: 1) - 熊猫羊，粉色
- **label_blue** (ID: 2) - 蓝色标签卡片，蓝色
- **label_green** (ID: 3) - 绿色标签卡片，绿色
- **plate** (ID: 4) - 盘子，红色
- **sheep_leaf** (ID: 7) - 绿叶，黄色

## 代码逻辑说明

### 1. 模型加载 (`YOLOv8_PT_QC.__init__`)

- 使用 `ultralytics.YOLO` 加载 `best.pt` 模型文件
- 设置置信度阈值和IOU阈值

## 三、代码逻辑详细解析

### 3.1 整体流程

```
输入图片 → 模型推理 → 提取检测结果 → 计数统计 → 质量检测 → 可视化绘制 → 结果保存
```

### 3.2 核心类：YOLOv8_PT_QC

#### 3.2.1 初始化 (`__init__`)

```python
def __init__(self, model_path, conf_thresh=0.4, iou_thresh=0.7):
    self.conf_threshold = conf_thresh  # 置信度阈值
    self.iou_threshold = iou_thresh    # IOU阈值
    self.model = YOLO(model_path)      # 加载模型
```

**参数说明**:
- `model_path`: 模型文件路径（如 "best.pt"）
- `conf_thresh`: 置信度阈值，低于此值的检测结果会被过滤
- `iou_thresh`: IOU阈值，用于非极大值抑制（NMS）

#### 3.2.2 图像处理主流程 (`process_image`)

**步骤1: 读取图片**
```python
orig_img = cv2.imread(img_path)
```

**步骤2: 模型推理**
```python
results_obj = self.model.predict(
    orig_img, 
    conf=self.conf_threshold, 
    iou=self.iou_threshold,
    classes=target_class_ids,  # 只检测指定类别
    verbose=False
)[0]
```

**关键点**:
- 使用 `model.predict()` 进行推理
- `classes` 参数限制只检测目标类别（0,1,2,3,4,7）
- 返回的是OBB（旋转框）结果

**步骤3: 提取检测结果**
```python
if results_obj.obb is None:
    return  # 没有检测到目标

for i in range(len(results_obj.obb)):
    cls_id = int(results_obj.obb.cls[i])      # 类别ID
    conf = float(results_obj.obb.conf[i])      # 置信度
    cx, cy, w, h, rot_rad = results_obj.obb.xywhr[i].tolist()  # 中心点、宽高、角度
    points = results_obj.obb.xyxyxyxy[i].cpu().numpy().astype(np.int32)  # 4个顶点坐标
```

**提取的信息**:
- `cls_id`: 类别ID（0-7）
- `conf`: 置信度（0-1）
- `cx, cy`: 旋转框中心点坐标
- `w, h`: 旋转框的宽度和高度
- `rot_rad`: 旋转角度（弧度）
- `points`: 旋转框的4个顶点坐标（用于绘制）

**步骤4: 计数逻辑**
```python
if is_long_plate_present:
    panda_count = sum(1 for o in detected_objects if o['cls_id'] == CLS_PANDA_SHEEP)
    counts_info.append(f"XiongMaoYang: {panda_count}")
```

如果检测到长盘（long_plate），统计熊猫羊（xiongmiaoyang）的数量。

**步骤5: 质量检测 (`check_quality_rules`)**

检测两类错误：

**错误1: 缺少绿叶**
```python
# 找到置信度最高的盘子
main_plate = max(plates, key=lambda x: x['conf'])

# 检查是否有绿叶在盘子内
has_leaf_inside = False
for leaf in leaves:
    if self.is_center_inside(leaf['points'], main_plate['points']):
        has_leaf_inside = True
        break

if not has_leaf_inside:
    errors.append("error_missing_leaf")
```

**判断逻辑**: 检查绿叶的中心点是否在主盘子的旋转框内。

**错误2: 角度错误**
```python
# 计算盘子和卡片的角度
angle_p, _ = self.get_visual_angle_and_length(main_plate['w'], main_plate['h'], main_plate['rot_rad'])
angle_c, _ = self.get_visual_angle_and_length(main_card['w'], main_card['h'], main_card['rot_rad'])

# 计算偏差（应该垂直，即90度）
deviation = abs(abs(angle_p - angle_c) - 90)
if deviation > 20:  # 偏差超过20度
    errors.append("error_wrong_angle")
```

**判断逻辑**: 
- 卡片应该与盘子垂直（90度）
- 如果偏差超过20度，判定为角度错误

**步骤6: 角度计算 (`get_visual_angle_and_length`)**

```python
def get_visual_angle_and_length(self, w, h, angle_rad):
    angle_deg = math.degrees(angle_rad)  # 转换为度数
    if w < h:
        visual_angle = angle_deg + 90    # 如果高度大于宽度，角度+90
        length = h
    else:
        visual_angle = angle_deg
        length = w
    return visual_angle % 180, length    # 角度归一化到0-180度
```

**逻辑说明**:
- 根据宽度和高度判断长轴
- 如果高度>宽度，说明长轴是垂直的，角度需要+90度
- 返回归一化到0-180度的角度和长度

**步骤7: 结果可视化 (`draw_results`)**

绘制内容：
1. **旋转框**: 用不同颜色绘制每个检测框
2. **长边指示线**: 白色线段表示目标的长轴方向
3. **中心点**: 用彩色圆点标记
4. **标签**: 显示类别名称和置信度
5. **计数信息**: 显示XiongMaoYang数量

**步骤8: 结果保存**

保存到不同文件夹：
- `long_plate_archive/`: 包含long_plate的图片
- `error_missing_leaf/`: 缺少绿叶的错误图片
- `error_wrong_angle/`: 角度错误的图片

### 3.3 文件夹处理 (`process_folder`)

```python
def process_folder(self, input_folder, output_root_folder):
    # 1. 创建输出文件夹
    # 2. 查找所有图片文件（jpg, jpeg, png, bmp）
    # 3. 逐个处理每张图片
    # 4. 统计错误总数
```

## 四、输入输出说明

### 4.1 输入

- **格式**: 图片文件（jpg, jpeg, png, bmp）
- **路径**: 可以是单张图片或包含图片的文件夹

### 4.2 输出

**输出图片包含**:
1. 彩色检测框（不同类别不同颜色）
2. 长边指示线（白色线段）
3. 类别标签和置信度
4. XiongMaoYang数量（如果存在）

**输出文件夹结构**:
```
output/
├── long_plate_archive/      # 包含long_plate的图片
├── error_missing_leaf/      # 缺少绿叶的错误
└── error_wrong_angle/       # 角度错误
```

### 4.3 检测结果数据结构

每个检测对象包含：
```python
{
    "cls_id": 0,              # 类别ID
    "conf": 0.95,             # 置信度
    "cx": 640.0,              # 中心X坐标
    "cy": 360.0,              # 中心Y坐标
    "w": 200.0,               # 宽度
    "h": 150.0,               # 高度
    "rot_rad": 0.523,         # 旋转角度（弧度）
    "points": [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]  # 4个顶点坐标
}
```