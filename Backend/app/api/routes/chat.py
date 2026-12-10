import traceback

from fastapi import APIRouter, HTTPException, Request

router = APIRouter(tags=["Chat"])


@router.post("/chat")
async def chatbot_endpoint(request: Request):
    # Keyword stub — not yet connected to the AIBotRAG service.
    try:
        data = await request.json()
        print("Received /chat request:", data)
        user_message = data.get("query", "")
        if "love" in user_message.lower():
            reply = "Love is in the stars! 💫"
        elif "career" in user_message.lower():
            reply = "Your career path looks promising."
        elif "health" in user_message.lower():
            reply = "Focus on balance and wellness."
        else:
            reply = "Ask me anything about astrology, love, career, or health!"
        return {"reply": reply}
    except Exception as e:
        print("Error in /chat endpoint:", e)
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))
