"""
Image Generator Module
Handles text-to-image generation using Stable Diffusion
Supports both GPU and CPU execution
"""

import torch
from diffusers import StableDiffusionPipeline, DPMSolverMultistepScheduler
from PIL import Image
import time
from typing import List, Tuple, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ImageGenerator:
    """Text-to-image generator using Stable Diffusion"""
    
    def __init__(self, device: Optional[str] = None):
        """
        Initialize the image generator
        
        Args:
            device: Device to use ('cuda', 'cpu', or None for auto-detection)
        """
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"Using device: {self.device}")
        
        self.pipeline = None
        self._load_model()
    
    def _load_model(self):
        """Load the Stable Diffusion model"""
        try:
            logger.info("Loading Stable Diffusion model...")
            model_id = "runwayml/stable-diffusion-v1-5"  # Open-source model
            
            # Load pipeline with appropriate settings
            self.pipeline = StableDiffusionPipeline.from_pretrained(
                model_id,
                dtype=torch.float16 if self.device == "cuda" else torch.float32,
                safety_checker=None,  # We'll implement our own content filtering
                requires_safety_checker=False
            )
            
            # Use DPMSolver for faster inference
            self.pipeline.scheduler = DPMSolverMultistepScheduler.from_config(
                self.pipeline.scheduler.config
            )
            
            # Enable memory efficient attention if available
            if hasattr(self.pipeline, "enable_attention_slicing"):
                self.pipeline.enable_attention_slicing()
            
            if self.device == "cuda" and hasattr(self.pipeline, "enable_xformers_memory_efficient_attention"):
                try:
                    self.pipeline.enable_xformers_memory_efficient_attention()
                except Exception as e:
                    logger.warning(f"Could not enable xformers: {e}")
            
            self.pipeline = self.pipeline.to(self.device)

            # Optimize for inference on CPU if accelerate is available; otherwise skip
            if self.device == "cpu":
                try:
                    # Prefer sequential CPU offload when available
                    if hasattr(self.pipeline, "enable_sequential_cpu_offload"):
                        self.pipeline.enable_sequential_cpu_offload()
                    elif hasattr(self.pipeline, "enable_model_cpu_offload"):
                        # This requires accelerate; guard with try/except
                        self.pipeline.enable_model_cpu_offload()
                except Exception as e:
                    logger.warning(f"CPU offload not enabled: {e}. Continuing without offload.")
            
            logger.info("Model loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            raise
    
    def generate(
        self,
        prompt: str,
        negative_prompt: str = "",
        num_images: int = 1,
        num_inference_steps: int = 50,
        guidance_scale: float = 7.5,
        height: int = 512,
        width: int = 512,
        seed: Optional[int] = None
    ) -> Tuple[List[Image.Image], float]:
        """
        Generate images from text prompt
        
        Args:
            prompt: Text description of the image
            negative_prompt: Things to avoid in the image
            num_images: Number of images to generate
            num_inference_steps: Number of denoising steps (more = better quality, slower)
            guidance_scale: How closely to follow the prompt (higher = more adherence)
            height: Image height in pixels
            width: Image width in pixels
            seed: Random seed for reproducibility
            
        Returns:
            Tuple of (list of PIL Images, generation time in seconds)
        """
        if self.pipeline is None:
            raise RuntimeError("Model not loaded. Call _load_model() first.")
        
        start_time = time.time()
        
        # Set seed for reproducibility
        generator = None
        if seed is not None:
            generator = torch.Generator(device=self.device).manual_seed(seed)
        
        try:
            # Generate images
            with torch.autocast(self.device) if self.device == "cuda" else torch.no_grad():
                images = self.pipeline(
                    prompt=prompt,
                    negative_prompt=negative_prompt if negative_prompt else None,
                    num_images_per_prompt=num_images,
                    num_inference_steps=num_inference_steps,
                    guidance_scale=guidance_scale,
                    height=height,
                    width=width,
                    generator=generator
                ).images
            
            generation_time = time.time() - start_time
            logger.info(f"Generated {num_images} image(s) in {generation_time:.2f} seconds")
            
            return images, generation_time
            
        except Exception as e:
            logger.error(f"Error during generation: {e}")
            raise
    
    def enhance_prompt(self, prompt: str, style: str = "photorealistic") -> str:
        """
        Enhance prompt with quality descriptors based on style
        
        Args:
            prompt: Original prompt
            style: Style preference (photorealistic, artistic, cartoon)
            
        Returns:
            Enhanced prompt
        """
        style_descriptors = {
            "photorealistic": "highly detailed, professional photography, 4K, ultra-realistic, sharp focus",
            "artistic": "artistic, masterpiece, high quality, detailed, beautiful composition",
            "cartoon": "cartoon style, vibrant colors, clean lines, animated, high quality illustration"
        }
        
        base_enhancements = "highly detailed, high quality, best quality"
        style_enhancement = style_descriptors.get(style.lower(), base_enhancements)
        
        enhanced = f"{prompt}, {style_enhancement}"
        return enhanced
    
    def get_device_info(self) -> dict:
        """Get information about the current device"""
        info = {
            "device": self.device,
            "cuda_available": torch.cuda.is_available()
        }
        
        if torch.cuda.is_available():
            info["cuda_device"] = torch.cuda.get_device_name(0)
            info["cuda_memory"] = f"{torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB"
        
        return info




