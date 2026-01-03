import google.generativeai as genai
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session as DBSession
from sqlalchemy.sql import func
import json
from typing import Dict
import os
import uuid
from datetime import datetime

from database import get_db
from models import Session, QAPair
from llm_service import LLMService
from pdf_generator import PDFGenerator
import time
import asyncio

app = FastAPI(title="Career Guidance API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

llm_service = LLMService()
pdf_generator = PDFGenerator(
    logo_path=r"C:\animatedgirle\backend\static\images\dataviv_logo.png",
    cover_path=r"C:\animatedgirle\backend\static\images\A4-2.png",
    introduction_path=r"C:\animatedgirle\backend\static\images\Introduction.png",
    Kya_naam_du_path=r"C:\animatedgirle\backend\static\images\A4-14.png",
    Kya_naam_du_path_1=r"C:\animatedgirle\backend\static\images\A4-15.png"
)


INTERVIEW_QUESTIONS = [
    "What do you want to be when you grow up?",
    "What are your favorite subjects in school, and how do you think they can help you in your future career?",
    "Are there any jobs or careers that you're particularly interested in? Why?",
    "What are you naturally good at? (e.g., problem-solving, creativity, leadership)",
     "What skills do you enjoy using or developing? (e.g., writing, drawing, coding)",
    "Are there any activities or hobbies that you're passionate about, and how might they relate to a future career?",
    "What do you enjoy doing in your free time? (e.g., sports, reading, music)",
    "What values are most important to you in a career? (e.g., helping others, creativity, stability)",
    "Are there any industries or sectors that interest you? Why?",
    "What are your short-term and long-term goals?",
    "How do you plan to achieve your goals?",
    "Are there any role models or mentors who inspire you? Why?",
    "Have you explored different career options or job roles?",
    "What are the pros and cons of different career paths you're considering?",
    "Are there any career assessments or quizzes that you've taken to help identify potential career paths?",
    "If you could have any job in the world, what would it be?",
    "What do you think your life will look like when you're an adult?",
    "Who is someone you admire, and what do they do?",
    "If you could invent something new, what would it be?",
    "Do you imagine yourself working in an office, outdoors, in a lab, or somewhere else?",
    "Would you enjoy doing something new and a little scary, like skydiving or exploring a cave?",
    "Do you like solving problems that don't have one right answer?",
    "Would you like a job where things change every day, or one where things stay the same?",
    "What do you want to be famous for?",
    "If you could have a robot or invention to help with something, what would it do?",
    "If you started your own business, what would you sell or offer?",
    "Would you rather work for a big company, a small team, or yourself?",
    "What would a perfect day at your dream job look like?",
    "Which school project did you love the most, and why?",
    "Do you like math, reading, science, art, or something else best?",
    "What's something you wish you could learn more about in school?",
    "Do you enjoy doing homework, or do you like learning in other ways?",
    "Is there a school subject you'd teach if you were a teacher?",
    "If you could invent a job no one's ever heard of, what would it be?",
    "What kind of clothes would you wear at your dream job? A suit? A lab coat? A costume?"
]

active_sessions: Dict[str, Dict] = {}

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        self.active_connections[session_id] = websocket

    def disconnect(self, session_id: str):
        self.active_connections.pop(session_id, None)

    async def send_message(self, message: dict, session_id: str):
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_text(json.dumps(message))

manager = ConnectionManager()

@app.post("/create-session")
async def create_session(db: DBSession = Depends(get_db)):
    session_id = str(uuid.uuid4())
    db_session = Session(uuid=session_id)
    db.add(db_session)
    db.commit()
    return {"session_id": session_id}

@app.post("/submit-details/{session_id}")
async def submit_user_details(
    session_id: str,
    details: dict,
    db: DBSession = Depends(get_db)
):
    session = db.query(Session).filter(Session.uuid == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    session.student_name = details.get("name")
    session.school_name = details.get("schoolName")
    session.parent_name = details.get("parentName")
    session.contact_number = details.get("contactNumber")
    session.student_class = details.get("class")
    session.city = details.get("city")
    session.details_submitted = True
    db.commit()
    return {"status": "success"}

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str, db: DBSession = Depends(get_db)):
    await manager.connect(websocket, session_id)
    if session_id not in active_sessions:
        db_session = db.query(Session).filter(Session.uuid == session_id).first()
        if not db_session:
            await websocket.close()
            return
        active_sessions[session_id] = {"current_question_index": 0, "interview_completed": False}

        await manager.send_message({
            "type": "Introduction",
            "message": "Hey, I am Jenny your career guidance assistant. I will ask you a few questions to help you find the right career path. Let’s begin!"
        }, session_id)

        await asyncio.sleep(10)

        await manager.send_message({
            "type": "question",
            "question": INTERVIEW_QUESTIONS[0],
            "question_number": 1,
            "total_questions": len(INTERVIEW_QUESTIONS)
        }, session_id)

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            print(f"message",message)
            session_state = active_sessions[session_id]

            if message["type"] == "answer":
                answer = message["answer"]

                if llm_service.is_valid_answer(answer):
                    idx = session_state["current_question_index"]
                    qa = QAPair(
                        session_uuid=session_id,
                        question=INTERVIEW_QUESTIONS[idx],
                        answer=answer,
                        question_index=idx
                    )
                    db.add(qa)
                    db.commit()

                    if session_state["current_question_index"] < len(INTERVIEW_QUESTIONS)-1:
                        session_state["current_question_index"] += 1
                        next_idx = session_state["current_question_index"]
                        await manager.send_message({
                            "type": "question",
                            "question": INTERVIEW_QUESTIONS[next_idx],
                            "question_number": next_idx + 1,
                            "total_questions": len(INTERVIEW_QUESTIONS)
                        }, session_id)
                    else:
                        if(session_state["interview_completed"] == False):
                            session_state["interview_completed"] = True
                            db_sess = db.query(Session).filter(Session.uuid == session_id).first()
                            db_sess.completed_at = func.now()
                            db.commit()
                            await manager.send_message({"type": "interview_completed", "message": "Your Interview has been completed.If you have any question then you can ask further.Or download your pdf report"}, session_id)
                            await process_interview_completion(session_id, db)

                else:
                    await manager.send_message(
                        {"type": "error", "message": "Please answer the question appropriately."},
                        session_id
                    )
                    time.sleep(7)
                    idx = session_state["current_question_index"]
                    await manager.send_message({
                        "type": "question",
                        "question": INTERVIEW_QUESTIONS[idx],
                        "question_number": idx + 1,
                        "total_questions": len(INTERVIEW_QUESTIONS)
                    }, session_id)
            

            if session_state["interview_completed"] == True:
                if message["type"] == "followup":
                    follow_q = message.get("answer", "").strip()
                    print(f"follow_q",follow_q)
                    # qa_list = (
                    #     db.query(QAPair)
                    #     .filter(QAPair.session_uuid == session_id)
                    #     .order_by(QAPair.question_index)
                    #     .all()
                    # )
                    # # context = [{"question": q.question, "answer": q.answer} for q in qa_list]

                    # if not llm_service.is_valid_followup(follow_q):
                    #     await manager.send_message(
                    #         {"type": "error", "message": "Please ask a relevant follow-up question."},
                    #         session_id
                    #     )
                    # else:
                    follow_up_answer = llm_service.generate_response(follow_q, max_tokens=20)

                        # db.add(QAPair(
                        #     session_uuid=session_id,
                        #     question=follow_q,
                        #     answer=follow_up_answer,
                        #     question_index=0  
                        # ))
                        # db.commit()

                    await manager.send_message(
                        {"type": "follow-up-answer", "message": follow_up_answer},
                        session_id
                    )

    except WebSocketDisconnect:
        manager.disconnect(session_id)
        active_sessions.pop(session_id, None)


async def process_interview_completion(session_id: str, db: DBSession):
    try:
        qa_pairs_db = db.query(QAPair).filter(QAPair.session_uuid == session_id).order_by(QAPair.question_index).all()
        qa_pairs = [{"question": qa.question, "answer": qa.answer} for qa in qa_pairs_db]

        llm_resp = llm_service.analyze_interview(qa_pairs)
        predicted_careers = llm_service.predict_careers(qa_pairs)
        work_on = llm_service.summarize_work_items(qa_pairs)
        roadmap = llm_service.create_roadmap(qa_pairs)
        conclusion = llm_service.final_conclusion(qa_pairs)

        keyword_scores = llm_service.extract_keyword_scores(qa_pairs)

        db_sess = db.query(Session).filter(Session.uuid == session_id).first()
        user_details = {
            "student_name": db_sess.student_name,
            "school_name": db_sess.school_name,
            "parent_name": db_sess.parent_name,
            "contact_number": db_sess.contact_number,
            "student_class": db_sess.student_class,
            "city": db_sess.city
        }

        pdf_path = pdf_generator.generate_career_report(
            session_id=session_id,
            predicted_careers=predicted_careers,
            work_on=work_on,
            roadmap=roadmap,
            conclusion=conclusion,
            qa_pairs=qa_pairs,
            user_details=user_details,
            keyword_scores=keyword_scores  
        )
        print("[DEBUG] Calling generate_career_report...")


        db_sess.llm_response = llm_resp
        db_sess.pdf_path = pdf_path
        db_sess.pdf_generated = True
        db.commit()

        # await manager.send_message({
        #     "type": "report_ready",
        #     "message": "Your career report is ready!",
        #     "download_url": f"/download-report/{session_id}"
        # }, session_id)

    except Exception as e:
        await manager.send_message({"type": "error", "message": f"Error generating report: {e}"}, session_id)

@app.get("/download-report/{session_id}")
async def download_report(session_id: str, db: DBSession = Depends(get_db)):
    session = db.query(Session).filter(Session.uuid == session_id).first()
    if not session:
        print(f"[ERROR] Session {session_id} not found in DB.")
        raise HTTPException(status_code=404, detail="Session not found")
    if not session.pdf_path:
        print(f"[ERROR] Session {session_id} has no pdf_path.")
        raise HTTPException(status_code=404, detail="Report not found (no pdf_path)")
    if not os.path.exists(session.pdf_path):
        print(f"[ERROR] PDF path does not exist: {session.pdf_path}")
        raise HTTPException(status_code=404, detail="Report file not found on disk")
    return FileResponse(session.pdf_path, media_type='application/pdf', filename=f"career_report_{session_id}.pdf")



@app.get("/session-status/{session_id}")
async def get_session_status(session_id: str, db: DBSession = Depends(get_db)):
    session = db.query(Session).filter(Session.uuid == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    count = db.query(QAPair).filter(QAPair.session_uuid == session_id).count()
    return {
        "session_id": session_id,
        "created_at": session.created_at,
        "completed_at": session.completed_at,
        "answered_questions": count,
        "total_questions": len(INTERVIEW_QUESTIONS),
        "interview_completed": bool(session.completed_at),
        "pdf_generated": session.pdf_generated,
        "progress_percentage": round((count / len(INTERVIEW_QUESTIONS)) * 100, 2)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
