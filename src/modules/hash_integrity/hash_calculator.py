"""Hash calculation and verification module."""
import json
import os
import hashlib
from datetime import datetime


class HashCalculator:
    """Handles hash calculation and database operations."""
    
    def __init__(self, db_file="database_hash.json"):
        """Initialize hash calculator.
        
        Args:
            db_file (str): Path to JSON database file
        """
        self.db_file = db_file
        self.ensure_database_exists()
    
    def _get_default_db_structure(self):
        """Get default database structure.
        
        Returns:
            dict: Default database structure
        """
        default_password = "military123"
        return {
            "baseline_password": hashlib.sha256(default_password.encode()).hexdigest(),
            "files": {}
        }
    
    def ensure_database_exists(self):
        """Create database file if it doesn't exist or is invalid."""
        needs_init = False
        
        # Check if file doesn't exist
        if not os.path.exists(self.db_file):
            needs_init = True
        else:
            # Check if file is empty or invalid JSON
            try:
                with open(self.db_file, 'r') as f:
                    content = f.read().strip()
                    if not content:
                        needs_init = True
                    else:
                        # Validate JSON structure
                        data = json.loads(content)
                        if "baseline_password" not in data or "files" not in data:
                            needs_init = True
            except (json.JSONDecodeError, Exception):
                needs_init = True
        
        # Initialize database if needed
        if needs_init:
            with open(self.db_file, 'w') as f:
                json.dump(self._get_default_db_structure(), f, indent=4)
            print(f"Database initialized: {self.db_file}")
    
    def _load_db(self):
        """Load database safely.
        
        Returns:
            dict: Database contents
        """
        try:
            with open(self.db_file, 'r') as f:
                content = f.read().strip()
                if not content:
                    # File is empty, reinitialize
                    self.ensure_database_exists()
                    with open(self.db_file, 'r') as f2:
                        return json.load(f2)
                return json.loads(content)
        except (json.JSONDecodeError, Exception) as e:
            print(f"DB Load Error: {e}, reinitializing...")
            self.ensure_database_exists()
            with open(self.db_file, 'r') as f:
                return json.load(f)

    def get_all_registered_files(self):
        """Get all registered baseline entries.

        Returns:
            list: List of dict entries with hash and metadata
        """
        try:
            data = self._load_db()
            files = data.get("files", {})
            return [
                {
                    "file_hash": file_hash,
                    **(meta if isinstance(meta, dict) else {})
                }
                for file_hash, meta in files.items()
            ]
        except Exception as e:
            print(f"DB List Error: {e}")
            return []
    
    def save_hash_to_db(self, file_hash, filename, description, baseline_path=None, original_baseline_path=None, hashes=None):
        """Save file hash to database.
        
        Args:
            file_hash (str): SHA-256 hash
            filename (str): Original filename
            description (str): File description
            baseline_path (str, optional): Stored baseline file path
            original_baseline_path (str, optional): Original PDF path used for analysis
            hashes (dict, optional): Additional hash algorithms
            
        Returns:
            bool: True if successful
        """
        try:
            data = self._load_db()

            entry = {
                "filename": filename,
                "description": description,
                "registered_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            if hashes:
                entry["hashes"] = hashes
            if baseline_path:
                entry["baseline_path"] = baseline_path
            if original_baseline_path:
                entry["original_baseline_path"] = original_baseline_path

            # Merge with existing entry to preserve additional fields.
            if file_hash in data["files"] and isinstance(data["files"][file_hash], dict):
                data["files"][file_hash].update(entry)
            else:
                data["files"][file_hash] = entry
            
            with open(self.db_file, 'w') as f:
                json.dump(data, f, indent=4)
            
            return True
        except Exception as e:
            print(f"DB Save Error: {e}")
            return False
    
    def check_hash_in_db(self, file_hash):
        """Check if hash exists in database.
        
        Args:
            file_hash (str): SHA-256 hash to check
            
        Returns:
            dict or None: File information if found
        """
        try:
            data = self._load_db()
            return data["files"].get(file_hash)
        except Exception as e:
            print(f"DB Check Error: {e}")
            return None
    
    def verify_password(self, password):
        """Verify baseline password.
        
        Args:
            password (str): Password to verify
            
        Returns:
            bool: True if password is correct
        """
        try:
            data = self._load_db()
            input_hash = hashlib.sha256(password.encode()).hexdigest()
            return input_hash == data.get("baseline_password", "")
        except Exception as e:
            print(f"Password Verify Error: {e}")
            return False
