"""Block-based hash segmentation for large files."""
import hashlib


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
            "differences": differences
        }
