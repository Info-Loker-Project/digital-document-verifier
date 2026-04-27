"""Orchestrates all forensic modules."""
import os
import hashlib
import shutil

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

    def _resolve_baseline_path(self, baseline_path):
        """Resolve baseline path from database entry to absolute path."""
        if not baseline_path:
            return None
        normalized = os.path.normpath(baseline_path)
        if os.path.isabs(normalized):
            return normalized
        return os.path.abspath(normalized)

    @staticmethod
    def _build_hash_profile(filepath, sha256_hash=None):
        """Build multi-hash profile for storage/reporting."""
        with open(filepath, "rb") as f:
            file_bytes = f.read()

        return {
            "md5": hashlib.md5(file_bytes).hexdigest(),
            "sha1": hashlib.sha1(file_bytes).hexdigest(),
            "sha256": sha256_hash or hashlib.sha256(file_bytes).hexdigest(),
            "sha512": hashlib.sha512(file_bytes).hexdigest(),
        }

    @staticmethod
    def _create_pdf_label_copy(source_path, target_path, label_text="DOKUMEN ASLI"):
        """Create a PDF copy with an embedded visible label on each page."""
        try:
            import fitz  # type: ignore[import-not-found]
        except Exception as exc:
            raise RuntimeError(f"PyMuPDF tidak tersedia untuk menambahkan label PDF: {exc}") from exc

        doc = fitz.open(source_path)
        try:
            for page in doc:
                page_rect = page.rect
                label_rect = fitz.Rect(36, 24, max(72, page_rect.width - 36), 56)
                page.draw_rect(label_rect, color=(0.13, 0.52, 0.27), fill=(0.13, 0.52, 0.27), overlay=True)
                page.insert_textbox(
                    label_rect,
                    label_text,
                    fontname="helv",
                    fontsize=14,
                    color=(1, 1, 1),
                    align=fitz.TEXT_ALIGN_CENTER,
                )

            doc.save(target_path, deflate=True, garbage=4)
        finally:
            doc.close()

    def _store_baseline_copy(self, filepath, file_hash):
        """Copy baseline file to local storage and return original and display paths."""
        baseline_dir = "baseline_files"
        os.makedirs(baseline_dir, exist_ok=True)

        filename = get_filename(filepath)
        safe_name = filename.replace("\\", "_").replace("/", "_")
        baseline_filename = f"{safe_name}"
        baseline_path = os.path.join(baseline_dir, baseline_filename)

        if is_pdf_file(filepath):
            original_dir = os.path.join(baseline_dir, "originals")
            os.makedirs(original_dir, exist_ok=True)
            original_baseline_path = os.path.join(original_dir, baseline_filename)
            shutil.copy2(filepath, original_baseline_path)
            self._create_pdf_label_copy(original_baseline_path, baseline_path)
            return original_baseline_path, baseline_path

        shutil.copy2(filepath, baseline_path)
        return baseline_path, baseline_path

    def _recover_missing_baseline_if_possible(self, filepath, file_hash, db_match):
        """Recover missing baseline file if uploaded file is an exact DB match."""
        if not db_match:
            return

        existing_baseline = self._resolve_baseline_path(db_match.get("baseline_path"))
        existing_original = self._resolve_baseline_path(
            db_match.get("original_baseline_path") or db_match.get("source_baseline_path")
        )
        if existing_baseline and os.path.exists(existing_baseline) and existing_original and os.path.exists(existing_original):
            return

        try:
            original_baseline_path, baseline_path = self._store_baseline_copy(filepath, file_hash)
            hashes = self._build_hash_profile(filepath, sha256_hash=file_hash)
            self.hash_calc.save_hash_to_db(
                file_hash,
                db_match.get("filename", get_filename(filepath)),
                db_match.get("description", "Recovered baseline"),
                baseline_path=baseline_path,
                original_baseline_path=original_baseline_path,
                hashes=hashes,
            )
        except Exception as e:
            print(f"Baseline recovery failed: {e}")

    def _analyze_pdf_content_against_baseline(self, filepath):
        """Compare uploaded PDF content against the best registered PDF baseline."""
        registered = self.hash_calc.get_all_registered_files()
        if not registered:
            return {
                "error": "Tidak ada dokumen PDF baseline yang terdaftar"
            }

        candidate_profile = self.hash_seg.extract_pdf_content_hashes(filepath)
        if candidate_profile.get("error"):
            return {
                "error": candidate_profile["error"]
            }

        best_result = None

        for entry in registered:
            baseline_name = (entry.get("filename") or "").lower()
            if not baseline_name.endswith(".pdf"):
                continue

            baseline_original_path = self._resolve_baseline_path(
                entry.get("original_baseline_path") or entry.get("source_baseline_path") or entry.get("baseline_path")
            )
            if not baseline_original_path or not os.path.exists(baseline_original_path):
                continue

            baseline_profile = self.hash_seg.extract_pdf_content_hashes(baseline_original_path)
            comparison = self.hash_seg.compare_pdf_content_hashes(baseline_profile, candidate_profile)
            if comparison.get("error"):
                continue

            comparison["baseline_filename"] = entry.get("filename")
            comparison["baseline_description"] = entry.get("description")
            comparison["baseline_path"] = self._resolve_baseline_path(entry.get("baseline_path")) or baseline_original_path
            comparison["baseline_original_path"] = baseline_original_path

            if best_result is None:
                best_result = comparison
                continue

            if comparison.get("authenticity_percentage", 0.0) > best_result.get("authenticity_percentage", 0.0):
                best_result = comparison

        if best_result is None:
            return {
                "error": "Tidak ditemukan berkas PDF baseline yang valid untuk dibandingkan"
            }

        return best_result
    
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
            "content_analysis": None,
            "metadata": "",
            "risk_flags": [],
            "filename_analysis": [],
            "verdict": "UNKNOWN",
            "block_analysis": None  # NEW
        }
        
        # 1. Hash verification
        results["db_match"] = self.hash_calc.check_hash_in_db(results["hash"])

        # 1b. PDF content-based verification against stored baseline files
        if is_pdf_file(filepath):
            self._recover_missing_baseline_if_possible(filepath, results["hash"], results["db_match"])
            results["content_analysis"] = self._analyze_pdf_content_against_baseline(filepath)
        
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
        if results.get("content_analysis") and not results["content_analysis"].get("error"):
            manipulation = float(results["content_analysis"].get("manipulation_percentage", 100.0))
            if manipulation <= 0.0:
                results["verdict"] = "AUTHENTIC"
            else:
                results["verdict"] = "MANIPULATED"
        elif results["db_match"]:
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
            "image_comparison": None,
            "pdf_content_comparison": None,
        }
        
        # Quick hash check
        results["identical_hash"] = results["hash1"] == results["hash2"]

        # For PDFs, keep running content-based analysis even if file hash is identical
        # so UI can always display authenticity/manipulation percentage.
        if results["identical_hash"] and not (is_pdf_file(file1_path) and is_pdf_file(file2_path)):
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

        # PDF content-based comparison
        if is_pdf_file(file1_path) and is_pdf_file(file2_path):
            try:
                profile1 = self.hash_seg.extract_pdf_content_hashes(file1_path)
                profile2 = self.hash_seg.extract_pdf_content_hashes(file2_path)
                results["pdf_content_comparison"] = self.hash_seg.compare_pdf_content_hashes(profile1, profile2)
            except Exception as e:
                print(f"PDF content comparison error: {e}")
                results["pdf_content_comparison"] = {
                    "identical": False,
                    "error": f"Error: {str(e)}"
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
            return {"success": False, "error": "Gagal menghitung hash"}
        
        filename = get_filename(filepath)

        try:
            original_baseline_path, baseline_path = self._store_baseline_copy(filepath, file_hash)
        except Exception as e:
            return {"success": False, "error": f"Gagal menyimpan berkas baseline: {e}"}

        try:
            all_hashes = self._build_hash_profile(filepath, sha256_hash=file_hash)
        except Exception as e:
            return {"success": False, "error": f"Gagal membaca file untuk profil hash: {e}"}

        # Save to database
        success = self.hash_calc.save_hash_to_db(
            file_hash,
            filename,
            description,
            baseline_path=baseline_path,
            original_baseline_path=original_baseline_path,
            hashes=all_hashes,
        )
        
        return {
            "success": success,
            "hash": file_hash,
            "filename": filename,
            "baseline_path": baseline_path,
            "original_baseline_path": original_baseline_path,
        }
    
    def verify_baseline_password(self, password: str) -> bool:
        """Verify if the baseline password is correct.
        
        Args:
            password: Password to verify
            
        Returns:
            True if password is correct, False otherwise
        """
        return self.hash_calc.verify_password(password)
    
