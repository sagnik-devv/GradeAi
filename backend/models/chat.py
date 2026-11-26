from datetime import datetime
from backend.database.db import db

class ChatMessage(db.Model):
    __tablename__ = "chat_messages"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    role = db.Column(db.String(20), nullable=False) # 'user' or 'assistant'
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "role": self.role,
            "content": self.content,
            "timestamp": self.created_at.strftime("%I:%M %p") if self.created_at else "",
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

