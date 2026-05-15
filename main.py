from fastapi import FastAPI, Request, Response
from twilio.twiml.messaging_response import MessagingResponse
from services.pooja_service import get_pooja_recommendation
from services.gemini_service import explain_pooja
from services.user_service import get_or_create_user
from services.interaction_service import save_interaction
from services.booking_service import create_booking, confirm_booking_payment
from services.session_service import get_user_session, update_user_session
from db import get_connection
from datetime import datetime
from twilio.rest import Client
from dotenv import load_dotenv
import os

load_dotenv()

app = FastAPI()

# -------------------- HEALTH CHECK --------------------
@app.get("/")
def root():
    return {"status": "Panditji bot running"}

GREETINGS = ["hi", "hello", "hey", "namaste"]

# -------------------- PAYMENT CONFIRM (MANUAL) --------------------
@app.get("/payment/confirm")
def confirm_payment(booking_id: int):
    try:
        confirm_booking_payment(booking_id)
        return {
            "status": "success",
            "message": "Payment verified and booking confirmed"
        }
    except Exception as e:
        print("Payment error:", e)
        return {
            "status": "error",
            "message": "Payment confirmation failed"
        }


# -------------------- PAYMENT WEBHOOK (SIMULATED) --------------------
@app.get("/payment/webhook")
def payment_webhook(booking_id: int):
    try:
        # ✅ Confirm booking
        confirm_booking_payment(booking_id)

        # ✅ Get user details
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT user_id FROM bookings WHERE id = %s",
            (booking_id,)
        )
        result = cursor.fetchone()

        if not result:
            cursor.close()
            conn.close()
            return {"status": "error", "message": "Booking not found"}

        user_id = result["user_id"]

        # 👉 Get phone number
        cursor.execute(
            "SELECT phone_number FROM users WHERE id = %s",
            (user_id,)
        )
        user_data = cursor.fetchone()

        cursor.close()
        conn.close()

        phone_number = user_data["phone_number"]

        # ✅ Reset session
        update_user_session(
            user_id,
            state="awaiting_problem",
            poojas=[],
            booking_id=None
        )

        # ✅ Send WhatsApp message
        TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
        TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
        TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")

        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

        client.messages.create(
            body="✅ Your pooja booking is confirmed!\n\n🙏 Panditji will contact you soon.",
            from_=TWILIO_WHATSAPP_NUMBER,
            to=phone_number
        )

        return {"status": "success"}

    except Exception as e:
        print("Webhook error:", e)
        return {"status": "error", "message": str(e)}

# -------------------- WHATSAPP WEBHOOK --------------------
@app.post("/whatsapp")
async def whatsapp_reply(request: Request):
    print("🔥 WhatsApp webhook HIT")

    form_data = await request.form()
    incoming_msg = form_data.get("Body", "").strip().lower()
    from_number = form_data.get("From")

    user = get_or_create_user(from_number)

    # ✅ FETCH SESSION
    session = get_user_session(user["id"])

    print("📩 Message:", incoming_msg)
    print("📞 From:", from_number)

    twilio_response = MessagingResponse()

    if not incoming_msg:
        twilio_response.message("🙏 Please type something.")
        return Response(str(twilio_response), media_type="application/xml")

    # -------------------- GREETING --------------------
    if incoming_msg in GREETINGS:
        update_user_session(user["id"], state="awaiting_problem")

        twilio_response.message(
            "🙏 Namaste!\n\n"
            "Please describe your problem so I can suggest the right pooja.\n\n"
            "Examples:\n"
            "• marriage delay\n"
            "• job / career\n"
            "• education\n"
            "• health issue\n"
            "• finance problem\n"
            "• family issues"
        )
        return Response(str(twilio_response), media_type="application/xml")

    # -------------------- YES --------------------
    if incoming_msg == "yes" and session["state"] == "awaiting_yes":
        reply = "📿 *Recommended Pooja Details*\n\n"

        for p in session["last_poojas"]:
            reply += (
                f"🔸 *{p.get('pooja_name', 'N/A')}*\n"
                f"📂 Category: {p.get('category', 'N/A')}\n"
                f"🧿 Problem Addressed: {p.get('problem_addressed', 'N/A')}\n"
                f"✨ Benefits: {', '.join(p.get('benefits', []))}\n"
                f"📜 Procedure: {p.get('procedure_summary', 'N/A')}\n"
                f"🛒 Required Samagri: {', '.join(p.get('required_samagri', [])) or 'N/A'}\n"
                f"🕉️ Deity: {p.get('associated_deity', 'N/A')}\n"
                f"📖 Reference: {p.get('scriptural_reference', 'N/A')}\n"
                f"⏰ Best Time: {p.get('astrological_context', 'N/A')}\n\n"
            )

        reply += "Reply *BOOK* to proceed with booking."
        twilio_response.message(reply)
        return Response(str(twilio_response), media_type="application/xml")

    # -------------------- BOOK --------------------
    if incoming_msg == "book" and session["state"] == "awaiting_yes":
        update_user_session(user["id"], state="awaiting_name")

        twilio_response.message("🙏 Please enter your *Full Name*.")
        return Response(str(twilio_response), media_type="application/xml")

    # -------------------- NAME --------------------
    if session["state"] == "awaiting_name":
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET name = %s WHERE id = %s",
            (incoming_msg, user["id"])
        )
        conn.commit()
        cursor.close()
        conn.close()

        update_user_session(user["id"], state="awaiting_date")

        twilio_response.message("📅 Enter preferred pooja date (DD-MM-YYYY).")
        return Response(str(twilio_response), media_type="application/xml")

    # -------------------- DATE --------------------
    if session["state"] == "awaiting_date":
        try:
            parsed_date = datetime.strptime(incoming_msg, "%d-%m-%Y")
            formatted_date = parsed_date.strftime("%Y-%m-%d")
        except:
            twilio_response.message("❌ Invalid date format. Please use DD-MM-YYYY.")
            return Response(str(twilio_response), media_type="application/xml")

        if not session["last_poojas"]:
            twilio_response.message("❌ Something went wrong. Please start again.")
            return Response(str(twilio_response), media_type="application/xml")

        booking_id = create_booking(
            user_id=user["id"],
            pooja_name=session["last_poojas"][0].get("pooja_name"),
            booking_date=formatted_date
        )

        update_user_session(
            user["id"],
            state="awaiting_payment",
            booking_id=booking_id
        )

        twilio_response.message(
            "💰 *Payment Required*\n\n"
            "Amount: ₹501\n\n"
            "👉 https://razorpay.com/payment-link-demo\n\n"
            "After payment, booking will be auto-confirmed."
        )
        return Response(str(twilio_response), media_type="application/xml")

    # -------------------- PAYMENT WAIT --------------------
    if session["state"] == "awaiting_payment":
        twilio_response.message("💰 Please complete payment to confirm booking.")
        return Response(str(twilio_response), media_type="application/xml")

    # -------------------- ONLY ALLOW AI HERE --------------------
    if session["state"] != "awaiting_problem":
        return Response(str(twilio_response), media_type="application/xml")

    # -------------------- PROBLEM → RAG --------------------
    matched_poojas = get_pooja_recommendation(incoming_msg)

    if matched_poojas:
        save_interaction(
            user_id=user["id"],
            user_query=incoming_msg,
            recommended_poojas=matched_poojas,
            selected_pooja=matched_poojas[0].get("pooja_name")
        )

        update_user_session(
            user["id"],
            state="awaiting_yes",
            poojas=matched_poojas
        )

        top_pooja = matched_poojas[0]

        try:
            explanation = explain_pooja(
                pooja=top_pooja,
                user_problem=incoming_msg
            )
        except Exception as e:
            print("Gemini error:", e)
            explanation = "This pooja helps remove obstacles and bring positive energy."

        reply = (
            f"🕉️ *Recommended Pooja*\n"
            f"{top_pooja.get('pooja_name', 'N/A')}\n\n"
            f"✨ *Why this pooja?*\n"
            f"{explanation}\n\n"
            "🙏 Reply *YES* to know full details."
        )

        twilio_response.message(reply)
    else:
        twilio_response.message(
            "🙏 I couldn’t understand your problem.\n\n"
            "Try: job, marriage, health, finance, etc."
        )

    return Response(str(twilio_response), media_type="application/xml")