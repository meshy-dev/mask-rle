#!/usr/bin/env python3
"""
生成模拟掩码图片（模拟前端Canvas输出）
生成 1024 * 768 的图片，支持PNG(RGBA)和JPG(RGB)两种格式
图片整体为黑色，中心水平分布三个半径为 128 的白色正圆，相邻两个圆圆心之间的距离是 384
模拟前端Canvas的toDataURL()方法输出的格式，比较两种格式的传输体积
"""

from PIL import Image, ImageDraw
import io
import json
import numpy as np
import pyrle
import gzip


def create_mock_mask_image():
    """
    创建模拟掩码图片的核心逻辑
    返回PIL Image对象，不保存文件
    
    Returns:
        PIL.Image: 生成的图片对象
    """
    # 图片尺寸
    width, height = 1024, 768
    
    # 创建黑色背景图片 (RGBA格式，模拟前端Canvas输出)
    image = Image.new('RGBA', (width, height), (0, 0, 0, 255))  # RGBA模式，黑色背景，完全不透明
    draw = ImageDraw.Draw(image)
    
    # 圆的半径
    radius = 128
    
    # 计算三个圆的圆心位置
    # 图片中心点
    center_x = width // 2
    center_y = height // 2
    
    # 三个圆的圆心x坐标
    # 中间圆的圆心在图片中心
    # 左边圆的圆心在中间圆左侧384像素
    # 右边圆的圆心在中间圆右侧384像素
    circle_centers = [
        (center_x - 384, center_y),  # 左边圆
        (center_x, center_y),        # 中间圆
        (center_x + 384, center_y)   # 右边圆
    ]
    
    # 绘制三个白色圆
    for center_x, center_y in circle_centers:
        # 计算圆的边界框
        left = center_x - radius
        top = center_y - radius
        right = center_x + radius
        bottom = center_y + radius
        
        # 绘制白色圆（RGBA格式，白色，完全不透明）
        draw.ellipse([left, top, right, bottom], fill=(255, 255, 255, 255))
    
    return image


def get_mock_mask_png_bytes():
    """
    获取PNG格式的模拟掩码图片的bytes数据（RGBA格式，模拟前端Canvas输出）
    确保与浏览器Canvas生成的PNG格式完全对齐
    
    Returns:
        bytes: PNG格式的图片数据
    """
    image = create_mock_mask_image()
    
    # 确保图片是RGBA格式（与浏览器Canvas一致）
    if image.mode != 'RGBA':
        image = image.convert('RGBA')
    
    # 将图片保存到内存中的bytes，使用与浏览器Canvas一致的设置
    buffer = io.BytesIO()
    
    # 浏览器Canvas的PNG生成设置：
    # - optimize=False: 不进行额外的优化（与浏览器Canvas行为一致）
    # - compress_level=6: zlib默认压缩级别（与浏览器Canvas一致）
    # - pnginfo=None: 不添加额外的metadata（与浏览器Canvas一致）
    # - dpi=None: 不设置DPI信息（与浏览器Canvas一致）
    image.save(buffer, "PNG", 
               optimize=False, 
               compress_level=6,
               pnginfo=None,
               dpi=None)
    png_bytes = buffer.getvalue()
    buffer.close()
    
    print(f"PNG格式图片数据大小: {len(png_bytes)} bytes")
    print(f"图片尺寸: {image.size[0]} x {image.size[1]}")
    print(f"图片模式: {image.mode}")
    print(f"PNG压缩级别: 6 (zlib默认)")
    print(f"PNG优化: 关闭 (与浏览器Canvas一致)")
    print(f"PNG metadata: 最小化 (与浏览器Canvas一致)")
    
    return png_bytes


def get_mock_mask_jpg_bytes():
    """
    获取JPG格式的模拟掩码图片的bytes数据（RGB格式）
    
    Returns:
        bytes: JPG格式的图片数据
    """
    image = create_mock_mask_image()
    
    # 转换为RGB格式（JPG不支持透明通道）
    rgb_image = image.convert('RGB')
    
    # 将图片保存到内存中的bytes
    buffer = io.BytesIO()
    rgb_image.save(buffer, "JPEG", quality=95)
    jpg_bytes = buffer.getvalue()
    buffer.close()
    
    print(f"JPG格式图片数据大小: {len(jpg_bytes)} bytes")
    print(f"图片尺寸: {rgb_image.size[0]} x {rgb_image.size[1]}")
    print(f"图片模式: {rgb_image.mode}")
    
    return jpg_bytes


def get_mock_mask_pyrle_bytes():
    """
    获取pyrle格式的模拟掩码图片的bytes数据
    
    Returns:
        bytes: pyrle格式的JSON编码数据
    """
    image = create_mock_mask_image()
    
    # 1. 将图片转为灰度，获取其二维矩阵
    gray_image = image.convert('L')
    mask_array = np.array(gray_image)
    
    # 2. 除以255，确保其变为0-1 binary mask
    binary_mask = mask_array / 255.0
    
    # 3. 用pyrle提供的encode方法将其转换为RLE编码
    rle_encoded = pyrle.encode(binary_mask)
    
    # 4. 用json.dumps将RLE编码转换为紧凑的json编码
    # 将numpy数组转换为Python列表以便JSON序列化
    rle_list = rle_encoded.tolist()
    json_str = json.dumps(rle_list, separators=(',', ':'))
    pyrle_bytes = json_str.encode('utf-8')
    
    print(f"pyrle格式图片数据大小: {len(pyrle_bytes)} bytes")
    print(f"图片尺寸: {image.size[0]} x {image.size[1]}")
    print(f"RLE编码长度: {len(rle_encoded)} 个runs")
    print(f"JSON字符串长度: {len(json_str)} 字符")
    
    return pyrle_bytes


def get_mock_mask_png_gzip_bytes():
    """
    获取PNG格式的模拟掩码图片的gzip压缩bytes数据
    
    Returns:
        bytes: PNG格式的gzip压缩数据
    """
    png_bytes = get_mock_mask_png_bytes()
    gzip_bytes = gzip.compress(png_bytes, compresslevel=6)
    
    print(f"PNG+gzip格式图片数据大小: {len(gzip_bytes)} bytes")
    print(f"压缩率: {(1 - len(gzip_bytes) / len(png_bytes)) * 100:.1f}%")
    
    return gzip_bytes


def get_mock_mask_jpg_gzip_bytes():
    """
    获取JPG格式的模拟掩码图片的gzip压缩bytes数据
    
    Returns:
        bytes: JPG格式的gzip压缩数据
    """
    jpg_bytes = get_mock_mask_jpg_bytes()
    gzip_bytes = gzip.compress(jpg_bytes, compresslevel=6)
    
    print(f"JPG+gzip格式图片数据大小: {len(gzip_bytes)} bytes")
    print(f"压缩率: {(1 - len(gzip_bytes) / len(jpg_bytes)) * 100:.1f}%")
    
    return gzip_bytes


def get_mock_mask_pyrle_gzip_bytes():
    """
    获取pyrle格式的模拟掩码图片的gzip压缩bytes数据
    
    Returns:
        bytes: pyrle格式的gzip压缩数据
    """
    pyrle_bytes = get_mock_mask_pyrle_bytes()
    gzip_bytes = gzip.compress(pyrle_bytes, compresslevel=6)
    
    print(f"pyrle+gzip格式图片数据大小: {len(gzip_bytes)} bytes")
    print(f"压缩率: {(1 - len(gzip_bytes) / len(pyrle_bytes)) * 100:.1f}%")
    
    return gzip_bytes


def get_mock_mask_jpg_base64_bytes():
    """
    获取JPG格式的模拟掩码图片的base64编码bytes数据
    
    Returns:
        bytes: JPG格式的base64编码数据
    """
    jpg_bytes = get_mock_mask_jpg_bytes()
    import base64
    base64_str = base64.b64encode(jpg_bytes).decode('utf-8')
    base64_bytes = base64_str.encode('utf-8')
    
    print(f"JPG+base64格式图片数据大小: {len(base64_bytes)} bytes")
    print(f"base64编码大小: {len(base64_str)} 字符")
    print(f"base64膨胀率: {(len(base64_bytes) / len(jpg_bytes) - 1) * 100:.1f}%")
    
    return base64_bytes


def get_mock_mask_png_base64_bytes():
    """
    获取PNG格式的模拟掩码图片的base64编码bytes数据
    
    Returns:
        bytes: PNG格式的base64编码数据
    """
    png_bytes = get_mock_mask_png_bytes()
    import base64
    base64_str = base64.b64encode(png_bytes).decode('utf-8')
    base64_bytes = base64_str.encode('utf-8')
    
    print(f"PNG+base64格式图片数据大小: {len(base64_bytes)} bytes")
    print(f"base64编码大小: {len(base64_str)} 字符")
    print(f"base64膨胀率: {(len(base64_bytes) / len(png_bytes) - 1) * 100:.1f}%")
    
    return base64_bytes


def get_mock_mask_jpg_base64_gzip_bytes():
    """
    获取JPG格式的模拟掩码图片的base64编码+gzip压缩bytes数据
    
    Returns:
        bytes: JPG格式的base64编码+gzip压缩数据
    """
    jpg_base64_bytes = get_mock_mask_jpg_base64_bytes()
    gzip_bytes = gzip.compress(jpg_base64_bytes, compresslevel=6)
    
    print(f"JPG+base64+gzip格式图片数据大小: {len(gzip_bytes)} bytes")
    print(f"压缩率: {(1 - len(gzip_bytes) / len(jpg_base64_bytes)) * 100:.1f}%")
    
    return gzip_bytes


def get_mock_mask_png_base64_gzip_bytes():
    """
    获取PNG格式的模拟掩码图片的base64编码+gzip压缩bytes数据
    
    Returns:
        bytes: PNG格式的base64编码+gzip压缩数据
    """
    png_base64_bytes = get_mock_mask_png_base64_bytes()
    gzip_bytes = gzip.compress(png_base64_bytes, compresslevel=6)
    
    print(f"PNG+base64+gzip格式图片数据大小: {len(gzip_bytes)} bytes")
    print(f"压缩率: {(1 - len(gzip_bytes) / len(png_base64_bytes)) * 100:.1f}%")
    
    return gzip_bytes


def compare_image_formats():
    """
    比较PNG、JPG、pyrle三种格式及其gzip压缩版本和base64编码版本的传输体积
    图片整体为黑色，中心水平分布三个半径为 128 的白色正圆
    相邻两个圆圆心之间的距离是 384
    
    Returns:
        tuple: (png_bytes, jpg_bytes, pyrle_bytes, png_gzip_bytes, jpg_gzip_bytes, pyrle_gzip_bytes, 
                jpg_base64_bytes, png_base64_bytes, jpg_base64_gzip_bytes, png_base64_gzip_bytes)
    """
    print("模拟前端Canvas上传场景 - 比较图片格式传输体积（含gzip压缩）")
    print(f"圆半径: 128")
    print(f"圆心间距: 384")
    print("=" * 80)
    
    # 获取原始格式的bytes数据
    print("📊 PNG格式 (RGBA):")
    png_bytes = get_mock_mask_png_bytes()
    
    print("\n📊 JPG格式 (RGB):")
    jpg_bytes = get_mock_mask_jpg_bytes()
    
    print("\n📊 pyrle格式 (RLE + JSON):")
    pyrle_bytes = get_mock_mask_pyrle_bytes()
    
    print("\n" + "=" * 80)
    print("🗜️ gzip压缩版本:")
    print("=" * 80)
    
    # 获取gzip压缩版本的bytes数据
    print("📊 PNG+gzip格式:")
    png_gzip_bytes = get_mock_mask_png_gzip_bytes()
    
    print("\n📊 JPG+gzip格式:")
    jpg_gzip_bytes = get_mock_mask_jpg_gzip_bytes()
    
    print("\n📊 pyrle+gzip格式:")
    pyrle_gzip_bytes = get_mock_mask_pyrle_gzip_bytes()
    
    print("\n" + "=" * 80)
    print("🔤 base64编码版本:")
    print("=" * 80)
    
    # 获取base64编码版本的bytes数据
    print("📊 JPG+base64格式:")
    jpg_base64_bytes = get_mock_mask_jpg_base64_bytes()
    
    print("\n📊 PNG+base64格式:")
    png_base64_bytes = get_mock_mask_png_base64_bytes()
    
    print("\n" + "=" * 80)
    print("🗜️ base64+gzip压缩版本:")
    print("=" * 80)
    
    # 获取base64+gzip压缩版本的bytes数据
    print("📊 JPG+base64+gzip格式:")
    jpg_base64_gzip_bytes = get_mock_mask_jpg_base64_gzip_bytes()
    
    print("\n📊 PNG+base64+gzip格式:")
    png_base64_gzip_bytes = get_mock_mask_png_base64_gzip_bytes()
    
    # 比较大小
    png_size = len(png_bytes)
    jpg_size = len(jpg_bytes)
    pyrle_size = len(pyrle_bytes)
    png_gzip_size = len(png_gzip_bytes)
    jpg_gzip_size = len(jpg_gzip_bytes)
    pyrle_gzip_size = len(pyrle_gzip_bytes)
    jpg_base64_size = len(jpg_base64_bytes)
    png_base64_size = len(png_base64_bytes)
    jpg_base64_gzip_size = len(jpg_base64_gzip_bytes)
    png_base64_gzip_size = len(png_base64_gzip_bytes)
    
    print("\n" + "=" * 80)
    print("📈 传输体积对比结果:")
    print("=" * 80)
    print("原始格式:")
    print(f"  PNG格式大小: {png_size:,} bytes ({png_size/1024:.1f} KB)")
    print(f"  JPG格式大小: {jpg_size:,} bytes ({jpg_size/1024:.1f} KB)")
    print(f"  pyrle格式大小: {pyrle_size:,} bytes ({pyrle_size/1024:.1f} KB)")
    print("\nbase64编码格式:")
    print(f"  PNG+base64大小: {png_base64_size:,} bytes ({png_base64_size/1024:.1f} KB)")
    print(f"  JPG+base64大小: {jpg_base64_size:,} bytes ({jpg_base64_size/1024:.1f} KB)")
    print("\ngzip压缩格式:")
    print(f"  PNG+gzip大小: {png_gzip_size:,} bytes ({png_gzip_size/1024:.1f} KB)")
    print(f"  JPG+gzip大小: {jpg_gzip_size:,} bytes ({jpg_gzip_size/1024:.1f} KB)")
    print(f"  pyrle+gzip大小: {pyrle_gzip_size:,} bytes ({pyrle_gzip_size/1024:.1f} KB)")
    print("\nbase64+gzip压缩格式:")
    print(f"  PNG+base64+gzip大小: {png_base64_gzip_size:,} bytes ({png_base64_gzip_size/1024:.1f} KB)")
    print(f"  JPG+base64+gzip大小: {jpg_base64_gzip_size:,} bytes ({jpg_base64_gzip_size/1024:.1f} KB)")
    
    # 找出最小的格式
    all_sizes = [
        ("PNG", png_size),
        ("JPG", jpg_size),
        ("pyrle", pyrle_size),
        ("PNG+gzip", png_gzip_size),
        ("JPG+gzip", jpg_gzip_size),
        ("pyrle+gzip", pyrle_gzip_size),
        ("PNG+base64", png_base64_size),
        ("JPG+base64", jpg_base64_size),
        ("PNG+base64+gzip", png_base64_gzip_size),
        ("JPG+base64+gzip", jpg_base64_gzip_size)
    ]
    all_sizes.sort(key=lambda x: x[1])
    
    smallest_format, smallest_size = all_sizes[0]
    largest_format, largest_size = all_sizes[9]
    
    if smallest_size < largest_size:
        difference = largest_size - smallest_size
        percentage = (difference / largest_size) * 100
        print(f"\n✅ {smallest_format}格式最小，相比{largest_format}格式节省 {difference:,} bytes ({percentage:.1f}%)")
    
    # 详细对比
    print(f"\n📊 详细对比:")
    print("原始格式对比:")
    print(f"  pyrle vs PNG: {pyrle_size:,} vs {png_size:,} bytes (差异: {pyrle_size - png_size:+,} bytes)")
    print(f"  pyrle vs JPG: {pyrle_size:,} vs {jpg_size:,} bytes (差异: {pyrle_size - jpg_size:+,} bytes)")
    print(f"  PNG vs JPG: {png_size:,} vs {jpg_size:,} bytes (差异: {png_size - jpg_size:+,} bytes)")
    
    print("\ngzip压缩格式对比:")
    print(f"  pyrle+gzip vs PNG+gzip: {pyrle_gzip_size:,} vs {png_gzip_size:,} bytes (差异: {pyrle_gzip_size - png_gzip_size:+,} bytes)")
    print(f"  pyrle+gzip vs JPG+gzip: {pyrle_gzip_size:,} vs {jpg_gzip_size:,} bytes (差异: {pyrle_gzip_size - jpg_gzip_size:+,} bytes)")
    print(f"  PNG+gzip vs JPG+gzip: {png_gzip_size:,} vs {jpg_gzip_size:,} bytes (差异: {png_gzip_size - jpg_gzip_size:+,} bytes)")
    
    print("\n压缩效果对比:")
    print(f"  PNG压缩效果: {png_size:,} → {png_gzip_size:,} bytes (节省: {png_size - png_gzip_size:,} bytes)")
    print(f"  JPG压缩效果: {jpg_size:,} → {jpg_gzip_size:,} bytes (节省: {jpg_size - jpg_gzip_size:,} bytes)")
    print(f"  pyrle压缩效果: {pyrle_size:,} → {pyrle_gzip_size:,} bytes (节省: {pyrle_size - pyrle_gzip_size:,} bytes)")
    
    print("=" * 80)
    
    return (png_bytes, jpg_bytes, pyrle_bytes, png_gzip_bytes, jpg_gzip_bytes, pyrle_gzip_bytes,
            jpg_base64_bytes, png_base64_bytes, jpg_base64_gzip_bytes, png_base64_gzip_bytes)


def gen_mock_mask():
    """
    兼容性函数，保持向后兼容
    现在返回bytes数据而不是文件名
    
    Returns:
        tuple: (png_bytes, jpg_bytes, pyrle_bytes, png_gzip_bytes, jpg_gzip_bytes, pyrle_gzip_bytes,
                jpg_base64_bytes, png_base64_bytes, jpg_base64_gzip_bytes, png_base64_gzip_bytes)
    """
    return compare_image_formats()


if __name__ == "__main__":
    gen_mock_mask() 