from datetime import datetime
from PyQt5.QtCore import QTimer, Qt, pyqtSignal
from PyQt5.QtWidgets import QMessageBox, QScrollBar
import json
import select
import psycopg2
import psycopg2.extensions
import traceback

class ChatHelper:
    """
    Helper class to manage chat functionality including:
    - Real-time messaging
    - Message notifications
    - Visual feedback in stato_lavorazioni
    - Chat history management
    """
    
    def __init__(self, parent):
        """Initialize the chat helper with parent widget reference"""
        self.parent = parent
        self.current_record_id = None
        self.last_message_timestamp = None
        
        # Create a dedicated connection for LISTEN/NOTIFY
        try:
            self.notify_conn = psycopg2.connect(
                dbname=self.parent.conn.info.dbname,
                user=self.parent.conn.info.user,
                password=self.parent.conn.info.password,
                host=self.parent.conn.info.host,
                port=self.parent.conn.info.port
            )
            self.notify_conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT)
            
            # Start listening for notifications
            with self.notify_conn.cursor() as cursor:
                cursor.execute("LISTEN new_message")
                print("Successfully started listening for chat notifications")
                
            # Set up notification checking timer
            self.notification_timer = QTimer()
            self.notification_timer.timeout.connect(self.check_notifications)
            self.notification_timer.start(100)  # Check every 100ms
            
        except Exception as e:
            print(f"Error setting up chat notifications: {e}")
            traceback.print_exc()
            
        # Keep track of pulsing records
        self.pulsing_records = set()
        
    def check_notifications(self):
        """Check for new message notifications"""
        try:
            # Check if connection is still alive
            if not self.notify_conn or self.notify_conn.closed:
                print("Notification connection lost, attempting to reconnect...")
                self.reconnect_notify()
                return
                
            # Check for notifications with a very short timeout
            if select.select([self.notify_conn], [], [], 0)[0]:
                self.notify_conn.poll()
                while self.notify_conn.notifies:
                    notify = self.notify_conn.notifies.pop()
                    try:
                        payload = json.loads(notify.payload)
                        dati_id = int(payload.get('dati_id'))  # Convert to int for comparison
                        
                        print(f"Received notification for dati_id: {dati_id}, current: {self.current_record_id}")
                        
                        # If this is for our current record, update the chat
                        if dati_id == self.current_record_id:
                            print("Updating chat display with new message")
                            self.append_message_to_display(
                                payload.get('sender'),
                                payload.get('message'),
                                payload.get('timestamp')
                            )
                            
                            # Scroll to bottom
                            if hasattr(self.parent, 'chat_display'):
                                scrollbar = self.parent.chat_display.verticalScrollBar()
                                scrollbar.setValue(scrollbar.maximum())
                                
                        # Start pulsing for the record if it has unread messages
                        if hasattr(self.parent, 'stato_lavorazioni_window'):
                            self.parent.stato_lavorazioni_window.start_record_pulsing(dati_id)
                            
                    except json.JSONDecodeError:
                        print(f"Error decoding notification payload: {notify.payload}")
                    except Exception as e:
                        print(f"Error processing notification: {e}")
                        traceback.print_exc()
                        
        except Exception as e:
            print(f"Error checking notifications: {e}")
            traceback.print_exc()
            
    def reconnect_notify(self):
        """Reconnect the notification connection if it's lost"""
        try:
            # Close old connection if it exists
            if hasattr(self, 'notify_conn') and self.notify_conn:
                try:
                    self.notify_conn.close()
                except:
                    pass
                    
            # Create new connection
            self.notify_conn = psycopg2.connect(
                dbname=self.parent.conn.info.dbname,
                user=self.parent.conn.info.user,
                password=self.parent.conn.info.password,
                host=self.parent.conn.info.host,
                port=self.parent.conn.info.port
            )
            self.notify_conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT)
            
            # Start listening again
            with self.notify_conn.cursor() as cursor:
                cursor.execute("LISTEN new_message")
                print("Successfully reconnected and listening for chat notifications")
                
        except Exception as e:
            print(f"Error reconnecting notification connection: {e}")
            traceback.print_exc()
            
    def set_current_record(self, record_id):
        """Set the current record being viewed and load its messages"""
        print(f"Setting current record to: {record_id}")
        self.current_record_id = record_id
        if record_id:
            self.mark_messages_as_read(record_id)
            self.load_chat_history(record_id)
            
    def send_message(self, dati_id, message):
        """Send a new chat message"""
        if not message.strip():
            return
            
        try:
            with self.parent.conn.cursor() as cursor:
                # Insert the new message
                query = """
                    INSERT INTO chat_messages (dati_id, sender, message, timestamp, is_read)
                    VALUES (%s, %s, %s, NOW(), false)
                    RETURNING timestamp
                """
                cursor.execute(query, (dati_id, self.parent.current_user, message))
                timestamp = cursor.fetchone()[0]
                self.parent.conn.commit()
                
                # Clear the message input
                if hasattr(self.parent, 'chat_input'):
                    self.parent.chat_input.clear()
                    
                # Immediately append the message to our own display
                self.append_message_to_display(
                    self.parent.current_user,
                    message,
                    timestamp.strftime('%Y-%m-%d %H:%M:%S')
                )
                
                # Scroll to bottom
                if hasattr(self.parent, 'chat_display'):
                    scrollbar = self.parent.chat_display.verticalScrollBar()
                    scrollbar.setValue(scrollbar.maximum())
                    
        except Exception as e:
            print(f"Error sending message: {e}")
            traceback.print_exc()
            QMessageBox.critical(self.parent, "Error", f"Failed to send message: {e}")
            
    def load_chat_history(self, record_id):
        """Load chat history for a record"""
        try:
            with self.parent.conn.cursor() as cursor:
                query = """
                    SELECT sender, message, timestamp
                    FROM chat_messages
                    WHERE dati_id = %s
                    ORDER BY timestamp ASC
                """
                cursor.execute(query, (record_id,))
                messages = cursor.fetchall()
                
                # Clear existing messages
                if hasattr(self.parent, 'chat_display'):
                    self.parent.chat_display.clear()
                    
                # Display messages
                for sender, message, timestamp in messages:
                    self.append_message_to_display(sender, message, timestamp)
                    
                # Scroll to bottom
                if hasattr(self.parent, 'chat_display'):
                    scrollbar = self.parent.chat_display.verticalScrollBar()
                    scrollbar.setValue(scrollbar.maximum())
                    
        except Exception as e:
            print(f"Error loading chat history: {e}")
            traceback.print_exc()
            
    def mark_messages_as_read(self, dati_id):
        """Mark all messages for a record as read"""
        try:
            with self.parent.conn.cursor() as cursor:
                query = """
                    UPDATE chat_messages
                    SET is_read = true
                    WHERE dati_id = %s AND is_read = false
                """
                cursor.execute(query, (dati_id,))
                self.parent.conn.commit()
                
                # Remove from pulsing records if present
                if dati_id in self.pulsing_records:
                    self.pulsing_records.remove(dati_id)
                    if hasattr(self.parent, 'stato_lavorazioni_window'):
                        self.parent.stato_lavorazioni_window.stop_record_pulsing(dati_id)
                        
        except Exception as e:
            print(f"Error marking messages as read: {e}")
            traceback.print_exc()
            
    def has_unread_messages(self, dati_id):
        """Check if a record has unread messages"""
        try:
            with self.parent.conn.cursor() as cursor:
                query = """
                    SELECT EXISTS(
                        SELECT 1
                        FROM chat_messages
                        WHERE dati_id = %s AND is_read = false
                    )
                """
                cursor.execute(query, (dati_id,))
                return cursor.fetchone()[0]
                
        except Exception as e:
            print(f"Error checking unread messages: {e}")
            traceback.print_exc()
            return False
            
    def append_message_to_display(self, sender, message, timestamp):
        """Append a message to the chat display"""
        if not hasattr(self.parent, 'chat_display'):
            return
            
        # Format the timestamp
        if isinstance(timestamp, str):
            try:
                timestamp = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                pass
                
        time_str = timestamp.strftime('%H:%M:%S')
        formatted_message = f"[{time_str}] {sender}: {message}"
        self.parent.chat_display.append(formatted_message)
        
    def cleanup(self):
        """Clean up resources"""
        if hasattr(self, 'notification_timer'):
            self.notification_timer.stop()
        if hasattr(self, 'notify_conn'):
            try:
                self.notify_conn.close()
            except:
                pass 