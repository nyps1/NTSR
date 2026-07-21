from datetime import datetime
from app.extensions import db

class UploadBuffer(db.Model):
    __tablename__ = "upload_buffer"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ntsr_no = db.Column(db.String(50), nullable=True)
    raw_data = db.Column(db.Text, nullable=False) # JSON string
    error_message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    @property
    def short_error_message(self):
        if not self.error_message:
            return ""
        parts = self.error_message.split("|")
        if len(parts) > 2:
            return "|".join(parts[:2]).strip()
        return self.error_message

