import os
import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from .models import ChatSession, ChatMessage
from restaurants.models import Restaurant, Table

try:
    from huggingface_hub import InferenceClient
except ImportError:
    InferenceClient = None



def chat_window(request):
    """
    Renders the chatbot UI.
    """
    return render(request, 'chatbot/chat_window.html')

def get_restaurant_context():
    """
    Fetches real-time restaurant context from the database for the generative model.
    """
    restaurants = Restaurant.objects.all()
    context = "Available Restaurants Data:\n"
    for r in restaurants:
        context += f"- {r.name}: Location {r.location}. Open {r.opening_time} to {r.closing_time}.\n"
        context += f"  Description: {r.description}\n"
    return context

@csrf_exempt
def chat_message_api(request):
    """
    API endpoint to handle incoming chat messages and return Gemini responses.
    """
    if request.method == 'POST':
        if not InferenceClient:
            return JsonResponse({'error': 'huggingface_hub package is not installed.'}, status=500)

        api_key = os.environ.get('HUGGINGFACE_API_KEY', '')

        try:
            data = json.loads(request.body)
            user_message = data.get('message', '')
            if not user_message:
                return JsonResponse({'error': 'Message is empty.'}, status=400)

            # Get or create a chat session if logged in
            session = None
            if request.user.is_authenticated:
                session, _ = ChatSession.objects.get_or_create(user=request.user)
            else:
                # for anonymous users, we could use session keys or just not save history.
                # let's create a generic session or skip. We'll skip for unauthenticated if we want, or create an anon session.
                # For simplicity, we just create a session with user=None
                session = ChatSession.objects.create()

            # Save user message
            ChatMessage.objects.create(session=session, sender='user', message=user_message)

            client = InferenceClient(api_key=api_key)
            
            # The system instruction with database context
            system_instruction = f"""You are a helpful assistant for a restaurant booking system. 
Help users find restaurants, check availability, and guide them in booking tables. 
Respond naturally and conversationally. Do NOT hallucinate restaurant names.
Use the following database data to answer questions:

{get_restaurant_context()}
"""
            selected_model = 'meta-llama/Meta-Llama-3-8B-Instruct'
            
            messages = [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_message}
            ]
            
            response = client.chat_completion(
                model=selected_model,
                messages=messages,
                max_tokens=500
            )
            bot_reply = response.choices[0].message.content

            # Save bot response
            ChatMessage.objects.create(session=session, sender='bot', message=bot_reply)

            return JsonResponse({
                'message': bot_reply,
                'status': 'success'
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    return JsonResponse({'error': 'Invalid request method.'}, status=405)
