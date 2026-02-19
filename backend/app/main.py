from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import os

from .database import engine, get_db, Base
from .models import User, UserRole
from .auth import get_password_hash
from .config import settings
from .routers import auth_router, document_router, admin_router

# Create ALL tables
Base.metadata.create_all(bind=engine)

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

app = FastAPI(
    title="DocVerify — AI Document Verification",
    version="2.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth_router.router)
app.include_router(document_router.router)
app.include_router(admin_router.router)


@app.on_event("startup")
def create_default_admin():
    db = next(get_db())
    try:
        admin = db.query(User).filter(
            User.email == settings.ADMIN_EMAIL
        ).first()

        if not admin:
            # ✅ Truncate password to 50 chars just to be safe
            safe_password = settings.ADMIN_PASSWORD[:50]
            admin = User(
                email=settings.ADMIN_EMAIL,
                name="Admin User",
                password_hash=get_password_hash(safe_password),
                role=UserRole.ADMIN,
                is_active=True,
                email_verified=True
            )
            db.add(admin)
            db.commit()
            print(f"✅ Admin created: {settings.ADMIN_EMAIL}")
        else:
            print(f"✅ Admin exists: {settings.ADMIN_EMAIL}")
    except Exception as e:
        print(f"❌ Admin creation error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


@app.get("/", tags=["Health"])
def root():
    return {"message": "DocVerify API running", "version": "2.0.0"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}