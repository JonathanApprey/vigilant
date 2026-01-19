"""
OpenVocabularyDetector - Core VLM Inference Module

This module implements zero-shot object detection using OWL-ViT 
(Vision Transformer for Open-World Localization), enabling detection 
of arbitrary objects based on natural language text queries.

Alignment with Matroid JD:
- "Adapt the latest VLMs" - Uses state-of-the-art Vision Language Model
- "Implement a video transformer model" - OWL-ViT is transformer-based
- "Understanding of theoretical underpinnings" - Well-documented architecture
"""

import os
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import logging

import torch
import numpy as np
from PIL import Image
from transformers import OwlViTProcessor, OwlViTForObjectDetection

logger = logging.getLogger(__name__)


@dataclass
class Detection:
    """Represents a single detection result."""
    label: str
    confidence: float
    bbox: Tuple[float, float, float, float]  # (x1, y1, x2, y2) normalized
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "label": self.label,
            "confidence": round(self.confidence, 4),
            "bbox": {
                "x1": round(self.bbox[0], 4),
                "y1": round(self.bbox[1], 4),
                "x2": round(self.bbox[2], 4),
                "y2": round(self.bbox[3], 4)
            }
        }


class OpenVocabularyDetector:
    """
    Open-vocabulary object detector using OWL-ViT.
    
    This class wraps the HuggingFace OWL-ViT model to provide:
    - Zero-shot detection based on text prompts
    - No retraining needed for new object classes
    - Real-time inference on GPU (or reduced FPS on CPU)
    
    Example:
        detector = OpenVocabularyDetector()
        detector.load_model()
        detections = detector.predict(image, ["person", "damaged product", "missing cap"])
    """
    
    MODEL_ID = "google/owlvit-base-patch32"
    
    def __init__(
        self,
        model_id: Optional[str] = None,
        device: Optional[str] = None,
        confidence_threshold: float = 0.1
    ):
        """
        Initialize the detector.
        
        Args:
            model_id: HuggingFace model identifier. Defaults to OWL-ViT base.
            device: 'cuda', 'cpu', or None for auto-detection.
            confidence_threshold: Minimum confidence score for detections.
        """
        self.model_id = model_id or self.MODEL_ID
        self.confidence_threshold = confidence_threshold
        
        # Device selection with fallback
        if device:
            self.device = device
        elif os.environ.get("FORCE_CPU"):
            self.device = "cpu"
        elif torch.cuda.is_available():
            self.device = "cuda"
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            self.device = "mps"  # Apple Silicon
        else:
            self.device = "cpu"
        
        self.model: Optional[OwlViTForObjectDetection] = None
        self.processor: Optional[OwlViTProcessor] = None
        self._is_loaded = False
        
        logger.info(f"OpenVocabularyDetector initialized. Device: {self.device}")
    
    def load_model(self) -> None:
        """
        Load the OWL-ViT model and processor.
        
        Models are cached by HuggingFace Transformers, so subsequent
        loads are fast.
        """
        if self._is_loaded:
            logger.info("Model already loaded, skipping.")
            return
        
        logger.info(f"Loading model: {self.model_id}")
        
        self.processor = OwlViTProcessor.from_pretrained(self.model_id)
        self.model = OwlViTForObjectDetection.from_pretrained(self.model_id)
        self.model.to(self.device)
        self.model.eval()
        
        self._is_loaded = True
        logger.info(f"Model loaded successfully on {self.device}")
    
    def predict(
        self,
        image: Image.Image,
        text_queries: List[str],
        confidence_threshold: Optional[float] = None
    ) -> List[Detection]:
        """
        Run zero-shot object detection on an image.
        
        Args:
            image: PIL Image to analyze.
            text_queries: List of text prompts describing objects to detect.
            confidence_threshold: Override instance threshold for this call.
        
        Returns:
            List of Detection objects with labels, scores, and bounding boxes.
        
        Raises:
            RuntimeError: If model is not loaded.
        """
        if not self._is_loaded:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        if not text_queries:
            return []
        
        threshold = confidence_threshold or self.confidence_threshold
        
        # Prepare inputs
        inputs = self.processor(
            text=[text_queries],  # Batch of 1
            images=image,
            return_tensors="pt"
        )
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Inference
        with torch.no_grad():
            outputs = self.model(**inputs)
        
        # Post-process to get boxes
        target_sizes = torch.tensor([image.size[::-1]]).to(self.device)  # (height, width)
        results = self.processor.post_process_object_detection(
            outputs=outputs,
            threshold=threshold,
            target_sizes=target_sizes
        )[0]  # Get first (only) batch
        
        # Convert to normalized coordinates and Detection objects
        width, height = image.size
        detections = []
        
        boxes = results["boxes"].cpu().numpy()
        scores = results["scores"].cpu().numpy()
        labels = results["labels"].cpu().numpy()
        
        for box, score, label_idx in zip(boxes, scores, labels):
            x1, y1, x2, y2 = box
            # Normalize to [0, 1]
            normalized_box = (
                x1 / width,
                y1 / height,
                x2 / width,
                y2 / height
            )
            detections.append(Detection(
                label=text_queries[label_idx],
                confidence=float(score),
                bbox=normalized_box
            ))
        
        # Sort by confidence descending
        detections.sort(key=lambda d: d.confidence, reverse=True)
        
        logger.debug(f"Found {len(detections)} detections above threshold {threshold}")
        return detections
    
    def predict_from_array(
        self,
        image_array: np.ndarray,
        text_queries: List[str],
        confidence_threshold: Optional[float] = None
    ) -> List[Detection]:
        """
        Convenience method for numpy array input (e.g., from OpenCV).
        
        Args:
            image_array: BGR or RGB numpy array (H, W, C).
            text_queries: List of text prompts.
            confidence_threshold: Optional confidence override.
        
        Returns:
            List of Detection objects.
        """
        # OpenCV uses BGR, convert to RGB
        if len(image_array.shape) == 3 and image_array.shape[2] == 3:
            rgb_array = image_array[:, :, ::-1]  # BGR to RGB
        else:
            rgb_array = image_array
        
        pil_image = Image.fromarray(rgb_array)
        return self.predict(pil_image, text_queries, confidence_threshold)
    
    @property
    def is_loaded(self) -> bool:
        """Check if the model is loaded."""
        return self._is_loaded
    
    def get_device_info(self) -> Dict[str, Any]:
        """Return device and model information."""
        info = {
            "device": self.device,
            "model_id": self.model_id,
            "is_loaded": self._is_loaded,
            "confidence_threshold": self.confidence_threshold
        }
        
        if self.device == "cuda":
            info["cuda_device_name"] = torch.cuda.get_device_name(0)
            info["cuda_memory_allocated"] = f"{torch.cuda.memory_allocated(0) / 1e9:.2f} GB"
        
        return info
