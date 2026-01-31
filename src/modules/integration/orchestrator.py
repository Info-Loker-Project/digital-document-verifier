"""Orchestrates all forensic modules."""
from ..hash_integrity import HashCalculator, HashSegmentation
from ..document_compare import CompareEngine
from ..metadata_forensics import MetadataExtractor
from ...utils.file_utils import (
    calculate_sha256, 
    is_image_file, 
    is_pdf_file,
    get_filename
)


class ForensicOrchestrator:
    """Coordinates all forensic analysis modules."""
    
    def __init__(self, db_file="database_hash.json"):
        """Initialize orchestrator with all modules.
        
        Args:
            db_file (str): Path to hash database
        """
        self.hash_calc = HashCalculator(db_file)
        self.hash_seg = HashSegmentation()
        self.compare = CompareEngine()
        self.metadata = MetadataExtractor()
    
    def analyze_file(self, filepath):
        """Perform complete forensic analysis on file.
        
        Args:
            filepath (str): Path to file to analyze
            
        Returns:
            dict: Complete analysis results
        """
        results = {
            "filepath": filepath,
            "filename": get_filename(filepath),
            "hash": calculate_sha256(filepath),
            "db_match": None,
            "metadata": "",
            "risk_flags": [],
            "filename_analysis": [],
            "verdict": "UNKNOWN",
            "block_analysis": None  # NEW
        }
        
        # 1. Hash verification
        results["db_match"] = self.hash_calc.check_hash_in_db(results["hash"])
        
        # 2. Metadata extraction
        if is_image_file(filepath):
            meta_str, risks = self.metadata.extract_image_metadata(filepath)
            results["metadata"] = meta_str
            results["risk_flags"].extend(risks)
        elif is_pdf_file(filepath):
            meta_str, risks = self.metadata.extract_pdf_metadata(filepath)
            results["metadata"] = meta_str
            results["risk_flags"].extend(risks)
        
        # 3. Filename analysis
        results["filename_analysis"] = self.metadata.analyze_filename(results["filename"])
        
        # 4. Determine verdict
        if results["db_match"]:
            results["verdict"] = "AUTHENTIC"
        elif results["risk_flags"]:
            results["verdict"] = "MANIPULATED"
        elif self.metadata.check_whatsapp_pattern(results["filename"]):
            results["verdict"] = "COMPRESSED"
        else:
            results["verdict"] = "UNKNOWN"
        
        return results
    
    def compare_files(self, file1_path, file2_path):
        """Compare two files using block segmentation.
        
        Args:
            file1_path (str): First file path
            file2_path (str): Second file path
            
        Returns:
            dict: Comparison results with visualization data
        """
        results = {
            "file1": get_filename(file1_path),
            "file2": get_filename(file2_path),
            "hash1": calculate_sha256(file1_path),
            "hash2": calculate_sha256(file2_path),
            "identical_hash": False,
            "block_comparison": None,
            "image_comparison": None
        }
        
        # Quick hash check
        results["identical_hash"] = results["hash1"] == results["hash2"]
        
        if results["identical_hash"]:
            return results
        
        # Image-specific comparison
        if is_image_file(file1_path) and is_image_file(file2_path):
            try:
                # Grid-based block comparison
                blocks1 = self.hash_seg.calculate_image_block_hashes(file1_path, grid_size=(8, 8))
                blocks2 = self.hash_seg.calculate_image_block_hashes(file2_path, grid_size=(8, 8))
                
                if blocks1 and blocks2:
                    results["image_comparison"] = self.hash_seg.compare_image_blocks(blocks1, blocks2)
                    
                    # Generate visualization if different
                    if results["image_comparison"] and not results["image_comparison"].get("identical", True):
                        try:
                            results["visualization"] = {
                                "difference_overlay": self.hash_seg.visualize_differences(
                                    file1_path, 
                                    results["image_comparison"]["difference_map"],
                                    results["image_comparison"]["grid_size"]
                                ),
                                "heatmap": self.hash_seg.create_heatmap(
                                    file1_path,
                                    results["image_comparison"]["difference_map"],
                                    results["image_comparison"]["grid_size"]
                                )
                            }
                        except Exception as e:
                            print(f"Visualization error: {e}")
            except Exception as e:
                print(f"Image comparison error: {e}")
                results["image_comparison"] = {
                    "identical": False,
                    "reason": f"Error: {str(e)}"
                }
        
        # Generic byte-level block comparison
        try:
            blocks1 = self.hash_seg.calculate_block_hashes(file1_path)
            blocks2 = self.hash_seg.calculate_block_hashes(file2_path)
            
            if blocks1 and blocks2:
                results["block_comparison"] = self.hash_seg.compare_block_hashes(blocks1, blocks2)
        except Exception as e:
            print(f"Block comparison error: {e}")
            results["block_comparison"] = {
                "identical": False,
                "reason": f"Error: {str(e)}"
            }
        
        return results
    
    def register_file(self, filepath, description):
        """Register a baseline file to database.
        
        Args:
            filepath (str): Path to file
            description (str): File description
            
        Returns:
            dict: Registration result
        """
        # Calculate hash
        file_hash = calculate_sha256(filepath)
        if not file_hash:
            return {"success": False, "error": "Failed to calculate hash"}
        
        # Save to database
        filename = get_filename(filepath)
        success = self.hash_calc.save_hash_to_db(file_hash, filename, description)
        
        return {
            "success": success,
            "hash": file_hash,
            "filename": filename
        }
    
    def verify_baseline_password(self, password: str) -> bool:
        """Verify if the baseline password is correct.
        
        Args:
            password: Password to verify
            
        Returns:
            True if password is correct, False otherwise
        """
        return self.hash_calc.verify_password(password)
    
