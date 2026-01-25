"""File utility functions for document operations."""
import hashlib
import os


def calculate_sha256(filepath):
    """Calculate SHA-256 hash of a file.
    
    Args:
        filepath (str): Path to the file
        
    Returns:
        str: Hexadecimal hash string
    """
    sha256_hash = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except Exception as e:
        print(f"Error calculating hash: {e}")
        return None


def get_file_extension(filepath):
    """Get lowercase file extension.
    
    Args:
        filepath (str): Path to the file
        
    Returns:
        str: Lowercase extension (e.g., '.jpg', '.pdf')
    """
    return os.path.splitext(filepath)[1].lower()


def get_filename(filepath):
    """Get filename from full path.
    
    Args:
        filepath (str): Full file path
        
    Returns:
        str: Filename only
    """
    return os.path.basename(filepath)


def is_image_file(filepath):
    """Check if file is an image.
    
    Args:
        filepath (str): Path to the file
        
    Returns:
        bool: True if image file
    """
    return get_file_extension(filepath) in ['.jpg', '.jpeg', '.png', '.bmp', '.gif']


def is_pdf_file(filepath):
    """Check if file is a PDF.
    
    Args:
        filepath (str): Path to the file
        
    Returns:
        bool: True if PDF file
    """
    return get_file_extension(filepath) == '.pdf'
