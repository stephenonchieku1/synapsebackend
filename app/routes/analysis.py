import os
import uuid
import json
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db, PrescriptionUpload, ChatMessage
from app.services.ai_service import AIService
from app.services.voice_service import VoiceService

router = APIRouter(prefix="/api")

# Paths for local file storage
UPLOAD_DIR = "uploads"
IMAGES_DIR = os.path.join(UPLOAD_DIR, "images")
AUDIO_DIR = os.path.join(UPLOAD_DIR, "audio")

# Create directories on startup
os.makedirs(IMAGES_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)

@router.post("/analyze")
async def analyze_prescription(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # 1. Validate file extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
        raise HTTPException(status_code=400, detail="Invalid image type. Support JPG, PNG, WEBP.")

    # 2. Save image locally
    unique_filename = f"{uuid.uuid4()}{ext}"
    image_path = os.path.join(IMAGES_DIR, unique_filename)
    
    with open(image_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    # 3. Call AI Service to perform OCR + analysis
    analysis = AIService.analyze_prescription(image_path, original_filename=file.filename)
    
    # 4. Generate audio of the simple explanation using edge-tts (English & Swahili)
    audio_filename = f"{uuid.uuid4()}.mp3"
    audio_path = os.path.join(AUDIO_DIR, audio_filename)
    tts_success = await VoiceService.generate_speech(
        text=analysis.get("simple_explanation", ""),
        output_path=audio_path,
        voice="en-US-AvaNeural"
    )
    
    audio_filename_sw = audio_filename.replace(".mp3", "_sw.mp3")
    audio_path_sw = os.path.join(AUDIO_DIR, audio_filename_sw)
    tts_success_sw = await VoiceService.generate_speech(
        text=analysis.get("simple_explanation_sw", ""),
        output_path=audio_path_sw,
        voice="sw-KE-RafikiNeural"
    )
    
    # 5. Save to database
    db_upload = PrescriptionUpload(
        image_filename=unique_filename,
        ocr_text=analysis.get("ocr_raw_text", ""),
        analysis_json=json.dumps(analysis)
    )
    db.add(db_upload)
    db.commit()
    db.refresh(db_upload)

    # 6. Save initial system narration message to chat history
    explanation_text = analysis.get("simple_explanation", "")
    db_message = ChatMessage(
        upload_id=db_upload.id,
        role="assistant",
        content=explanation_text,
        audio_filename=audio_filename if tts_success else None
    )
    db.add(db_message)
    db.commit()

    return {
        "id": db_upload.id,
        "image_url": f"/uploads/images/{unique_filename}",
        "analysis": analysis,
        "audio_url": f"/uploads/audio/{audio_filename}" if tts_success else None,
        "audio_url_sw": f"/uploads/audio/{audio_filename_sw}" if tts_success_sw else None,
        "created_at": db_upload.created_at
    }

@router.post("/search")
async def search_drug(
    drug_name: str = Form(...),
    db: Session = Depends(get_db)
):
    # Call AI Service to get structured information for this drug name
    analysis = AIService.generate_drug_info(drug_name)
    
    # Generate audio of the simple explanation using edge-tts (English & Swahili)
    audio_filename = f"{uuid.uuid4()}.mp3"
    audio_path = os.path.join(AUDIO_DIR, audio_filename)
    tts_success = await VoiceService.generate_speech(
        text=analysis.get("simple_explanation", ""),
        output_path=audio_path,
        voice="en-US-AvaNeural"
    )
    
    audio_filename_sw = audio_filename.replace(".mp3", "_sw.mp3")
    audio_path_sw = os.path.join(AUDIO_DIR, audio_filename_sw)
    tts_success_sw = await VoiceService.generate_speech(
        text=analysis.get("simple_explanation_sw", ""),
        output_path=audio_path_sw,
        voice="sw-KE-RafikiNeural"
    )
    
    # Save to database (satisfy non-nullable image_filename constraint with placeholder string)
    db_upload = PrescriptionUpload(
        image_filename="search_placeholder.png",
        ocr_text=f"Direct Search Query: {drug_name}",
        analysis_json=json.dumps(analysis)
    )
    db.add(db_upload)
    db.commit()
    db.refresh(db_upload)
    
    # Save initial system narration message to chat history
    explanation_text = analysis.get("simple_explanation", "")
    db_message = ChatMessage(
        upload_id=db_upload.id,
        role="assistant",
        content=explanation_text,
        audio_filename=audio_filename if tts_success else None
    )
    db.add(db_message)
    db.commit()

    return {
        "id": db_upload.id,
        "image_url": "search_placeholder.png",
        "analysis": analysis,
        "audio_url": f"/uploads/audio/{audio_filename}" if tts_success else None,
        "audio_url_sw": f"/uploads/audio/{audio_filename_sw}" if tts_success_sw else None,
        "created_at": db_upload.created_at
    }

@router.post("/chat")
async def chat_with_assistant(
    upload_id: int = Form(...),
    message: str = Form(...),
    lang: str = Form("en"),
    db: Session = Depends(get_db)
):
    # 1. Fetch prescription from DB
    prescription = db.query(PrescriptionUpload).filter(PrescriptionUpload.id == upload_id).first()
    if not prescription:
        raise HTTPException(status_code=404, detail="Prescription analysis session not found.")

    # 2. Reconstruct chat history
    db_messages = db.query(ChatMessage).filter(ChatMessage.upload_id == upload_id).order_by(ChatMessage.created_at.asc()).all()
    history = [{"role": msg.role, "content": msg.content} for msg in db_messages]

    # Parse original drug context
    try:
        drug_context = json.loads(prescription.analysis_json)
    except Exception:
        drug_context = {}

    # 3. Get AI chat response
    response_text = AIService.chat_response(history, message, drug_context, lang=lang)

    # 4. Generate audio response
    audio_filename = f"{uuid.uuid4()}.mp3"
    audio_path = os.path.join(AUDIO_DIR, audio_filename)
    
    voice = "sw-KE-RafikiNeural" if lang == "sw" else "en-US-AvaNeural"
    tts_success = await VoiceService.generate_speech(
        text=response_text,
        output_path=audio_path,
        voice=voice
    )

    # 5. Save messages to DB
    user_chat = ChatMessage(
        upload_id=upload_id,
        role="user",
        content=message
    )
    assistant_chat = ChatMessage(
        upload_id=upload_id,
        role="assistant",
        content=response_text,
        audio_filename=audio_filename if tts_success else None
    )
    db.add(user_chat)
    db.add(assistant_chat)
    db.commit()

    return {
        "role": "assistant",
        "content": response_text,
        "audio_url": f"/uploads/audio/{audio_filename}" if tts_success else None
    }

@router.get("/uploads/{upload_id}")
def get_upload_details(upload_id: int, db: Session = Depends(get_db)):
    prescription = db.query(PrescriptionUpload).filter(PrescriptionUpload.id == upload_id).first()
    if not prescription:
        raise HTTPException(status_code=404, detail="Upload not found")
    
    db_messages = db.query(ChatMessage).filter(ChatMessage.upload_id == upload_id).order_by(ChatMessage.created_at.asc()).all()
    
    messages = []
    for msg in db_messages:
        messages.append({
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "audio_url": f"/uploads/audio/{msg.audio_filename}" if msg.audio_filename else None,
            "created_at": msg.created_at
        })

    try:
        analysis = json.loads(prescription.analysis_json)
    except Exception:
        analysis = {}

    return {
        "id": prescription.id,
        "image_url": f"/uploads/images/{prescription.image_filename}",
        "analysis": analysis,
        "created_at": prescription.created_at,
        "messages": messages
    }

@router.get("/history")
def get_upload_history(db: Session = Depends(get_db)):
    uploads = db.query(PrescriptionUpload).order_by(PrescriptionUpload.created_at.desc()).all()
    result = []
    for up in uploads:
        try:
            analysis = json.loads(up.analysis_json)
        except Exception:
            analysis = {}
        
        result.append({
            "id": up.id,
            "drug_name": analysis.get("name", "Unknown Medicine"),
            "dosage": analysis.get("dosage", ""),
            "created_at": up.created_at
        })
    return result
