from django.urls import path
from . import views

app_name = 'chatbot'

urlpatterns = [
    path('', views.chat_window, name='chat_window'),
    path('message/', views.chat_message_api, name='chat_message_api'),
]
