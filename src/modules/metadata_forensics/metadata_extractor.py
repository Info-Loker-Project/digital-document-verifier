"""Metadata extraction and analysis."""
import re
from PIL import Image
import PyPDF2


class MetadataExtractor:
    """Extract and analyze file metadata."""
    
    @staticmethod
    def extract_image_metadata(filepath):
        """Extract EXIF metadata from image.
        
        Args:
            filepath (str): Path to image file
            
        Returns:
            tuple: (metadata_string, risk_flags)
        """
        metadata_str = ""
        risk_flags = []
        
        try:
            img = Image.open(filepath)
            exif = img._getexif()
            
            if exif:
                for tag, value in exif.items():
                    if tag == 305:  # Software
                        metadata_str += f"Software: {value}\n"
                        if any(editor in str(value) for editor in ["Photoshop", "GIMP", "Paint.NET"]):
                            risk_flags.append(f"Editing Software Terdeteksi: {value}")
                    elif tag == 306:  # DateTime
                        metadata_str += f"Modified: {value}\n"
                    elif tag == 271:  # Make
                        metadata_str += f"Camera Make: {value}\n"
                    elif tag == 272:  # Model
                        metadata_str += f"Camera Model: {value}\n"
            else:
                metadata_str += "Tidak ada data EXIF ditemukan.\n"
                risk_flags.append("Data EXIF hilang (kemungkinan diedit atau dihapus)")
        except Exception as e:
            metadata_str += f"Error membaca metadata: {e}\n"
        
        return metadata_str, risk_flags
    
    @staticmethod
    def extract_pdf_metadata(filepath):
        """Extract metadata from PDF.
        
        Args:
            filepath (str): Path to PDF file
            
        Returns:
            tuple: (metadata_string, risk_flags)
        """
        metadata_str = ""
        risk_flags = []
        
        try:
            reader = PyPDF2.PdfReader(filepath)
            meta = reader.metadata
            
            if meta:
                metadata_str += f"Author: {meta.author}\n"
                metadata_str += f"Producer: {meta.producer}\n"
                metadata_str += f"Creator: {meta.creator}\n"
                metadata_str += f"Created: {meta.creation_date}\n"
                metadata_str += f"Modified: {meta.modification_date}\n"
                
                # Check for suspicious creators
                if meta.creator and any(tool in str(meta.creator) for tool in ["Adobe Acrobat", "PDFtk"]):
                    risk_flags.append(f"Alat manipulasi PDF terdeteksi: {meta.creator}")
            else:
                metadata_str += "Tidak ada metadata PDF ditemukan.\n"
        except Exception as e:
            metadata_str += f"Error membaca metadata PDF: {e}\n"
        
        return metadata_str, risk_flags
    
    @staticmethod
    def check_whatsapp_pattern(filename):
        """Check if filename matches WhatsApp pattern.
        
        Args:
            filename (str): Filename to check
            
        Returns:
            bool: True if matches WA pattern
        """
        return bool(re.match(r"^IMG-\d{8}-WA\d+", filename))
    
    @staticmethod
    def analyze_filename(filename):
        """Analyze filename for suspicious patterns.
        
        Args:
            filename (str): Filename to analyze
            
        Returns:
            list: List of observations
        """
        observations = []
        
        if MetadataExtractor.check_whatsapp_pattern(filename):
            observations.append("Kompresi WhatsApp terdeteksi (kemungkinan kehilangan kualitas asli)")
        
        if "copy" in filename.lower() or "edited" in filename.lower():
            observations.append("Nama file menunjukkan modifikasi")
        
        if re.search(r'\(\d+\)', filename):
            observations.append("Pola nama file duplikat terdeteksi")
        
        return observations
