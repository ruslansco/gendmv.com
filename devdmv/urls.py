from django.urls import include, path
from django.contrib.auth.decorators import login_required
from . import views

app_name = "devdmv"

urlpatterns = [
    path('', views.index, name='index'),
    
    #Pages
    path('support/', views.display_support, name='display_support'),
    path('contact/', login_required(views.display_contact), name='display_contact'),
    path('about/', views.display_about, name='display_about'),
        
    #User
    path('profile/', login_required(views.view_profile), name='view_profile'),
    path('profile/<str:user_uuid>/', login_required(views.view_profile), name='view_profile'),
    path('profile/details/update/', login_required(views.update_user_profile), name='update_user_profile'),
    path('profile/update/social/', login_required(views.update_user_social_media_profile), name='update_user_social_media_profile'),
    
    #Notifications
    path('notifications/', login_required(views.view_notifications), name='view_notifications'),
    path('notifications/update/', login_required(views.update_notification_status), name='update_notification_status'),
    
    #Chat
    #path('chat/', login_required(views.view_chat), name='view_chat'),
    #path('chat/<uuid:chat_uuid>', login_required(views.view_chat), name='view_chat'),
    #path('chats/', views.view_chat, name='view_chat'),
    #path('chats/<int:chat_uuid>/', views.chat_detail, name='chat_detail'),
    path('chat/', views.display_chat, name='display_chat'),
    path('chats/', views.view_chats, name='view_chats'),
    path('chats/<str:chat_uuid>/send/', views.send_message, name='send_message'),
    path('chats/<str:chat_uuid>/switch-mode/', views.switch_mode, name='switch_mode'),
    path('chat/create/', login_required(views.create_chat), name='create_chat'),
    path('chats/fetch/', views.get_messages, name='get_messages'),
    #path('messages/<int:message_id>/mark-as-read/', views.mark_as_read, name='mark_as_read'),
    
    #Authentication
    path('sign-up/', views.auth_signup, name='auth_signup'),
    path('login/', views.auth_signin, name='auth_signin'),
    path('logout/', login_required(views.auth_signout), name='auth_signout'), 

    path("oauth2callback/", views.GoogleLoginApi.as_view(), name="callback-raw"),
    path('redirect/', views.GoogleLoginRedirectApi.as_view(), name='redirect-raw'), 

    #Superuser
    path('users/', login_required(views.display_users), name='display_users'),
    path('users/<str:user_uuid>/assign-role/', login_required(views.assign_role), name='assign_role'), 
    
    path('projects/new', views.project_form, name='project_form'),
        
    #Temp
    path('temp/', login_required(views.temp), name='temp'),
]