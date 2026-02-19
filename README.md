# 🔐 AI-Powered Secure Document Verification System

An intelligent document verification system with fraud detection capabilities using AI/ML.

## 🚀 Features

- **Automated OCR**: Extract text from documents
- **Tamper Detection**: Error Level Analysis (ELA)
- **Fraud Scoring**: AI-powered risk assessment
- **Hash-based Verification**: SHA-256 cryptographic hashing
- **Secure API**: JWT authentication
- **Role-based Access**: User/Verifier/Admin roles

## 🛠 Tech Stack

- **Backend**: FastAPI, Python 3.10+
- **Database**: PostgreSQL
- **Cache**: Redis
- **AI/ML**: Tesseract OCR, OpenCV
- **Security**: JWT, bcrypt
- **DevOps**: Docker, Docker Compose

## 📦 Installation

### Prerequisites

- Docker & Docker Compose
- Python 3.10+
- PostgreSQL
- Redis

### Quick Start

1. **Clone repository**
```bash
git clone <repo-url>
cd secure-doc-verifier
```

2. **Setup environment**
```bash
cd backend
cp .env.example .env
# Edit .env with your settings
```

3. **Run with Docker**
```bash
docker-compose up --build
```

4. **Access API**
- API: http://localhost:8000
- Docs: http://localhost:8000/docs

## 📚 API Endpoints

### Authentication
- `POST /register` - Register user
- `POST /login` - Login user
- `GET /me` - Get current user

### Documents
- `POST /upload-document` - Upload document
- `GET /my-documents` - List user documents
- `GET /document/{id}` - Get document details
- `GET /verify/{hash}` - Verify document by hash
- `GET /analyze/{id}` - Get fraud analysis

## 🧪 Testing
```bash
# Register user
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","name":"Test User","password":"test123"}'

# Upload document
curl -X POST http://localhost:8000/upload-document \
  -H "Authorization: Bearer <token>" \
  -F "file=@document.jpg" \
  -F "document_type=aadhar"
```

## 🎯 Fraud Detection Algorithm

1. **OCR Extraction**: Extract text using Tesseract
2. **ELA Analysis**: Detect image tampering
3. **Format Validation**: Verify document structure
4. **Score Calculation**:
   - ELA Score (50% weight)
   - Format Validity (30% weight)
   - Text Quality (20% weight)

**Risk Levels**:
- Low: Score < 30
- Medium: Score 30-60
- High: Score > 60

## 📊 Database Schema

- **Users**: Authentication & roles
- **Documents**: Document metadata
- **Verification Logs**: Audit trail

## 🔒 Security Features

- JWT authentication
- Password hashing (bcrypt)
- File validation
- Size restrictions
- API rate limiting
- Role-based access control

## 📈 Future Enhancements

- [ ] Blockchain integration
- [ ] Advanced ML models
- [ ] Real-time notifications
- [ ] Mobile app
- [ ] Dashboard analytics

## 👨‍💻 Author

Varsha - Backend Developer

## 📝 License

MIT License