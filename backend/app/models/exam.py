from ..extensions import db
import datetime  # 修改导入方式

# 在模型文件顶部添加枚举定义
QUESTION_TYPES = ('single_choice', 'multiple_choice', 'true_false', 'programming', 'short_answer', 'essay')
IMAGE_TYPES = ('question', 'option')

class Institution(db.Model):
    __tablename__ = 'institutions'
    institution_id = db.Column(db.Integer, primary_key=True)
    institution_name = db.Column(db.String(100), nullable=False)
    institution_code = db.Column(db.String(20))
    description = db.Column(db.Text)
    logo_url = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)
    levels = db.relationship('ExamLevel', back_populates='institution')
    papers = db.relationship('ExamPaper', back_populates='institution')

class ExamLevel(db.Model):
    __tablename__ = 'exam_levels'
    level_id = db.Column(db.Integer, primary_key=True)
    institution_id = db.Column(db.Integer, db.ForeignKey('institutions.institution_id'))
    level_name = db.Column(db.String(50), nullable=False)
    level_number = db.Column(db.SmallInteger, nullable=False)
    description = db.Column(db.Text)
    min_age = db.Column(db.SmallInteger)
    max_age = db.Column(db.SmallInteger)
    created_at = db.Column(db.DateTime, default=datetime.datetime.now)
    institution = db.relationship('Institution', back_populates='levels')
    papers = db.relationship('ExamPaper', back_populates='level')

class Language(db.Model):
    __tablename__ = 'languages'
    language_id = db.Column(db.Integer, primary_key=True)
    language_code = db.Column(db.String(10), nullable=False)
    language_name = db.Column(db.String(50), nullable=False)
    native_name = db.Column(db.String(50))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.datetime.now)
    papers = db.relationship('ExamPaper', back_populates='language')

class ExamPaper(db.Model):
    __tablename__ = 'exam_papers'
    paper_id = db.Column(db.Integer, primary_key=True)
    institution_id = db.Column(db.Integer, db.ForeignKey('institutions.institution_id'))
    level_id = db.Column(db.Integer, db.ForeignKey('exam_levels.level_id'))
    language_id = db.Column(db.Integer, db.ForeignKey('languages.language_id'))
    paper_code = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    exam_year = db.Column(db.SmallInteger, nullable=False)
    exam_month = db.Column(db.SmallInteger, nullable=False)
    total_score = db.Column(db.Numeric(5, 2), nullable=False)
    question_count = db.Column(db.Integer, nullable=False)
    time_limit = db.Column(db.Integer)
    is_active = db.Column(db.Boolean, default=True)
    version = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)
    institution = db.relationship('Institution', back_populates='papers')
    level = db.relationship('ExamLevel', back_populates='papers')
    language = db.relationship('Language', back_populates='papers')
    questions = db.relationship('ExamQuestion', back_populates='paper')

class ExamQuestion(db.Model):
    __tablename__ = 'exam_questions'
    question_id = db.Column(db.Integer, primary_key=True)
    paper_id = db.Column(db.Integer, db.ForeignKey('exam_papers.paper_id'))
    question_number = db.Column(db.Integer, nullable=False)
    question_type = db.Column(db.Enum(*QUESTION_TYPES), nullable=False)
    content_text = db.Column(db.Text, nullable=False)
    content_html = db.Column(db.Text)
    image_md5 = db.Column(db.String(32))
    score = db.Column(db.Numeric(5, 2), nullable=False)
    difficulty = db.Column(db.SmallInteger)
    standard_answer = db.Column(db.Text)
    answer_analysis = db.Column(db.Text)
    knowledge_points = db.Column(db.Text)
    image_base64 = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)
    paper = db.relationship('ExamPaper', back_populates='questions')
    options = db.relationship('QuestionOption', back_populates='question')
    images = db.relationship('QuestionImage', back_populates='question', cascade='all, delete-orphan')

class QuestionImage(db.Model):
    __tablename__ = 'question_images'
    image_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    question_id = db.Column(db.Integer, db.ForeignKey('exam_questions.question_id'), nullable=True)
    option_id = db.Column(db.Integer, db.ForeignKey('question_options.option_id'), nullable=True)
    image_base64 = db.Column(db.Text, nullable=False)
    image_order = db.Column(db.Integer, default=0)
    image_type = db.Column(db.Enum(*IMAGE_TYPES), default='question')
    created_at = db.Column(db.DateTime, default=datetime.datetime.now)
    
    
    question = db.relationship('ExamQuestion', back_populates='images')
    option = db.relationship('QuestionOption', back_populates='images')
    
    __table_args__ = (
        db.UniqueConstraint('question_id', 'image_order', name='uq_question_image_order'),
        db.UniqueConstraint('option_id', 'image_order', name='uq_option_image_order'),
        db.CheckConstraint(
            '(question_id IS NOT NULL AND option_id IS NULL) OR (question_id IS NULL AND option_id IS NOT NULL)',
            name='chk_image_reference'
        ),
    )
    def __repr__(self):
        return f'<QuestionImage {self.image_id}>'

class QuestionOption(db.Model):
    __tablename__ = 'question_options'
    option_id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('exam_questions.question_id'))
    option_label = db.Column(db.String(10), nullable=False)
    option_text = db.Column(db.Text, nullable=False)
    image_order = db.Column(db.Integer)
    image_base64 = db.Column(db.Text)
    is_correct = db.Column(db.Boolean, default=False)
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.datetime.now)
    
    question = db.relationship('ExamQuestion', back_populates='options')
    images = db.relationship('QuestionImage', back_populates='option', cascade='all, delete-orphan')