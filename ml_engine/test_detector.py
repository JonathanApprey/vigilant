"""
Unit tests for OpenVocabularyDetector

Tests the detector with sample images to ensure:
1. Model loads correctly
2. Predictions return valid bounding boxes
3. Different text queries produce appropriate results
"""

import pytest
import numpy as np
from PIL import Image
from unittest.mock import patch, MagicMock

# Test with a synthetic image if model not available
SKIP_INTEGRATION = True  # Set to False if you want full integration tests


@pytest.fixture
def detector():
    """Create a detector instance."""
    from detector import OpenVocabularyDetector
    return OpenVocabularyDetector(device="cpu")


@pytest.fixture
def sample_image():
    """Create a simple test image."""
    # Create a 640x480 RGB image with some colored rectangles
    img = Image.new("RGB", (640, 480), color=(255, 255, 255))
    pixels = img.load()
    
    # Draw a red rectangle (simulating an object)
    for x in range(100, 200):
        for y in range(100, 200):
            pixels[x, y] = (255, 0, 0)
    
    # Draw a blue rectangle
    for x in range(300, 400):
        for y in range(200, 350):
            pixels[x, y] = (0, 0, 255)
    
    return img


class TestOpenVocabularyDetector:
    """Test suite for OpenVocabularyDetector."""
    
    def test_initialization(self, detector):
        """Test detector initializes correctly."""
        assert detector is not None
        assert detector.device in ["cpu", "cuda", "mps"]
        assert detector.confidence_threshold == 0.1
        assert not detector.is_loaded
    
    def test_device_info_before_load(self, detector):
        """Test device info is available before model load."""
        info = detector.get_device_info()
        assert "device" in info
        assert "model_id" in info
        assert info["is_loaded"] is False
    
    @pytest.mark.skipif(SKIP_INTEGRATION, reason="Skip integration tests")
    def test_model_loading(self, detector):
        """Test that model loads successfully."""
        detector.load_model()
        assert detector.is_loaded
        assert detector.model is not None
        assert detector.processor is not None
    
    @pytest.mark.skipif(SKIP_INTEGRATION, reason="Skip integration tests")
    def test_prediction_returns_valid_format(self, detector, sample_image):
        """Test prediction output format."""
        detector.load_model()
        
        detections = detector.predict(sample_image, ["object", "shape"])
        
        assert isinstance(detections, list)
        for det in detections:
            assert hasattr(det, "label")
            assert hasattr(det, "confidence")
            assert hasattr(det, "bbox")
            assert 0 <= det.confidence <= 1
            # Check bbox is normalized
            x1, y1, x2, y2 = det.bbox
            assert 0 <= x1 <= 1
            assert 0 <= y1 <= 1
            assert 0 <= x2 <= 1
            assert 0 <= y2 <= 1
            assert x1 <= x2
            assert y1 <= y2
    
    @pytest.mark.skipif(SKIP_INTEGRATION, reason="Skip integration tests")
    def test_empty_queries_returns_empty_list(self, detector, sample_image):
        """Test that empty queries return empty list."""
        detector.load_model()
        detections = detector.predict(sample_image, [])
        assert detections == []
    
    def test_predict_without_load_raises_error(self, detector, sample_image):
        """Test that prediction without loading raises RuntimeError."""
        with pytest.raises(RuntimeError, match="Model not loaded"):
            detector.predict(sample_image, ["test"])
    
    def test_numpy_array_conversion(self, detector, sample_image):
        """Test predict_from_array works correctly."""
        # Mock the predict method
        detector._is_loaded = True
        detector.predict = MagicMock(return_value=[])
        
        # Convert PIL to numpy (simulating OpenCV input)
        np_image = np.array(sample_image)
        
        # BGRformat (OpenCV style)
        bgr_image = np_image[:, :, ::-1]
        
        detector.predict_from_array(bgr_image, ["test"])
        assert detector.predict.called
    
    def test_detection_to_dict(self):
        """Test Detection dataclass serialization."""
        from detector import Detection
        
        det = Detection(
            label="test_object",
            confidence=0.95,
            bbox=(0.1, 0.2, 0.3, 0.4)
        )
        
        result = det.to_dict()
        
        assert result["label"] == "test_object"
        assert result["confidence"] == 0.95
        assert result["bbox"]["x1"] == 0.1
        assert result["bbox"]["y1"] == 0.2
        assert result["bbox"]["x2"] == 0.3
        assert result["bbox"]["y2"] == 0.4


class TestDetectorWithMockedModel:
    """Tests using mocked model for faster execution."""
    
    def test_prediction_pipeline(self):
        """Test the full prediction pipeline with mocked model."""
        with patch("detector.OwlViTProcessor") as mock_processor, \
             patch("detector.OwlViTForObjectDetection") as mock_model:
            
            # Setup mocks
            mock_proc_instance = MagicMock()
            mock_processor.from_pretrained.return_value = mock_proc_instance
            
            mock_model_instance = MagicMock()
            mock_model.from_pretrained.return_value = mock_model_instance
            
            # Mock post-processing output
            import torch
            mock_proc_instance.post_process_object_detection.return_value = [{
                "boxes": torch.tensor([[100, 100, 200, 200]]),
                "scores": torch.tensor([0.9]),
                "labels": torch.tensor([0])
            }]
            
            mock_proc_instance.return_value = {
                "input_ids": torch.tensor([[1, 2, 3]]),
                "attention_mask": torch.tensor([[1, 1, 1]]),
                "pixel_values": torch.randn(1, 3, 224, 224)
            }
            
            from detector import OpenVocabularyDetector
            detector = OpenVocabularyDetector(device="cpu")
            detector.load_model()
            
            # Create test image
            test_image = Image.new("RGB", (640, 480), color=(255, 255, 255))
            
            # Run prediction
            detections = detector.predict(test_image, ["test object"])
            
            # Verify
            assert len(detections) == 1
            assert detections[0].label == "test object"
            assert detections[0].confidence == 0.9


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
