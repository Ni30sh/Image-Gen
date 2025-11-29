"""
Watermark Module
Adds watermarks to generated images to indicate AI origin
"""

from PIL import Image, ImageDraw, ImageFont
import os
from typing import Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Watermarker:
    """Adds watermarks to images to indicate AI generation"""
    
    def __init__(self, watermark_text: str = "AI Generated"):
        """
        Initialize watermarker
        
        Args:
            watermark_text: Text to display as watermark
        """
        self.watermark_text = watermark_text
        self.font = None
        self._load_font()
    
    def _load_font(self):
        """Load font for watermark text"""
        try:
            # Try to load a system font
            font_paths = [
                "arial.ttf",
                "Arial.ttf",
                "/System/Library/Fonts/Helvetica.ttc",  # macOS
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",  # Linux
                "C:/Windows/Fonts/arial.ttf"  # Windows
            ]
            
            for font_path in font_paths:
                if os.path.exists(font_path):
                    self.font = ImageFont.truetype(font_path, 20)
                    logger.info(f"Loaded font from {font_path}")
                    return
            
            # Fallback to default font
            self.font = ImageFont.load_default()
            logger.info("Using default font")
            
        except Exception as e:
            logger.warning(f"Could not load custom font: {e}. Using default.")
            self.font = ImageFont.load_default()
    
    def add_watermark(
        self,
        image: Image.Image,
        position: str = "bottom-right",
        opacity: float = 0.6,
        text: Optional[str] = None
    ) -> Image.Image:
        """
        Add watermark to image
        
        Args:
            image: PIL Image to watermark
            position: Position of watermark ('bottom-right', 'bottom-left', 'top-right', 'top-left', 'center')
            opacity: Opacity of watermark (0.0 to 1.0)
            text: Custom watermark text (optional)
            
        Returns:
            Watermarked PIL Image
        """
        watermark_text = text or self.watermark_text
        
        # Create a copy to avoid modifying original
        watermarked = image.copy()
        
        # Create overlay for watermark
        overlay = Image.new('RGBA', watermarked.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Calculate text size and position
        bbox = draw.textbbox((0, 0), watermark_text, font=self.font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Add padding
        padding = 10
        box_width = text_width + padding * 2
        box_height = text_height + padding * 2
        
        # Calculate position
        width, height = watermarked.size
        positions = {
            "bottom-right": (width - box_width - padding, height - box_height - padding),
            "bottom-left": (padding, height - box_height - padding),
            "top-right": (width - box_width - padding, padding),
            "top-left": (padding, padding),
            "center": ((width - box_width) // 2, (height - box_height) // 2)
        }
        
        x, y = positions.get(position, positions["bottom-right"])
        
        # Draw semi-transparent background
        alpha = int(255 * opacity)
        draw.rectangle(
            [x, y, x + box_width, y + box_height],
            fill=(0, 0, 0, alpha)
        )
        
        # Draw text
        text_x = x + padding
        text_y = y + padding
        draw.text(
            (text_x, text_y),
            watermark_text,
            font=self.font,
            fill=(255, 255, 255, 255)
        )
        
        # Composite overlay onto image
        watermarked = Image.alpha_composite(
            watermarked.convert('RGBA'),
            overlay
        ).convert('RGB')
        
        return watermarked
    
    def add_corner_badge(
        self,
        image: Image.Image,
        size: int = 50,
        opacity: float = 0.8
    ) -> Image.Image:
        """
        Add a small corner badge indicating AI generation
        
        Args:
            image: PIL Image
            size: Size of the badge in pixels
            opacity: Opacity of the badge
            
        Returns:
            Image with corner badge
        """
        watermarked = image.copy()
        overlay = Image.new('RGBA', watermarked.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)
        
        width, height = watermarked.size
        
        # Draw circular badge in top-right corner
        alpha = int(255 * opacity)
        margin = 10
        draw.ellipse(
            [width - size - margin, margin, width - margin, size + margin],
            fill=(0, 0, 0, alpha)
        )
        
        # Add "AI" text
        font_size = size // 3
        try:
            badge_font = ImageFont.truetype(self.font.path, font_size) if hasattr(self.font, 'path') else self.font
        except:
            badge_font = self.font
        
        text = "AI"
        bbox = draw.textbbox((0, 0), text, font=badge_font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        text_x = width - size - margin + (size - text_width) // 2
        text_y = margin + (size - text_height) // 2
        
        draw.text(
            (text_x, text_y),
            text,
            font=badge_font,
            fill=(255, 255, 255, 255)
        )
        
        watermarked = Image.alpha_composite(
            watermarked.convert('RGBA'),
            overlay
        ).convert('RGB')
        
        return watermarked




