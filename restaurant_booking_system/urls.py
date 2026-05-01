from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render
from django.http import JsonResponse

def home(request):
    return render(request, 'home.html')

def silence_chrome_devtools(request):
    return JsonResponse({})  #EMPTY JSON RESPONSE TO STOP CHROME DEV TOOLS FROM SENDING 404S

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('restaurants/', include('restaurants.urls')),
    path('bookings/', include('bookings.urls')),
    path('chatbot/', include('chatbot.urls')),
    path('', home, name='home'),
    path('.well-known/appspecific/com.chrome.devtools.json', silence_chrome_devtools),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
