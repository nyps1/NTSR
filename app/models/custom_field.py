from app.extensions import db


class CustomField(db.Model):
    __tablename__ = "custom_fields"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    request_id = db.Column(
        db.Integer,
        db.ForeignKey("requests.id"),
        nullable=False,
        unique=True,
        index=True
    )

    addition0 = db.Column(db.Text)
    addition1 = db.Column(db.Text)
    addition2 = db.Column(db.Text)
    addition3 = db.Column(db.Text)
    addition4 = db.Column(db.Text)
    addition5 = db.Column(db.Text)
    addition6 = db.Column(db.Text)
    addition7 = db.Column(db.Text)
    addition8 = db.Column(db.Text)
    addition9 = db.Column(db.Text)
    addition10 = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp(),
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=True,
        onupdate=db.func.current_timestamp()
    )

    request = db.relationship(
        "Request",
        back_populates="custom_fields"
    )

    def __repr__(self):
        return f"<CustomField request_id={self.request_id}>"