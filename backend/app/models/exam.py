from ..extensions import db

class ExamPaper(db.Model):
    __tablename__ = 'exam_papers'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    total_score = db.Column(db.Integer, nullable=False)
    question_count = db.Column(db.Integer, nullable=False)
    exam_level = db.Column(db.String(50), nullable=False)
    exam_type = db.Column(db.String(50), nullable=False)
    create_time = db.Column(db.String(50), nullable=False)  # 可根据实际情况改为 db.DateTime
    update_time = db.Column(db.String(50), nullable=False)  # 可根据实际情况改为 db.DateTime

    def __repr__(self):
        return f'<ExamPaper {self.title}>'