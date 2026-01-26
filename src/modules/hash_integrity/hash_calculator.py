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
    
    def ensure_database_exists(self):
        """Create database file if it doesn't exist."""
        if not os.path.exists(self.db_file):
            default_password = "military123"
            with open(self.db_file, 'w') as f:
                json.dump({
                    "baseline_password": hashlib.sha256(default_password.encode()).hexdigest(),
                    "files": {}
                }, f, indent=4)
    
    def save_hash_to_db(self, file_hash, filename, description):
        """Save file hash to database.
        
        Args:
            file_hash (str): SHA-256 hash
            filename (str): Original filename
            description (str): File description
            
        Returns:
            bool: True if successful
        """
        try:
            with open(self.db_file, 'r') as f:
                data = json.load(f)
            
            data["files"][file_hash] = {
                "filename": filename,
                "description": description,
                "registered_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            with open(self.db_file, 'w') as f:
                json.dump(data, f, indent=4)
            
            return True
        except Exception as e:
            print(f"DB Error: {e}")
            return False
    
    def check_hash_in_db(self, file_hash):
        """Check if hash exists in database.
        
        Args:
            file_hash (str): SHA-256 hash to check
            
        Returns:
            dict or None: File information if found
        """
        try:
            with open(self.db_file, 'r') as f:
                data = json.load(f)
            return data["files"].get(file_hash)
        except:
            return None
    
    def verify_password(self, password):
        """Verify baseline password.
        
        Args:
            password (str): Password to verify
            
        Returns:
            bool: True if password is correct
        """
        try:
            with open(self.db_file, 'r') as f:
                data = json.load(f)
            
            input_hash = hashlib.sha256(password.encode()).hexdigest()
            return input_hash == data["baseline_password"]
        except:
            return False
