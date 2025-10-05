"""
Improved Photo Storage Module
Handles storing and retrieving photos with better transaction error handling for production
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

class ImprovedPhotoStorage:
    """Improved photo storage class with better error handling for production"""
    
    def __init__(self):
        self.conn = None
        
    def get_connection(self):
        """Get database connection with robust error handling"""
        try:
            if not self.conn or self.conn.closed:
                self.conn = connect_to_db()
            
            # Test the connection
            if self.conn:
                cursor = self.conn.cursor()
                cursor.execute("SELECT 1")
                cursor.close()
                
            return self.conn
        except Exception as e:
            print(f"Connection error in PhotoStorage: {e}")
            try:
                self.conn = connect_to_db()
                return self.conn
            except Exception as reconnect_error:
                print(f"Reconnection failed: {reconnect_error}")
                return None
    
    def upload_photo_from_bytes(self, record_id: int, photo_data: bytes, 
                               filename: str = None, mime_type: str = None, 
                               optimize: bool = True) -> Optional[int]:
        """
        Upload photo from bytes with robust error handling for production
        """
        conn = None
        cursor = None
        
        try:
            # Validate input
            if not photo_data:
                raise ValueError("Photo data is empty")
            
            if not record_id:
                raise ValueError("Record ID is required")
            
            # Generate safe defaults
            if not filename or filename.strip() == '':
                timestamp = int(datetime.now().timestamp())
                filename = f"photo_{record_id}_{timestamp}.jpg"
            
            if not mime_type:
                if filename:
                    mime_type = mimetypes.guess_type(filename)[0]
                if not mime_type:
                    mime_type = 'image/jpeg'
            
            # Ensure mime_type is valid
            if not mime_type.startswith('image/'):
                mime_type = 'image/jpeg'
            
            # Optimize if requested
            if optimize and mime_type in ['image/jpeg', 'image/jpg', 'image/png']:
                try:
                    photo_data = self._optimize_image(photo_data, mime_type)
                except Exception as e:
                    print(f"Warning: Could not optimize image, using original: {e}")
            
            file_size = len(photo_data)
            
            # Get database connection
            conn = self.get_connection()
            if not conn:
                raise Exception("Could not connect to database")
            
            cursor = conn.cursor()
            
            # Try to insert with error handling
            try:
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
                
            except Exception as insert_error:
                print(f"Primary insert failed: {insert_error}")
                conn.rollback()
                
                # Try fallback insert with simplified approach
                try:
                    cursor.execute("""
                        INSERT INTO photos (record_id, photo_data, filename, file_size, mime_type, upload_date)
                        SELECT %s, %s, %s, %s, %s, %s
                        WHERE NOT EXISTS (
                            SELECT 1 FROM photos 
                            WHERE record_id = %s AND filename = %s
                        )
                        RETURNING id
                    """, (
                        record_id,
                        Binary(photo_data),
                        filename,
                        file_size,
                        mime_type,
                        datetime.now(),
                        record_id,
                        filename
                    ))
                    
                    result = cursor.fetchone()
                    if result:
                        photo_id = result[0]
                        conn.commit()
                        print(f"Photo uploaded with fallback method: {filename} (ID: {photo_id})")
                        return photo_id
                    else:
                        print("Photo may already exist or insert failed silently")
                        return None
                        
                except Exception as fallback_error:
                    print(f"Fallback insert also failed: {fallback_error}")
                    conn.rollback()
                    return None
            
        except Exception as e:
            print(f"Error in upload_photo_from_bytes: {e}")
            if conn:
                try:
                    conn.rollback()
                except:
                    pass
            return None
        finally:
            if cursor:
                try:
                    cursor.close()
                except:
                    pass
    
    def get_photo(self, photo_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve a photo by ID with error handling"""
        conn = None
        cursor = None
        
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
        finally:
            if cursor:
                try:
                    cursor.close()
                except:
                    pass
    
    def get_photos_for_record(self, record_id: int) -> List[Dict[str, Any]]:
        """Get all photos for a record with error handling"""
        conn = None
        cursor = None
        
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
        finally:
            if cursor:
                try:
                    cursor.close()
                except:
                    pass
    
    def delete_photo(self, photo_id: int) -> bool:
        """Delete a photo with error handling"""
        conn = None
        cursor = None
        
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
                try:
                    conn.rollback()
                except:
                    pass
            return False
        finally:
            if cursor:
                try:
                    cursor.close()
                except:
                    pass
    
    def _optimize_image(self, image_data: bytes, mime_type: str, 
                       max_width: int = 1920, max_height: int = 1080, 
                       quality: int = 85) -> bytes:
        """Optimize image for storage"""
        try:
            img = Image.open(io.BytesIO(image_data))
            
            if img.mode in ('RGBA', 'P') and mime_type == 'image/jpeg':
                img = img.convert('RGB')
            
            if img.width > max_width or img.height > max_height:
                img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
            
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


# Improved convenience functions with better error handling
def safe_upload_photo_bytes(record_id: int, photo_data: bytes, filename: str = None, mime_type: str = None, optimize: bool = True) -> Optional[int]:
    """Safely upload photo from bytes to the database"""
    storage = ImprovedPhotoStorage()
    return storage.upload_photo_from_bytes(record_id, photo_data, filename, mime_type, optimize)

def safe_get_record_photos(record_id: int) -> List[Dict[str, Any]]:
    """Safely get all photos for a record"""
    storage = ImprovedPhotoStorage()
    return storage.get_photos_for_record(record_id)

def safe_retrieve_photo(photo_id: int) -> Optional[Dict[str, Any]]:
    """Safely retrieve a single photo"""
    storage = ImprovedPhotoStorage()
    return storage.get_photo(photo_id)

def safe_delete_photo_by_id(photo_id: int) -> bool:
    """Safely delete a photo"""
    storage = ImprovedPhotoStorage()
    return storage.delete_photo(photo_id)