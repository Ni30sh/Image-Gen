"""
Storage Manager Module
Handles saving images with metadata and organizing output
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Optional
from PIL import Image
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StorageManager:
    """Manages storage of generated images and metadata"""
    
    def __init__(self, base_dir: str = "generated_images"):
        """
        Initialize storage manager
        
        Args:
            base_dir: Base directory for storing images
        """
        self.base_dir = base_dir
        self._ensure_directory_exists()
    
    def _ensure_directory_exists(self):
        """Create base directory if it doesn't exist"""
        os.makedirs(self.base_dir, exist_ok=True)
        logger.info(f"Storage directory: {os.path.abspath(self.base_dir)}")
    
    def save_image(
        self,
        image: Image.Image,
        prompt: str,
        filename: Optional[str] = None,
        format: str = "PNG",
        metadata: Optional[Dict] = None,
        negative_prompt: str = "",
        num_inference_steps: int = 50,
        guidance_scale: float = 7.5,
        seed: Optional[int] = None,
        style: str = "photorealistic",
        generation_time: float = 0.0
    ) -> Dict[str, str]:
        """
        Save image with metadata
        
        Args:
            image: PIL Image to save
            prompt: Text prompt used
            filename: Custom filename (optional)
            format: Image format (PNG, JPEG)
            metadata: Additional metadata dictionary
            negative_prompt: Negative prompt used
            num_inference_steps: Number of inference steps
            guidance_scale: Guidance scale used
            seed: Random seed used
            style: Style preference
            generation_time: Time taken to generate (seconds)
            
        Returns:
            Dictionary with file paths and metadata path
        """
        # Create timestamp-based directory structure
        timestamp = datetime.now().strftime("%Y-%m-%d")
        date_dir = os.path.join(self.base_dir, timestamp)
        os.makedirs(date_dir, exist_ok=True)
        
        # Generate filename if not provided
        if filename is None:
            timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            # Sanitize prompt for filename (first 30 chars, alphanumeric only)
            safe_prompt = "".join(c for c in prompt[:30] if c.isalnum() or c in (' ', '-', '_')).strip()
            safe_prompt = safe_prompt.replace(' ', '_')
            filename = f"{timestamp_str}_{safe_prompt}.{format.lower()}"
        
        # Ensure filename has correct extension
        if not filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            filename = f"{filename}.{format.lower()}"
        
        filepath = os.path.join(date_dir, filename)
        
        # Save image
        if format.upper() == "JPEG" or format.upper() == "JPG":
            # Convert RGBA to RGB for JPEG
            if image.mode == 'RGBA':
                rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                rgb_image.paste(image, mask=image.split()[3] if image.mode == 'RGBA' else None)
                image = rgb_image
            image.save(filepath, format="JPEG", quality=95)
        else:
            image.save(filepath, format="PNG")
        
        logger.info(f"Saved image: {filepath}")
        
        # Create metadata
        image_metadata = {
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "filename": filename,
            "filepath": filepath,
            "format": format.upper(),
            "timestamp": datetime.now().isoformat(),
            "parameters": {
                "num_inference_steps": num_inference_steps,
                "guidance_scale": guidance_scale,
                "seed": seed,
                "style": style,
                "generation_time": generation_time,
                "image_size": f"{image.width}x{image.height}"
            }
        }
        
        # Add custom metadata if provided
        if metadata:
            image_metadata["custom"] = metadata
        
        # Save metadata JSON
        metadata_filename = os.path.splitext(filename)[0] + "_metadata.json"
        metadata_path = os.path.join(date_dir, metadata_filename)
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(image_metadata, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved metadata: {metadata_path}")
        
        return {
            "image_path": filepath,
            "metadata_path": metadata_path,
            "filename": filename
        }
    
    def get_recent_images(self, limit: int = 10) -> List[Dict]:
        """
        Get list of recently generated images
        
        Args:
            limit: Maximum number of images to return
            
        Returns:
            List of image metadata dictionaries
        """
        images = []
        
        # Walk through date directories
        for date_dir in sorted(os.listdir(self.base_dir), reverse=True):
            date_path = os.path.join(self.base_dir, date_dir)
            if not os.path.isdir(date_path):
                continue
            
            # Find all metadata files
            for filename in os.listdir(date_path):
                if filename.endswith("_metadata.json"):
                    metadata_path = os.path.join(date_path, filename)
                    try:
                        with open(metadata_path, 'r', encoding='utf-8') as f:
                            metadata = json.load(f)
                            images.append(metadata)
                    except Exception as e:
                        logger.warning(f"Error reading metadata {metadata_path}: {e}")
            
            if len(images) >= limit:
                break
        
        # Sort by timestamp and return limited results
        images.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return images[:limit]
    
    def load_metadata(self, metadata_path: str) -> Dict:
        """
        Load metadata from JSON file
        
        Args:
            metadata_path: Path to metadata JSON file
            
        Returns:
            Metadata dictionary
        """
        with open(metadata_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_storage_stats(self) -> Dict:
        """
        Get statistics about stored images
        
        Returns:
            Dictionary with storage statistics
        """
        total_images = 0
        total_size = 0
        date_counts = {}
        
        for date_dir in os.listdir(self.base_dir):
            date_path = os.path.join(self.base_dir, date_dir)
            if not os.path.isdir(date_path):
                continue
            
            count = 0
            for filename in os.listdir(date_path):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    count += 1
                    filepath = os.path.join(date_path, filename)
                    total_size += os.path.getsize(filepath)
            
            if count > 0:
                date_counts[date_dir] = count
                total_images += count
        
        return {
            "total_images": total_images,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "images_by_date": date_counts,
            "base_directory": os.path.abspath(self.base_dir)
        }




