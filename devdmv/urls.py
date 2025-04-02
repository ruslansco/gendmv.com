from django.urls import include, path
from django.contrib.auth.decorators import login_required
from . import views

app_name = "devdmv"

urlpatterns = [
    # Home
    path('', views.index, name='index'),
    
    # Google OAuth
    path("oauth2callback/", views.GoogleLoginApi.as_view(), name="callback-raw"),
    path('redirect/', views.GoogleLoginRedirectApi.as_view(), name='redirect-raw'), 

    # Authentication
    path('auth/signup/', views.auth_signup, name='auth_signup'),
    path('auth/signin/', views.auth_signin, name='auth_signin'),
    path('auth/signout/', login_required(views.auth_signout), name='auth_signout'),
    path('auth/recover/', views.auth_recover_account, name='auth_recover_account'),
    path('auth/password-reset/<uuid:user_uuid>/<token>/', views.update_user_password, name='update_user_password'),
    path('auth/verify/<str:uidb64>/<token>/', views.auth_email_verification, name='auth_email_verification'),
    path('auth/reset-verify/<str:uidb64>/<token>/', views.auth_password_reset_verification, name='auth_password_reset_verification'),

    # Public Pages   
    path('support/', views.display_support, name='display_support'),
    path('about/', views.display_about, name='display_about'),
    path('contact/', login_required(views.display_contact), name='display_contact'),

    # User Profile
    path('users/me/', login_required(views.view_profile), name='view_profile'),
    path('users/<uuid:user_uuid>/', login_required(views.view_profile), name='view_profile'),
    path('users/me/update/', login_required(views.update_user_profile), name='update_user_profile'),
    path('users/me/social/', login_required(views.update_user_social_media_profile), name='update_user_social_media_profile'),
    path('users/me/image/', login_required(views.update_user_profile_image), name='update_user_profile_image'),
    path('users/me/verify/', login_required(views.generate_email_verification), name='generate_email_verification'),
    
    # Notifications
    path('notifications/', login_required(views.view_notifications), name='view_notifications'),
    path('notifications/update/', login_required(views.update_notification_status), name='update_notification_status'),
    
    # Chats
    path('chats/', login_required(views.view_chats), name='view_chats'),
    path('chats/<uuid:chat_uuid>/', login_required(views.display_chat), name='display_chat'),
    path('chats/<uuid:chat_uuid>/send/', login_required(views.send_message), name='send_message'),
    path('chats/<uuid:chat_uuid>/switch-mode/', login_required(views.switch_mode), name='switch_mode'),
    path('chats/create/', login_required(views.create_chat), name='create_chat'),

    # Projects
    path('apps/', login_required(views.view_projects), name='view_projects'),
    path('apps/<uuid:project_uuid>/', login_required(views.view_project), name='view_project'),
    
    # New Project
    path("apps/new/", login_required(views.create_project_start), name="create_project_start"),  # Start the process
    path("apps/<uuid:project_id>/step/<int:step>/", login_required(views.create_project_step), name="create_project_step"),
    path("apps/<uuid:project_id>/complete/", views.create_project_complete, name="create_project_complete"),

    # Admin/Superuser
    path('admin/users/', login_required(views.view_users), name='view_users'),
    path('admin/users/<uuid:user_uuid>/roles/', login_required(views.assign_role), name='assign_role'),
    path('subscriptions/', login_required(views.view_subscription), name='view_subscription'),  # Moved here
    
    # API
    path('api/v1/search-domain/', login_required(views.search_domain), name='search_domain'),
    path('api/v1/chats/fetch/', login_required(views.get_messages), name='get_messages'),
 
    #Temp
    path('temp/', login_required(views.temp), name='temp'),
    path('test/', login_required(views.view_test), name='view_test'),
]
    #path('apps/new/1', login_required(views.project_submit_step1), name='project_submit_step1'),
    #path('apps/new/2', login_required(views.project_submit_step2), name='project_submit_step3'),
    #path('apps/new/3', login_required(views.project_submit_step3), name='project_submit_step2'),
    
    # News Posts
    #path('news/', views.view_news, name='view_news'),
    #path('news/<int:year>/<int:month>/<int:day>/<slug:slug>/', views.view_news_article, name='view_news_article'),
    
    # News Category
    #ath('news/category/<str:category_name>/', views.view_news_category, name='view_news_category'),
    # API
    #path('api/search-category/', login_required(views.search_category), name='search_category'),