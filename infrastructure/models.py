from datetime import datetime
from sqlalchemy.dialects.mysql import LONGBLOB
from infrastructure.database import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# LargeBinary di MySQL = BLOB (maks 64 KB) → terlalu kecil untuk .docx/.xlsx/.zip.
BinaryContent = db.LargeBinary().with_variant(LONGBLOB(), 'mysql')

class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        if not password or not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)


class MasterOlo(db.Model):
    __tablename__ = 'master_olo'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    area = db.Column(db.String(50), default='KALIMANTAN')
    kontrak = db.Column(db.String(100), default='-')
    account = db.Column(db.String(50), default='-')
    aliases = db.Column(db.JSON, nullable=True)
    status = db.Column(db.String(20), default='PENDING_REVIEW')
    pihak2_nama = db.Column(db.String(100), nullable=True)
    pihak2_jabatan = db.Column(db.String(100), nullable=True)
    pihak2_perusahaan = db.Column(db.String(100), nullable=True)
    pihak2_alamat = db.Column(db.Text, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'area': self.area,
            'kontrak': self.kontrak,
            'account': self.account,
            'aliases': self.aliases or [],
            'status': self.status,
            'pihak2_nama': self.pihak2_nama,
            'pihak2_jabatan': self.pihak2_jabatan,
            'pihak2_perusahaan': self.pihak2_perusahaan,
            'pihak2_alamat': self.pihak2_alamat
        }

class HistoryReport(db.Model):
    __tablename__ = 'history_reports'

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False, index=True)
    period_label = db.Column(db.String(100), nullable=True)
    file_type = db.Column(db.String(10), nullable=False) # 'xlsx' or 'zip'
    size_bytes = db.Column(db.Integer, default=0)
    summary_data = db.Column(db.JSON, nullable=True)
    
    # Store timestamp explicitly, can default to utcnow
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'period_label': self.period_label,
            'file_type': self.file_type,
            'size_bytes': self.size_bytes,
            'summary_data': self.summary_data,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Pihak1Config(db.Model):
    __tablename__ = 'pihak1_config'

    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    jabatan = db.Column(db.String(100), nullable=False)
    perusahaan = db.Column(db.String(100), nullable=False)
    alamat = db.Column(db.Text, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'nama': self.nama,
            'jabatan': self.jabatan,
            'perusahaan': self.perusahaan,
            'alamat': self.alamat
        }


class BaTemplate(db.Model):
    __tablename__ = 'ba_templates'

    id = db.Column(db.Integer, primary_key=True)
    olo_alias = db.Column(db.String(100), unique=True, nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    file_content = db.Column(BinaryContent, nullable=False)
    file_size = db.Column(db.Integer, default=0)
    is_master = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'olo_alias': self.olo_alias,
            'filename': self.filename,
            'file_size': self.file_size,
            'is_master': self.is_master,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class ReportFile(db.Model):
    __tablename__ = 'report_files'

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), unique=True, nullable=False)
    file_type = db.Column(db.String(10), nullable=False)
    file_content = db.Column(BinaryContent, nullable=False)
    size_bytes = db.Column(db.Integer, default=0)
    history_report_id = db.Column(db.Integer, db.ForeignKey('history_reports.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'file_type': self.file_type,
            'size_bytes': self.size_bytes,
            'history_report_id': self.history_report_id,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

