"""
Photo Storage Module
Handles storing and retrieving photos directly in the database as binary data
"""

import os
import mimetypes
from datetime import datetime
from typing import Optional, List, Dict, Any
from PIL import Image
import io
import psycopg2
from psycopg2 import Binary
from db_connection import connect_to_db

class PhotoStorage:
    """Class to handle photo storage operations"""
    
    def __init__(self):
        self.conn = None
        
    def get_connection(self):
        """Get database connection with transaction error handling"""
        try:
            if not self.conn or self.conn.closed:
                self.conn = connect_to_db()
            
            # Test the connection with a simple query
            if self.conn:
                cursor = self.conn.cursor()
                cursor.execute("SELECT 1")
                cursor.close()
                
            return self.conn
        except Exception as e:
            print(f"Connection error in PhotoStorage: {e}")
            # Try to reconnect
            try:
                self.conn = connect_to_db()
                return self.conn
            except Exception as reconnect_error:
                print(f"Reconnection failed: {reconnect_error}")
                return None
    
    def upload_photo(self, record_id: int, file_path: str, optimize: bool = True) -> Optional[int]:
        """
        Upload a photo file to the database
        
        Args:
            record_id: ID of the record this photo belongs to
            file_path: Path to the photo file
            optimize: Whether to optimize the image before storage
            
        Returns:
            Photo ID if successful, None if failed
        """
        try:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"Photo file not found: {file_path}")
            
            # Get file info
            filename = os.path.basename(file_path)
            mime_type, _ = mimetypes.guess_type(file_path)
            
            if not mime_type or not mime_type.startswith('image/'):
                raise ValueError("File is not a valid image")
            
            # Read and optionally optimize the image
            with open(file_path, 'rb') as f:
                if optimize and mime_type in ['image/jpeg', 'image/jpg', 'image/png']:
                    # Optimize image for storage
                    photo_data = self._optimize_image(f.read(), mime_type)
                else:
                    photo_data = f.read()
            
            file_size = len(photo_data)
            
            # Store in database
            conn = self.get_connection()
            if not conn:
                raise Exception("Could not connect to database")
            
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO photos (record_id, photo_data, filename, file_size, mime_type, upload_date)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                record_id,
                Binary(photo_data),
                filename,
                file_size,
                mime_type,
                datetime.now()
            ))
            
            photo_id = cursor.fetchone()[0]
            conn.commit()
            
            print(f"Photo uploaded successfully: {filename} (ID: {photo_id}, Size: {file_size} bytes)")
            return photo_id
            
        except Exception as e:
            print(f"Error uploading photo: {e}")
            if conn:
                conn.rollback()
            return None
    
    def upload_photo_from_bytes(self, record_id: int, photo_data: bytes, 
                               filename: str = None, mime_type: str = None, 
                               optimize: bool = True) -> Optional[int]:
        """
        Upload a photo from byte data
        
        Args:
            record_id: ID of the record this photo belongs to
            photo_data: Binary photo data
            filename: Original filename (auto-generated if not provided)
            mime_type: MIME type (auto-detected if not provided)
            optimize: Whether to optimize the image before storage
            
        Returns:
            Photo ID if successful, None if failed
        """
        try:
            # Validate photo_data
            if not photo_data:
                raise ValueError("Photo data is empty")
            
            # Generate filename if not provided
            if not filename or filename.strip() == '':
                timestamp = int(datetime.now().timestamp())
                filename = f"photo_{record_id}_{timestamp}.jpg"
            
            # Detect mime_type if not provided
            if not mime_type:
                if filename:
                    mime_type = mimetypes.guess_type(filename)[0]
                if not mime_type:
                    mime_type = 'image/jpeg'  # Default assumption
            
            # Ensure mime_type is valid
            if not mime_type.startswith('image/'):
                mime_type = 'image/jpeg'  # Force to jpeg if invalid
            
            # Optimize if requested
            if optimize and mime_type in ['image/jpeg', 'image/jpg', 'image/png']:
                try:
                    photo_data = self._optimize_image(photo_data, mime_type)
                except Exception as e:
                    print(f"Warning: Could not optimize image, using original: {e}")
            
            file_size = len(photo_data)
            
            # Store in database
            conn = self.get_connection()
            if not conn:
                raise Exception("Could not connect to database")
            
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO photos (record_id, photo_data, filename, file_size, mime_type, upload_date)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                record_id,
                Binary(photo_data),
                filename,
                file_size,
                mime_type,
                datetime.now()
            ))
            
            photo_id = cursor.fetchone()[0]
            conn.commit()
            
            print(f"Photo uploaded successfully: {filename} (ID: {photo_id}, Size: {file_size} bytes)")
            return photo_id
            
        except Exception as e:
            print(f"Error uploading photo: {e}")
            if conn:
                conn.rollback()
            return None
    
    def get_photo(self, photo_id: int) -> Optional[Dict[str, Any]]:
        """
        Retrieve a photo by ID
        
        Args:
            photo_id: ID of the photo to retrieve
            
        Returns:
            Dictionary with photo info and data, None if not found
        """
        try:
            conn = self.get_connection()
            if not conn:
                return None
            
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, record_id, photo_data, filename, file_size, mime_type, upload_date
                FROM photos 
                WHERE id = %s
            """, (photo_id,))
            
            result = cursor.fetchone()
            if not result:
                return None
            
            return {
                'id': result[0],
                'record_id': result[1],
                'photo_data': bytes(result[2]) if result[2] else None,
                'filename': result[3],
                'file_size': result[4],
                'mime_type': result[5],
                'upload_date': result[6]
            }
            
        except Exception as e:
            print(f"Error retrieving photo: {e}")
            return None
    
    def get_photos_for_record(self, record_id: int) -> List[Dict[str, Any]]:
        """
        Get all photos for a specific record
        
        Args:
            record_id: ID of the record
            
        Returns:
            List of photo dictionaries
        """
        try:
            conn = self.get_connection()
            if not conn:
                return []
            
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, record_id, filename, file_size, mime_type, upload_date
                FROM photos 
                WHERE record_id = %s
                ORDER BY upload_date DESC
            """, (record_id,))
            
            photos = []
            for row in cursor.fetchall():
                photos.append({
                    'id': row[0],
                    'record_id': row[1],
                    'filename': row[2],
                    'file_size': row[3],
                    'mime_type': row[4],
                    'upload_date': row[5]
                })
            
            return photos
            
        except Exception as e:
            print(f"Error retrieving photos for record: {e}")
            return []
    
    def delete_photo(self, photo_id: int) -> bool:
        """
        Delete a photo by ID
        
        Args:
            photo_id: ID of the photo to delete
            
        Returns:
            True if successful, False if failed
        """
        try:
            conn = self.get_connection()
            if not conn:
                return False
            
            cursor = conn.cursor()
            cursor.execute("DELETE FROM photos WHERE id = %s", (photo_id,))
            
            if cursor.rowcount > 0:
                conn.commit()
                print(f"Photo {photo_id} deleted successfully")
                return True
            else:
                print(f"Photo {photo_id} not found")
                return False
                
        except Exception as e:
            print(f"Error deleting photo: {e}")
            if conn:
                conn.rollback()
            return False
    
    def save_photo_to_file(self, photo_id: int, output_path: str) -> bool:
        """
        Save a photo from database to file
        
        Args:
            photo_id: ID of the photo
            output_path: Path where to save the file
            
        Returns:
            True if successful, False if failed
        """
        try:
            photo = self.get_photo(photo_id)
            if not photo or not photo['photo_data']:
                return False
            
            with open(output_path, 'wb') as f:
                f.write(photo['photo_data'])
            
            print(f"Photo saved to: {output_path}")
            return True
            
        except Exception as e:
            print(f"Error saving photo to file: {e}")
            return False
    
    def get_photo_stats(self) -> Dict[str, Any]:
        """
        Get statistics about photo storage
        
        Returns:
            Dictionary with storage statistics
        """
        try:
            conn = self.get_connection()
            if not conn:
                return {}
            
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_photos,
                    SUM(file_size) as total_size,
                    AVG(file_size) as avg_size,
                    MIN(upload_date) as first_upload,
                    MAX(upload_date) as last_upload
                FROM photos
                WHERE photo_data IS NOT NULL
            """)
            
            result = cursor.fetchone()
            if result:
                return {
                    'total_photos': result[0] or 0,
                    'total_size_bytes': result[1] or 0,
                    'total_size_mb': round((result[1] or 0) / 1024 / 1024, 2),
                    'average_size_bytes': int(result[2] or 0),
                    'first_upload': result[3],
                    'last_upload': result[4]
                }
            
            return {}
            
        except Exception as e:
            print(f"Error getting photo stats: {e}")
            return {}
    
    def _optimize_image(self, image_data: bytes, mime_type: str, 
                       max_width: int = 1920, max_height: int = 1080, 
                       quality: int = 85) -> bytes:
        """
        Optimize image for storage
        
        Args:
            image_data: Original image bytes
            mime_type: MIME type of the image
            max_width: Maximum width in pixels
            max_height: Maximum height in pixels
            quality: JPEG quality (1-100)
            
        Returns:
            Optimized image bytes
        """
        try:
            # Load image
            img = Image.open(io.BytesIO(image_data))
            
            # Convert to RGB if necessary (for JPEG)
            if img.mode in ('RGBA', 'P') and mime_type == 'image/jpeg':
                img = img.convert('RGB')
            
            # Resize if too large
            if img.width > max_width or img.height > max_height:
                img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
            
            # Save optimized image
            output = io.BytesIO()
            format_map = {
                'image/jpeg': 'JPEG',
                'image/jpg': 'JPEG',
                'image/png': 'PNG',
                'image/webp': 'WEBP'
            }
            
            img_format = format_map.get(mime_type, 'JPEG')
            
            if img_format == 'JPEG':
                img.save(output, format=img_format, quality=quality, optimize=True)
            else:
                img.save(output, format=img_format, optimize=True)
            
            return output.getvalue()
            
        except Exception as e:
            print(f"Warning: Could not optimize image, using original: {e}")
            return image_data

# Convenience functions for easy usage
def upload_photo_file(record_id: int, file_path: str, optimize: bool = True) -> Optional[int]:
    """Upload a photo file to the database"""
    storage = PhotoStorage()
    return storage.upload_photo(record_id, file_path, optimize)

def upload_photo_bytes(record_id: int, photo_data: bytes, filename: str = None, mime_type: str = None, optimize: bool = True) -> Optional[int]:
    """Upload photo from bytes to the database"""
    storage = PhotoStorage()
    return storage.upload_photo_from_bytes(record_id, photo_data, filename, mime_type, optimize)

def get_record_photos(record_id: int) -> List[Dict[str, Any]]:
    """Get all photos for a record"""
    storage = PhotoStorage()
    return storage.get_photos_for_record(record_id)

def retrieve_photo(photo_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve a single photo"""
    storage = PhotoStorage()
    return storage.get_photo(photo_id)

def delete_photo_by_id(photo_id: int) -> bool:
    """Delete a photo"""
    storage = PhotoStorage()
    return storage.delete_photo(photo_id)

def safe_photo_insert(record_id: int, photo_data: bytes, filename: str = None, mime_type: str = None) -> Optional[int]:
    """
    Safely insert photo data with automatic fallbacks for missing metadata
    This function handles cases where filename or other metadata might be None
    """
    try:
        from db_connection import connect_to_db
        from psycopg2 import Binary
        from datetime import datetime
        import mimetypes
        
        # Validate inputs
        if not record_id or not photo_data:
            return None
        
        # Auto-generate filename if missing
        if not filename or filename.strip() == '':
            timestamp = int(datetime.now().timestamp())
            filename = f"photo_{record_id}_{timestamp}.jpg"
        
        # Auto-detect mime_type if missing
        if not mime_type:
            mime_type = mimetypes.guess_type(filename)[0]
            if not mime_type:
                mime_type = 'image/jpeg'
        
        # Ensure mime_type is valid
        if not mime_type.startswith('image/'):
            mime_type = 'image/jpeg'
        
        file_size = len(photo_data)
        
        # Insert into database
        conn = connect_to_db()
        if not conn:
            return None
        
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO photos (record_id, photo_data, filename, file_size, mime_type, upload_date)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (
            record_id,
            Binary(photo_data),
            filename,
            file_size,
            mime_type,
            datetime.now()
        ))
        
        photo_id = cursor.fetchone()[0]
        conn.commit()
        
        print(f"Photo safely inserted: {filename} (ID: {photo_id})")
        return photo_id
        
    except Exception as e:
        print(f"Error in safe_photo_insert: {e}")
        if 'conn' in locals() and conn:
            conn.rollback()
        return None