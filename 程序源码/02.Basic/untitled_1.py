from libs.PipeLine import PipeLine, ScopedTiming
from libs.AIBase import AIBase
from libs.AI2D import Ai2d
import os,sys,gc,time,random,utime
import ujson
from media.media import *
from time import *
import nncase_runtime as nn
import ulab.numpy as np
import image
import aidemo

# 自定义人脸检测类，继承自AIBase基类
class FaceDetectionApp(AIBase):
    def __init__(self, kmodel_path, model_input_size, anchors, confidence_threshold=0.5, nms_threshold=0.2, rgb888p_size=[224,224], display_size=[1920,1080], debug_mode=0):
        super().__init__(kmodel_path, model_input_size, rgb888p_size, debug_mode)  # 调用基类的构造函数
        self.kmodel_path = kmodel_path  # 模型文件路径
        self.class_id = ["one","two","three","four","five","six","seven","eight","nine"]
        self.model_input_size = model_input_size  # 模型输入分辨率
        self.confidence_threshold = confidence_threshold  # 置信度阈值
        self.nms_threshold = nms_threshold  # NMS（非极大值抑制）阈值
        self.anchors = anchors  # 锚点数据，用于目标检测
        self.rgb888p_size = [ALIGN_UP(rgb888p_size[0], 16), rgb888p_size[1]]  # sensor给到AI的图像分辨率，并对宽度进行16的对齐
        self.display_size = [ALIGN_UP(display_size[0], 16), display_size[1]]  # 显示分辨率，并对宽度进行16的对齐
        self.debug_mode = debug_mode  # 是否开启调试模式
        self.ai2d = Ai2d(debug_mode)  # 实例化Ai2d，用于实现模型预处理
        self.ai2d.set_ai2d_dtype(nn.ai2d_format.NCHW_FMT, nn.ai2d_format.NCHW_FMT, np.uint8, np.uint8)  # 设置Ai2d的输入输出格式和类型

    # 配置预处理操作
    def config_preprocess(self, input_image_size=None):
        with ScopedTiming("set preprocess config", self.debug_mode > 0):
            ai2d_input_size = input_image_size if input_image_size else self.rgb888p_size
            top, bottom, left, right = self.get_padding_param()
            self.ai2d.pad([0, 0, 0, 0, top, bottom, left, right], 0, [104, 117, 123])
            self.ai2d.resize(nn.interp_method.tf_bilinear, nn.interp_mode.half_pixel)
            self.ai2d.build([1,3,ai2d_input_size[1],ai2d_input_size[0]],[1,3,self.model_input_size[1],self.model_input_size[0]])

    # 自定义当前任务的后处理，results是模型输出array列表
    def postprocess(self, results):
        det_res = []
        with ScopedTiming("postprocess", self.debug_mode > 0):
            # 1. 收集所有超过置信度阈值的框
            # 结果格式暂时存为: [x1, y1, x2, y2, class_id, score] (左上角和右下角坐标)
            # 这样方便后续计算IoU
            raw_boxes = []

            for i in range(2100):
                result = results[0][0][:, i]
                max_score = max(result[4:])
                if max_score > self.confidence_threshold:
                    # 获取类别
                    cls_id = list(result[4:]).index(max_score)

                    # 获取中心点坐标和宽高 (模型原始输出)
                    cx = result[0]
                    cy = result[1]
                    w = result[2]
                    h = result[3]

                    # 将中心点+宽高 转换为 左上角(x1)和右下角(x2)
                    # 注意：这里先不乘缩放比例，或者统一乘，只要IoU计算一致即可。
                    # 为了坐标准确，这里直接计算在rgb888p_size下的坐标
                    scale = max(self.rgb888p_size) / max(self.model_input_size)

                    # 转换为左上角坐标 (x1, y1) 和 右下角坐标 (x2, y2)
                    x1 = (cx - w / 2) * scale
                    y1 = (cy - h / 2) * scale
                    x2 = (cx + w / 2) * scale
                    y2 = (cy + h / 2) * scale

                    raw_boxes.append([x1, y1, x2, y2, cls_id, max_score])

            # 2. 如果检测到了框，进行NMS处理
            if len(raw_boxes) > 0:
                # 按置信度降序排序
                raw_boxes.sort(key=lambda x: x[5], reverse=True)

                keep_boxes = []
                while len(raw_boxes) > 0:
                    # 取出置信度最高的框
                    best_box = raw_boxes[0]
                    keep_boxes.append(best_box)
                    raw_boxes = raw_boxes[1:] # 移除已选中的框

                    # 如果剩下的框不多了，就不用算了
                    if len(raw_boxes) == 0:
                        break

                    # 计算当前最佳框与剩余框的IoU
                    # 这里的逻辑是：如果同类别且重叠度高，则剔除
                    temp_boxes = []
                    for box in raw_boxes:
                        # 计算IoU
                        # 交集坐标
                        xx1 = max(best_box[0], box[0])
                        yy1 = max(best_box[1], box[1])
                        xx2 = min(best_box[2], box[2])
                        yy2 = min(best_box[3], box[3])

                        # 交集面积
                        w = max(0, xx2 - xx1)
                        h = max(0, yy2 - yy1)
                        inter_area = w * h

                        # 并集面积
                        area1 = (best_box[2] - best_box[0]) * (best_box[3] - best_box[1])
                        area2 = (box[2] - box[0]) * (box[3] - box[1])
                        union_area = area1 + area2 - inter_area

                        iou = inter_area / union_area if union_area > 0 else 0

                        # 如果IoU小于阈值，保留该框（放入临时列表等待下一轮）
                        # 注意：这里通常只针对同类别做NMS，但为了简化代码且效果通常够用，这里对所有框做NMS
                        if iou < self.nms_threshold:
                            temp_boxes.append(box)

                    raw_boxes = temp_boxes

                # 3. 将NMS筛选后的框转换为绘图需要的格式
                # 绘图函数需要: [center_x, center_y, w, h, class_id, score]
                for box in keep_boxes:
                    x1, y1, x2, y2, cls_id, score = box
                    w = x2 - x1
                    h = y2 - y1
                    cx = x1 + w / 2
                    cy = y1 + h / 2
                    det_res.append([cx, cy, w, h, cls_id, score])

        return det_res

    # 绘制检测结果到画面上
    def draw_result(self, pl, dets):
        with ScopedTiming("display_draw", self.debug_mode > 0):
            if dets:
                pl.osd_img.clear()
                for det in dets:
                    # 将检测框的坐标转换为显示分辨率下的坐标
                    x, y, w, h = map(lambda x: int(round(x, 0)), det[:4])
                    x = x * self.display_size[0] // self.rgb888p_size[0]
                    y = y * self.display_size[1] // self.rgb888p_size[1]
                    w = w * self.display_size[0] // self.rgb888p_size[0]
                    h = h * self.display_size[1] // self.rgb888p_size[1]

                    # 绘制矩形框
                    pl.osd_img.draw_rectangle(x - w//2, y - h // 2, w, h, color=(255, 0, 255, 0), thickness=1)
                    # 绘制标签和置信度
                    pl.osd_img.draw_string_advanced(x - w//2, y - h // 2, 15, "{} {:.2f}".format(self.class_id[det[-2]], det[-1]), thickness=1, color=(255, 0, 255, 0))
            else:
                pl.osd_img.clear()

    # 获取padding参数
    def get_padding_param(self):
        dst_w = self.model_input_size[0]
        dst_h = self.model_input_size[1]
        ratio_w = dst_w / self.rgb888p_size[0]
        ratio_h = dst_h / self.rgb888p_size[1]
        ratio = min(ratio_w, ratio_h)
        new_w = int(ratio * self.rgb888p_size[0])
        new_h = int(ratio * self.rgb888p_size[1])
        dw = (dst_w - new_w) / 2
        dh = (dst_h - new_h) / 2
        top = int(round(0))
        bottom = int(round(dh * 2 + 0.1))
        left = int(round(0))
        right = int(round(dw * 2 - 0.1))
        return top, bottom, left, right

if __name__ == "__main__":
    # 显示模式，默认"hdmi",可以选择"hdmi"和"lcd"
    display_mode="lcd"
    # k230保持不变，k230d可调整为[640,360]
    rgb888p_size = [1920, 1080]

    if display_mode=="hdmi":
        display_size=[1920,1080]
    else:
        display_size=[800,480]
    # 设置模型路径和其他参数
    kmodel_path = "/sdcard/best.kmodel"
    # 其它参数
    confidence_threshold = 0.7
    nms_threshold = 0.2  # NMS阈值，如果框还是多，可以调低到0.1
    anchor_len = None
    det_dim = 4
    anchors_path = None
    anchors = None
    anchors = None

    # 初始化PipeLine
    pl = PipeLine(rgb888p_size=rgb888p_size, display_size=display_size, display_mode=display_mode)
    pl.create()
    # 初始化自定义人脸检测实例
    yolo_det = FaceDetectionApp(kmodel_path, model_input_size=[320, 320], anchors=anchors, confidence_threshold=confidence_threshold, nms_threshold=nms_threshold, rgb888p_size=rgb888p_size, display_size=display_size, debug_mode=0)
    yolo_det.config_preprocess()

    try:
        while True:
            os.exitpoint()
            with ScopedTiming("total",1):
                img = pl.get_frame()
                res = yolo_det.run(img)
                yolo_det.draw_result(pl, res)
                pl.show_image()
                gc.collect()
    except Exception as e:
        print(e)
    finally:
        yolo_det.deinit()
        pl.destroy()
