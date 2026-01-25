"""Block-based hash segmentation for large files."""
import hashlib
from PIL import Image, ImageDraw, ImageFont
import io


class HashSegmentation:
    """Segment files into blocks for detailed analysis."""
    
    @staticmethod
    def calculate_block_hashes(filepath, block_size=4096):
        """Calculate hash for each block of file.
        
        Args:
            filepath (str): Path to file
            block_size (int): Size of each block in bytes
            
        Returns:
            list: List of (block_number, hash) tuples
        """
        block_hashes = []
        block_num = 0
        
        try:
            with open(filepath, "rb") as f:
                while True:
                    block = f.read(block_size)
                    if not block:
                        break
                    
                    block_hash = hashlib.sha256(block).hexdigest()
                    block_hashes.append((block_num, block_hash))
                    block_num += 1
            
            return block_hashes
        except Exception as e:
            print(f"Error in block hashing: {e}")
            return []
    
    @staticmethod
    def calculate_image_block_hashes(filepath, grid_size=(8, 8)):
        """Calculate hash for image divided into grid blocks.
        
        Args:
            filepath (str): Path to image file
            grid_size (tuple): (rows, cols) for grid division
            
        Returns:
            dict: Contains block_hashes, dimensions, and metadata
        """
        try:
            img = Image.open(filepath).convert("RGB")
            width, height = img.size
            rows, cols = grid_size
            
            block_width = width // cols
            block_height = height // rows
            
            block_hashes = []
            
            for row in range(rows):
                for col in range(cols):
                    # Calculate block boundaries
                    left = col * block_width
                    top = row * block_height
                    right = left + block_width if col < cols - 1 else width
                    bottom = top + block_height if row < rows - 1 else height
                    
                    # Extract block
                    block = img.crop((left, top, right, bottom))
                    
                    # Convert to bytes and hash
                    buffer = io.BytesIO()
                    block.save(buffer, format='PNG')
                    block_bytes = buffer.getvalue()
                    block_hash = hashlib.sha256(block_bytes).hexdigest()
                    
                    block_hashes.append({
                        'position': (row, col),
                        'bounds': (left, top, right, bottom),
                        'hash': block_hash,
                        'size': (right - left, bottom - top)
                    })
            
            return {
                'block_hashes': block_hashes,
                'grid_size': grid_size,
                'image_size': (width, height),
                'block_dimensions': (block_width, block_height)
            }
        except Exception as e:
            print(f"Error in image block hashing: {e}")
            return None
    
    @staticmethod
    def compare_block_hashes(blocks1, blocks2):
        """Compare two sets of block hashes.
        
        Args:
            blocks1 (list): First set of block hashes
            blocks2 (list): Second set of block hashes
            
        Returns:
            dict: Comparison results with differences
        """
        if len(blocks1) != len(blocks2):
            return {
                "identical": False,
                "reason": "Different file sizes",
                "block_count_diff": abs(len(blocks1) - len(blocks2))
            }
        
        differences = []
        for (num1, hash1), (num2, hash2) in zip(blocks1, blocks2):
            if hash1 != hash2:
                differences.append({
                    "block": num1,
                    "hash1": hash1,
                    "hash2": hash2
                })
        
        return {
            "identical": len(differences) == 0,
            "total_blocks": len(blocks1),
            "different_blocks": len(differences),
            "differences": differences,
            "similarity_percentage": ((len(blocks1) - len(differences)) / len(blocks1) * 100) if len(blocks1) > 0 else 0
        }
    
    @staticmethod
    def compare_image_blocks(image_blocks1, image_blocks2):
        """Compare two sets of image block hashes.
        
        Args:
            image_blocks1 (dict): First image block data
            image_blocks2 (dict): Second image block data
            
        Returns:
            dict: Detailed comparison with difference map
        """
        if not image_blocks1 or not image_blocks2:
            return {"error": "Invalid block data"}
        
        if image_blocks1['grid_size'] != image_blocks2['grid_size']:
            return {
                "identical": False,
                "reason": "Different grid sizes",
                "grid1": image_blocks1['grid_size'],
                "grid2": image_blocks2['grid_size']
            }
        
        blocks1 = image_blocks1['block_hashes']
        blocks2 = image_blocks2['block_hashes']
        
        if len(blocks1) != len(blocks2):
            return {
                "identical": False,
                "reason": "Different block counts"
            }
        
        differences = []
        difference_map = []
        
        for b1, b2 in zip(blocks1, blocks2):
            is_different = b1['hash'] != b2['hash']
            
            if is_different:
                differences.append({
                    'position': b1['position'],
                    'bounds': b1['bounds'],
                    'hash1': b1['hash'],
                    'hash2': b2['hash']
                })
            
            difference_map.append({
                'position': b1['position'],
                'bounds': b1['bounds'],
                'is_different': is_different
            })
        
        total_blocks = len(blocks1)
        different_count = len(differences)
        
        return {
            "identical": different_count == 0,
            "total_blocks": total_blocks,
            "different_blocks": different_count,
            "similarity_percentage": ((total_blocks - different_count) / total_blocks * 100) if total_blocks > 0 else 0,
            "differences": differences,
            "difference_map": difference_map,
            "grid_size": image_blocks1['grid_size'],
            "image_size": image_blocks1['image_size']
        }
    
    @staticmethod
    def visualize_differences(filepath, difference_map, grid_size):
        """Create visualization of different blocks.
        
        Args:
            filepath (str): Path to original image
            difference_map (list): List of block difference data
            grid_size (tuple): Grid dimensions
            
        Returns:
            PIL.Image: Image with highlighted different regions
        """
        try:
            img = Image.open(filepath).convert("RGB")
            overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)
            
            for block in difference_map:
                if block['is_different']:
                    bounds = block['bounds']
                    # Draw red semi-transparent rectangle
                    draw.rectangle(bounds, outline='red', width=3)
                    draw.rectangle(bounds, fill=(255, 0, 0, 80))
            
            # Composite overlay onto original image
            img_rgba = img.convert('RGBA')
            result = Image.alpha_composite(img_rgba, overlay)
            
            return result.convert('RGB')
        except Exception as e:
            print(f"Error visualizing differences: {e}")
            return None
    
    @staticmethod
    def create_heatmap(filepath, difference_map, grid_size):
        """Create heatmap showing modified regions.
        
        Args:
            filepath (str): Path to original image
            difference_map (list): List of block difference data
            grid_size (tuple): Grid dimensions
            
        Returns:
            PIL.Image: Heatmap visualization
        """
        try:
            img = Image.open(filepath).convert("RGB")
            width, height = img.size
            
            # Create heatmap overlay
            heatmap = Image.new('RGBA', (width, height), (0, 255, 0, 100))
            draw = ImageDraw.Draw(heatmap)
            
            for block in difference_map:
                bounds = block['bounds']
                if block['is_different']:
                    # Red for different blocks
                    draw.rectangle(bounds, fill=(255, 0, 0, 180))
                else:
                    # Green for identical blocks
                    draw.rectangle(bounds, fill=(0, 255, 0, 100))
                
                # Draw grid lines
                draw.rectangle(bounds, outline=(255, 255, 255, 255), width=1)
            
            # Composite
            img_rgba = img.convert('RGBA')
            result = Image.alpha_composite(img_rgba, heatmap)
            
            return result.convert('RGB')
        except Exception as e:
            print(f"Error creating heatmap: {e}")
            return None
