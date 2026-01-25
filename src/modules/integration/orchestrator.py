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
            "verdict": "UNKNOWN"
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
    
    def register_file(self, filepath, description, password):
        """Register a baseline file to database.
        
        Args:
            filepath (str): Path to file
            description (str): File description
            password (str): Baseline password
            
        Returns:
            dict: Registration result
        """
        # Verify password
        if not self.hash_calc.verify_password(password):
            return {"success": False, "error": "Invalid password"}
        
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
