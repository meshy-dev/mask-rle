#!/usr/bin/env python3
"""
Visualization comparison script (English version)
Generate horizontal bar chart showing volume comparison of ten formats
"""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from main import create_mock_mask_image, compare_image_formats


def create_sample_image():
    """Create sample image for display"""
    # Create a small sample image
    width, height = 200, 150
    
    # Create black background image
    image = Image.new('RGBA', (width, height), (0, 0, 0, 255))
    draw = ImageDraw.Draw(image)
    
    # Circle radius
    radius = 25
    
    # Calculate center positions of three circles
    center_x = width // 2
    center_y = height // 2
    
    # Three circle center x coordinates
    circle_centers = [
        (center_x - 75, center_y),  # Left circle
        (center_x, center_y),       # Center circle
        (center_x + 75, center_y)   # Right circle
    ]
    
    # Draw three white circles
    for center_x, center_y in circle_centers:
        left = center_x - radius
        top = center_y - radius
        right = center_x + radius
        bottom = center_y + radius
        draw.ellipse([left, top, right, bottom], fill=(255, 255, 255, 255))
    
    return image


def create_visualization():
    """Create visualization chart"""
    # Get data
    (png_bytes, jpg_bytes, pyrle_bytes, png_gzip_bytes, jpg_gzip_bytes, pyrle_gzip_bytes,
     jpg_base64_bytes, png_base64_bytes, jpg_base64_gzip_bytes, png_base64_gzip_bytes) = compare_image_formats()
    
    # Prepare data
    formats_raw = [
        "RLE+gzip",
        "PNG+base64+gzip",
        "PNG+gzip", 
        "JPG+base64+gzip",
        "PNG",
        "RLE",
        "PNG+base64",
        "JPG+gzip",
        "JPG+base64",
        "JPG"
    ]
    
    sizes_raw = [
        len(pyrle_gzip_bytes),
        len(png_base64_gzip_bytes),
        len(png_gzip_bytes),
        len(jpg_base64_gzip_bytes),
        len(png_bytes),
        len(pyrle_bytes),
        len(png_base64_bytes),
        len(jpg_gzip_bytes),
        len(jpg_base64_bytes),
        len(jpg_bytes)
    ]
    
    # Sort by size from smallest to largest
    sorted_data = sorted(zip(formats_raw, sizes_raw), key=lambda x: x[1])
    formats = [item[0] for item in sorted_data]
    sizes = [item[1] for item in sorted_data]
    
    # Create chart
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 10))
    fig.suptitle('Image Format Transmission Volume Comparison', fontsize=16, fontweight='bold')
    
    # Left: Sample image
    ax1.set_title('Test Image Sample', fontsize=14, fontweight='bold')
    sample_img = create_sample_image()
    ax1.imshow(sample_img)
    ax1.axis('off')
    
    # Add image description
    ax1.text(0.5, -0.05, '1024×768 Black & White Image\nThree White Circles', 
             ha='center', va='top', transform=ax1.transAxes,
             fontsize=12, bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray"))
    
    # Right: Horizontal bar chart
    ax2.set_title('Transmission Volume Comparison (Less is Better)', fontsize=14, fontweight='bold')
    
    # Create horizontal bar chart
    y_pos = np.arange(len(formats))
    colors = ['#2E8B57', '#3CB371', '#4682B4', '#6495ED', '#FF8C00', '#DC143C', '#9370DB', '#20B2AA', '#FF69B4', '#FF4500']
    bars = ax2.barh(y_pos, sizes, color=colors)
    
    # Add value labels
    for i, (bar, size) in enumerate(zip(bars, sizes)):
        width = bar.get_width()
        ax2.text(width + max(sizes) * 0.01, bar.get_y() + bar.get_height()/2, 
                f'{size:,} bytes\n({size/1024:.1f} KB)', 
                ha='left', va='center', fontsize=10, fontweight='bold')
    
    # Set y-axis labels
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(formats, fontsize=12, fontweight='bold')
    
    # Set x-axis
    ax2.set_xlabel('File Size (bytes)', fontsize=12, fontweight='bold')
    ax2.grid(axis='x', alpha=0.3)
    
    # Add "Less is Better" hint
    ax2.text(0.02, 0.98, '← Less is Better', 
             transform=ax2.transAxes, fontsize=14, fontweight='bold',
             color='red', ha='left', va='top',
             bbox=dict(boxstyle="round,pad=0.5", facecolor="yellow", alpha=0.8))
    
    # Adjust layout
    plt.tight_layout()
    
    # Save image
    output_filename = "format_comparison_visualization_en.png"
    plt.savefig(output_filename, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✅ Visualization chart saved: {output_filename}")
    
    # Close chart to free memory
    plt.close()
    
    return output_filename


def create_simple_bar_chart():
    """Create simple bar chart (if the above is too complex)"""
    # Get data
    (png_bytes, jpg_bytes, pyrle_bytes, png_gzip_bytes, jpg_gzip_bytes, pyrle_gzip_bytes,
     jpg_base64_bytes, png_base64_bytes, jpg_base64_gzip_bytes, png_base64_gzip_bytes) = compare_image_formats()
    
    # Prepare data
    formats_raw = [
        "RLE+gzip",
        "PNG+base64+gzip",
        "PNG+gzip", 
        "JPG+base64+gzip",
        "PNG",
        "RLE",
        "PNG+base64",
        "JPG+gzip",
        "JPG+base64",
        "JPG"
    ]
    
    sizes_raw = [
        len(pyrle_gzip_bytes),
        len(png_base64_gzip_bytes),
        len(png_gzip_bytes),
        len(jpg_base64_gzip_bytes),
        len(png_bytes),
        len(pyrle_bytes),
        len(png_base64_bytes),
        len(jpg_gzip_bytes),
        len(jpg_base64_bytes),
        len(jpg_bytes)
    ]
    
    # Sort by size from smallest to largest
    sorted_data = sorted(zip(formats_raw, sizes_raw), key=lambda x: x[1])
    formats = [item[0] for item in sorted_data]
    sizes = [item[1] for item in sorted_data]
    
    # Create chart
    plt.figure(figsize=(12, 8))
    
    # Create horizontal bar chart
    y_pos = np.arange(len(formats))
    colors = ['#2E8B57', '#3CB371', '#4682B4', '#6495ED', '#FF8C00', '#DC143C', '#9370DB', '#20B2AA', '#FF69B4', '#FF4500']
    bars = plt.barh(y_pos, sizes, color=colors)
    
    # Add value labels
    for i, (bar, size) in enumerate(zip(bars, sizes)):
        width = bar.get_width()
        plt.text(width + max(sizes) * 0.01, bar.get_y() + bar.get_height()/2, 
                f'{size:,} bytes ({size/1024:.1f} KB)', 
                ha='left', va='center', fontsize=10, fontweight='bold')
    
    # Set labels and title
    plt.yticks(y_pos, formats, fontsize=12, fontweight='bold')
    plt.xlabel('File Size (bytes)', fontsize=12, fontweight='bold')
    plt.title('Image Format Transmission Volume Comparison (Less is Better)', fontsize=14, fontweight='bold')
    
    # Add grid and hint
    plt.grid(axis='x', alpha=0.3)
    plt.text(0.02, 0.98, '← Less is Better', 
             transform=plt.gca().transAxes, fontsize=14, fontweight='bold',
             color='red', ha='left', va='top',
             bbox=dict(boxstyle="round,pad=0.5", facecolor="yellow", alpha=0.8))
    
    # Adjust layout
    plt.tight_layout()
    
    # Save image
    output_filename = "simple_format_comparison_en.png"
    plt.savefig(output_filename, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✅ Simple bar chart saved: {output_filename}")
    
    # Close chart to free memory
    plt.close()
    
    return output_filename


if __name__ == "__main__":
    print("🎨 Generating visualization chart...")
    
    try:
        # Try to generate complex version
        filename = create_visualization()
    except Exception as e:
        print(f"Complex version generation failed: {e}")
        print("Generating simple version...")
        filename = create_simple_bar_chart()
    
    print("✅ Visualization completed!") 