"""Document comparison engine."""
from PIL import Image, ImageChops, ImageEnhance
import os


class CompareEngine:
    """Handles document comparison and ELA analysis."""
    
    @staticmethod
    def generate_ela(filepath, quality=90):
        """Generate Error Level Analysis image.
        
        Args:
            filepath (str): Path to image file
            quality (int): JPEG quality for comparison
            
        Returns:
            PIL.Image or None: ELA image
        """
        try:
            original = Image.open(filepath).convert("RGB")
            buffer = os.path.join(os.getcwd(), "temp_ela.jpg")
            
            original.save(buffer, "JPEG", quality=quality)
            resaved = Image.open(buffer)
            
            ela_img = ImageChops.difference(original, resaved)
            extrema = ela_img.getextrema()
            max_diff = max([ex[1] for ex in extrema])
            scale = 255.0 / max_diff if max_diff > 0 else 1
            ela_img = ImageEnhance.Brightness(ela_img).enhance(scale)
            
            os.remove(buffer)
            return ela_img
        except Exception as e:
            print(f"ELA Error: {e}")
            return None
    
    @staticmethod
    def compare_images_pixel(img1_path, img2_path):
        """Pixel-by-pixel comparison of two images.
        
        Args:
            img1_path (str): First image path
            img2_path (str): Second image path
            
        Returns:
            dict: Comparison results
        """
        try:
            img1 = Image.open(img1_path).convert("RGB")
            img2 = Image.open(img2_path).convert("RGB")
            
            if img1.size != img2.size:
                return {
                    "identical": False,
                    "reason": "Different dimensions",
                    "size1": img1.size,
                    "size2": img2.size
                }
            
            diff = ImageChops.difference(img1, img2)
            
            if diff.getbbox() is None:
                return {"identical": True, "difference_score": 0}
            
            # Calculate difference percentage
            histogram = diff.histogram()
            total_pixels = img1.size[0] * img1.size[1]
            changed_pixels = sum(histogram[1:])  # Skip identical pixels
            difference_score = (changed_pixels / total_pixels) * 100
            
            return {
                "identical": False,
                "difference_score": round(difference_score, 2),
                "diff_image": diff
            }
        except Exception as e:
            return {"error": str(e)}
