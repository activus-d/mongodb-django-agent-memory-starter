import json
import urllib.error

from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from . import agent_client
from .models import Conversation, Message


def current_conversation(request):
    # Reuse the chat linked to this Django session, or create one if needed.
    conversation_id = request.session.get("conversation_id")
    conversation = Conversation.objects.filter(pk=conversation_id).first()
    if conversation is None:
        conversation = Conversation.objects.create()
        request.session["conversation_id"] = str(conversation.pk)
    return conversation


@require_GET
def chat(request):
    # Load the saved messages when the visitor opens or refreshes the page.
    conversation = current_conversation(request)
    return render(
        request,
        "assistant/chat.html",
        {"chat_messages": conversation.messages.all()},
    )


@require_POST
def send_message(request):
    text = json.loads(request.body or "{}").get("message", "").strip()
    if not text:
        return JsonResponse({"error": "Type a message first."}, status=400)

    conversation = current_conversation(request)
    # Give Agent Engine the same session ID for each question in this chat.
    try:
        body = agent_client.invoke(text, conversation.agent_session_id)
    except urllib.error.HTTPError as error:
        # Give visitors a specific message when the assistant is busy.
        if error.code == 503:
            return JsonResponse(
                {"error": "The assistant is busy. Try again in a few minutes."},
                status=503,
            )

        details = error.read().decode(errors="replace")
        # OpenRouter identifies its daily free-model limit in the error body.
        if "free-models-per-day" in details:
            return JsonResponse(
                {
                    "error": "The assistant has answered all it can for today. "
                    "Try again when the limit resets at 00:00 UTC."
                },
                status=429,
            )
        return JsonResponse(
            {"error": "The assistant is unavailable. Try again later."},
            status=502,
        )
    except (urllib.error.URLError, TimeoutError):
        return JsonResponse(
            {"error": "The assistant took too long to answer. Try again."},
            status=504,
        )
    except ValueError:
        return JsonResponse(
            {"error": "The assistant sent a reply we couldn't read."},
            status=502,
        )

    if not body.get("success"):
        return JsonResponse(
            {"error": "The assistant couldn't finish that request."},
            status=502,
        )

    # Save the question and reply after Agent Engine reports success.
    Message.objects.create(conversation=conversation, role="user", text=text)
    reply = Message.objects.create(
        conversation=conversation,
        role="agent",
        text=body["response"],
    )
    return JsonResponse({"reply": reply.text})


@require_POST
def new_chat(request):
    # Clear the session's chat pointer and leave the saved messages in MongoDB.
    request.session.pop("conversation_id", None)
    return redirect("chat")
