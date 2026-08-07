# 手机相机焦距与清晰度测试方向文档

> 本文档聚焦 **小米/荣耀手机相机** 的焦距切换与清晰度测试流程。

---

## 一、行业背景

手机影像是 2026 年消费电子竞争最激烈的赛道:

- 小米:徕卡联名,14U/15U 主推可变光圈 + 多焦段(0.6x/1x/2x/3.2x/5x/10x/60x/100x)
- 荣耀:鹰眼相机,Honor Magic6/7 系列主推抓拍 + 长焦清晰度
- 核心卖点从"像素数量"转向"焦距覆盖 + 成像清晰度"
- 每次 OTA 升级 ISP 参数,需全焦段回归清晰度

**薪资参考(一线)**: 3-5 年经验 22-40 万

---

## 二、焦距与清晰度测试分层架构

```
┌──────────────────────────────────────────────────────┐
│              焦距清晰度测试金字塔                       │
├──────────────────────────────────────────────────────┤
│                                                        │
│         户外场景测试(长焦远景/变焦实拍)                 │  ← 少量,主观+客观
│       ┌──────────────────────────────┐                │
│       │   实验室清晰度测试(标板+灯箱)  │                │  ← 中量,标准化
│     ┌──────────────────────────────┐ │                │
│     │    焦段切换响应测试(时延)      │ │                │  ← 大量,自动化
│   ┌──────────────────────────────┐ │ │                │
│   │   ISP 锐化/降噪参数验证        │ │ │                │  ← 最多,算法层
│   └──────────────────────────────┘ │ │                │
│     └──────────────────────────────┘ │                │
│       └──────────────────────────────┘                │
├──────────────────────────────────────────────────────┤
│  ISP参数 → 焦段切换 → 标板清晰度 → 户外实拍           │
└──────────────────────────────────────────────────────┘
```

---

## 三、焦距体系与测试重点

### 3.1 手机焦段矩阵(以小米 15 Ultra 为例)

| 焦段 | 倍率 | 镜头 | 像素 | 测试重点 |
|---|---|---|---|---|
| 超广角 | 0.6x | 12mm | 50MP | 边缘畸变/暗角/拼接 |
| 主摄 | 1x | 23mm | 50MP | 中心+边缘清晰度/色彩 |
| 人像 | 2x | 46mm(裁切) | 50MP | 裁切清晰度/肤色 |
| 中长焦 | 3.2x | 75mm | 50MP | 中焦清晰度/对焦速度 |
| 长焦 | 5x | 120mm | 200MP | 潜望长焦解析力 |
| 超长焦 | 10x | 240mm(融合) | — | 融合算法/清晰度衰减 |
| 极限变焦 | 60x-100x | 数字变焦 | — | 可用性/防抖/画面稳定性 |

### 3.2 荣耀焦段矩阵(以 Honor Magic7 为例)

| 焦段 | 倍率 | 镜头 | 测试重点 |
|---|---|---|---|
| 超广角 | 0.5x | 13mm | 边缘画质/畸变 |
| 主摄 | 1x | 23mm | 鹰眼抓拍/动态清晰度 |
| 长焦 | 3x | 70mm | 人像/中焦清晰度 |
| 超长焦 | 6x-50x | 180mm 潜望 | 长焦解析力/防抖 |

---

## 四、核心测试流程

### 4.1 实验室清晰度测试流程(标准化)

```
1. 环境搭建
   → 标准光源灯箱(D65 5500K / A 2856K / TL84 4000K)
   → ISO 12233 分辨率标板(增强型)
   → 手机固定支架(确保标板充满画面)
   → 距离: 标板到手机 = 标板宽度 × 25 倍

2. 逐焦段采集
   → 切换到 0.6x → 拍 3 张
   → 切换到 1x   → 拍 3 张
   → 切换到 2x   → 拍 3 张
   → 切换到 3.2x → 拍 3 张
   → 切换到 5x   → 拍 3 张
   → 切换到 10x  → 拍 3 张
   → 每个焦段 × 每种光源(D65/A/TL84)

3. 清晰度分析(Imatest / Python+OpenCV)
   → 中心区域 SFR → MTF50
   → 四角区域 SFR → MTF50
   → 中心与边缘清晰度比值
   → 不同焦段清晰度衰减曲线

4. 判定标准
   → 主摄中心 MTF50 > 2000 LW/PH
   → 长焦(5x)中心 MTF50 > 1500 LW/PH
   → 边缘/中心比 > 60%
   → 焦段间清晰度无突变(平滑衰减)
```

### 4.2 焦段切换响应测试

```
测试目标: 验证焦段切换的速度和流畅度

步骤:
  1. 启动相机 APP,默认 1x
  2. 点击 5x 按钮
  3. 测量: 点击→画面稳定(无模糊)的时间
  4. 快速切换 1x → 5x → 1x → 5x(连续 10 次)
  5. 滑动变焦条: 1x 缓慢滑到 10x(2 秒内)

期望:
  → 单次切换 <300ms 画面稳定
  → 连续切换无卡顿/崩溃
  → 滑动变焦平滑过渡(无跳变)
  → 切换后第一帧不模糊

验证: 高速相机拍屏幕 + ADB logcat 时间戳 + 帧分析
```

### 4.3 长焦防抖测试

```
测试目标: 验证高倍变焦下 OIS+EIS 防抖效果

步骤:
  1. 切换到 10x / 30x / 60x
  2. 手持拍摄静止目标 3 秒
  3. 手持行走拍摄 3 秒
  4. 录制视频 10 秒

期望:
  → 10x: 画面稳定,取景框不抖
  → 30x: 画面轻微抖动但可取景
  → 60x: 画面抖动明显但有防抖辅助线
  → 视频无明显果冻效应

验证: 画面抖动幅度(像素级位移分析) + 主观评分
```

### 4.4 户外长焦实拍测试

```
测试目标: 验证真实场景下长焦清晰度

场景设计:
  → 远景建筑(500m+): 测 5x/10x/30x 文字可读性
  → 月亮拍摄: 测 60x/100x 环形山细节
  → 文字翻拍(3m/5m/10m): 测各焦段文字清晰度
  → 夜间远景(低照度): 测长焦夜景清晰度
  → 逆光远景: 测 HDR + 长焦清晰度

对比方式:
  → 同场景与上代机型对比
  → 同场景与竞品对比(小米 vs 荣耀 vs 三星/苹果)
  → 盲评打分(多人 1-10 分)
```

---

## 五、清晰度核心指标

### 5.1 客观指标

| 指标 | 含义 | 测试方法 | 参考标准 |
|---|---|---|---|
| **MTF50** | 50% 调制度对应的空间频率 | ISO 12233 标板 SFR | 1x >2000, 5x >1500 LW/PH |
| **MTF50P** | 峰值调制度对应频率 | SFR 峰值 | 与 MTF50 差距 <10% |
| **边缘/中心比** | 四角 MTF50 / 中心 MTF50 | SFR 四角 + 中心 | >60% |
| **焦段衰减率** | 相邻焦段 MTF50 比值 | 各焦段 MTF50 对比 | 衰减 <30%/焦段 |
| **切换时延** | 焦段切换到画面稳定 | ADB 时间戳 + 帧分析 | <300ms |
| **防抖位移** | 高倍变焦画面抖动幅度 | 像素级帧间位移 | 10x <5px, 30x <15px |

### 5.2 主观评分维度(盲评)

| 维度 | 评分标准(1-10) | 适用焦段 |
|---|---|---|
| 中心清晰度 | 画面中心细节丰富度 | 全焦段 |
| 边缘清晰度 | 四角细节衰减程度 | 1x/0.6x |
| 焦段过渡 | 切换时画面连续性 | 全焦段 |
| 防抖效果 | 高倍变焦稳定性 | 10x+ |
| 色彩一致性 | 不同焦段色彩差异 | 全焦段 |
| 整体可用性 | 用户实际体验 | 全焦段 |

---

## 六、关键技术栈

| 类别 | 技术/工具 | 用途 |
|---|---|---|
| 图像分析 | Imatest Master | MTF50/SFR 工业标准分析 |
| 图像处理 | OpenCV(Python) | 自动化 SFR/MTF 计算 |
| 数据分析 | numpy/pandas/matplotlib | 焦段衰减曲线绘制 |
| 自动化 | Python + ADB | 相机 APP 自动操作 + 截图 |
| 标板 | ISO 12233 增强型 | 分辨率测试靶标 |
| 灯箱 | D65/A/TL84 光源 | 标准光源环境 |
| 高速相机 | 1000fps | 焦段切换帧分析 |
| AI 评测 | NIMA/DBCNN | 清晰度深度学习评分 |
| 测试框架 | pytest | 参数化焦段 × 光源测试 |
| CI/CD | GitHub Actions | ISP 升级后自动回归 |

---

## 七、自动化测试脚本示例(概念)

```python
"""手机相机焦距清晰度自动化测试 —— 概念示例。

面试讲点:
1. 用 Python + ADB 自动操控手机相机,逐焦段拍摄标板
2. 用 OpenCV 计算 SFR/MTF50,量化清晰度
3. 与本项目 pytest 框架结合,参数化(焦段 × 光源)测试
4. 生成焦段衰减曲线,可视化清晰度表现
"""
import subprocess
import cv2
import numpy as np
import pytest


# 焦段配置(以小米 15U 为例)
ZOOM_LEVELS = [
    ("0.6x", 0.6),
    ("1x", 1.0),
    ("2x", 2.0),
    ("3.2x", 3.2),
    ("5x", 5.0),
    ("10x", 10.0),
]

# 光源配置
LIGHT_SOURCES = ["D65", "A_2856K", "TL84"]


def adb_tap(x, y):
    """通过 ADB 点击屏幕坐标。"""
    subprocess.run(["adb", "shell", "input", "tap", str(x), str(y)])


def adb_screenshot(path):
    """通过 ADB 截图并拉取到本地。"""
    subprocess.run(["adb", "shell", "screencap", "-p", "/sdcard/shot.png"])
    subprocess.run(["adb", "pull", "/sdcard/shot.png", path])


def calculate_mtf50(gray_img):
    """用倾斜边缘法计算 MTF50。

    1. 检测标板边缘
    2. 计算边缘扩散函数(ESF)
    3. 微分得到线扩散函数(LSF)
    4. FFT 得到 MTF 曲线
    5. 取 50% 调制度对应的频率
    """
    # 边缘检测
    edges = cv2.Canny(gray_img, 50, 150)
    # 计算 ESF → LSF → MTF(简化版)
    # 实际用 Imatest 或完整 SFR 算法
    row_profile = gray_img[gray_img.shape[0]//2, :]
    esf = row_profile.astype(np.float64)
    lsf = np.diff(esf)
    mtf = np.abs(np.fft.fft(lsf))
    mtf = mtf / mtf.max()
    # 找 50% 对应频率
    freq_50 = np.where(mtf < 0.5)[0]
    mtf50 = freq_50[0] if len(freq_50) > 0 else 0
    return mtf50


class TestZoomSharpness:
    """焦距清晰度参数化测试。"""

    @pytest.mark.parametrize("zoom_name, zoom_value", ZOOM_LEVELS)
    @pytest.mark.parametrize("light", LIGHT_SOURCES)
    def test_center_mtf50(self, zoom_name, zoom_value, light):
        """各焦段中心 MTF50 应达标。"""
        # 1. ADB 切换焦段
        adb_tap(*get_zoom_button_position(zoom_value))
        import time; time.sleep(0.5)

        # 2. ADB 拍照
        adb_tap(*SHUTTER_POS)
        time.sleep(1)

        # 3. 截图/拉取
        img_path = f"results/{zoom_name}_{light}.png"
        adb_screenshot(img_path)

        # 4. 计算清晰度
        img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
        center = img[
            img.shape[0]//4 : img.shape[0]*3//4,
            img.shape[1]//4 : img.shape[1]*3//4,
        ]
        mtf50 = calculate_mtf50(center)

        # 5. 判定(不同焦段不同阈值)
        threshold = {
            0.6: 1200,  # 超广角略低
            1.0: 2000,  # 主摄最高
            2.0: 1800,  # 裁切
            3.2: 1700,  # 中长焦
            5.0: 1500,  # 长焦
            10.0: 1000, # 超长焦
        }
        min_mtf = threshold.get(zoom_value, 1000)
        assert mtf50 > min_mtf, (
            f"{zoom_name}@{light} 中心 MTF50={mtf50}, 期望>{min_mtf}"
        )

    def test_edge_to_center_ratio(self):
        """边缘/中心清晰度比应 >60%。"""
        img = cv2.imread("results/1x_D65.png", cv2.IMREAD_GRAYSCALE)
        h, w = img.shape
        center_mtf = calculate_mtf50(img[h//4:3*h//4, w//4:3*w//4])
        corner_mtf = calculate_mtf50(img[:h//4, :w//4])
        ratio = corner_mtf / center_mtf if center_mtf > 0 else 0
        assert ratio > 0.6, f"边缘/中心比={ratio:.2f}, 期望>0.60"

    def test_zoom_switch_latency(self):
        """焦段切换到画面稳定应 <300ms。"""
        # ADB 发送切换指令
        start_time = subprocess.check_output(
            ["adb", "shell", "date", "+%s%N"]
        ).decode().strip()

        adb_tap(*get_zoom_button_position(5.0))

        # 轮询截图直到画面稳定
        for _ in range(30):  # 最多等 300ms
            import time; time.sleep(0.01)
            adb_screenshot("results/zoom_check.png")
            img = cv2.imread("results/zoom_check.png", cv2.IMREAD_GRAYSCALE)
            # 检查画面是否稳定(帧间差异 < 阈值)
            if is_image_stable(img):
                break

        end_time = subprocess.check_output(
            ["adb", "shell", "date", "+%s%N"]
        ).decode().strip()

        elapsed_ms = (int(end_time) - int(start_time)) / 1e6
        assert elapsed_ms < 300, f"焦段切换过慢: {elapsed_ms:.0f}ms"
```

---

## 八、小米 vs 荣耀 焦距清晰度对比要点

| 对比维度 | 小米(徕卡) | 荣耀(鹰眼) | 测试方法 |
|---|---|---|---|
| 主摄清晰度 | 徕卡调色 + 高解析 | 鹰眼抓拍 + 高动态 | ISO 12233 标板 MTF50 |
| 长焦清晰度 | 5x 潜望 200MP | 3x/6x 潜望 | 远景文字可读性 |
| 变焦范围 | 0.6x-100x | 0.5x-50x | 极限变焦可用性 |
| 焦段切换速度 | 徕卡镜头切换 | 鹰眼快速切换 | ADB 时间戳 |
| 防抖效果 | OIS+EIS | OIS+EIS+AI | 高倍变焦手持测试 |
| 夜间长焦 | 徕卡夜景 | 鹰眼夜拍 | 低照度标板 |
| 人像焦段 | 75mm 徕卡人像 | 70mm 人像 | 人像肤色 + 虚化 |
| 抓拍清晰度 | 运动抓拍 | 鹰眼瞬时抓拍 | 运动物体连拍 |

---

## 九、与本项目的技能迁移点

| 本项目已有技能 | 相机测试对应能力 | 迁移度 |
|---|---|---|
| Python + pytest | 焦段 × 光源参数化测试 | 95% |
| Playwright UI 自动化 | ADB 相机 APP 自动操作 | 75% |
| conftest.py fixture | 灯箱/标板环境配置 | 80% |
| HTML 报告生成 | MTF50 衰减曲线报告 | 85% |
| CI/CD(GitHub Actions) | ISP 升级后自动回归 | 90% |
| 性能测试(Locust) | 焦段切换时延测试 | 70% |
| numpy 数据分析 | SFR/MTF50 计算 | 85% |
| 参数化测试 | 多焦段 × 多光源矩阵 | 95% |

**迁移建议**: 焦距清晰度测试核心增量是 **Imatest + SFR/MTF 算法 + ADB 相机控制**,建议:
1. 学习 OpenCV 图像处理基础(1 周)
2. 理解 SFR/MTF50 计算原理(3 天)
3. 安装 Imatest 试用版实操(1 周)
4. 用 Python + ADB 写相机自动拍摄脚本(1 周)
5. 搭建 pytest 参数化焦段清晰度测试 demo(2 周)

---

## 十、面试讲点

> "我的项目经验中,Python + pytest 参数化测试、numpy 数据分析、CI/CD 自动化回归这些能力可以直接迁移到手机相机焦距清晰度测试。相机测试的核心增量是 SFR/MTF50 图像质量指标和 Imatest 分析工具。我计划用 Python + OpenCV 实现一个自动化的焦段清晰度测试 demo:通过 ADB 控制手机逐焦段拍摄 ISO 12233 标板,用 OpenCV 计算 MTF50,生成焦段衰减曲线,结合 pytest 参数化实现 6 个焦段 × 3 种光源的矩阵测试,最终输出 HTML 报告。这个思路和我现有项目的测试架构完全一致。"
