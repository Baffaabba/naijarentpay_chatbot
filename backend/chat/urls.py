"""
Chat app URL patterns.
"""
from django.urls import path
from . import views

urlpatterns = [
    # Sessions
    path("sessions/", views.create_session, name="create_session"),
    path("sessions/<uuid:session_id>/", views.session_detail, name="session_detail"),
    path("sessions/<uuid:session_id>/message/", views.send_message, name="send_message"),
    path("sessions/<uuid:session_id>/rate/", views.rate_session, name="rate_session"),
    path("sessions/<uuid:session_id>/close/", views.close_session, name="close_session"),
    # Offline
    path("offline/", views.offline_message, name="offline_message"),
    # Canned responses
    path("canned/", views.canned_responses, name="canned_responses"),
    # Widget config
    path("widget-config/<str:site_key>/", views.widget_config, name="widget_config"),
    # Knowledge base (admin)
    path("knowledge/upload/", views.upload_knowledge, name="upload_knowledge"),
    path("knowledge/<uuid:doc_id>/index/", views.index_knowledge, name="index_knowledge"),
    # Product search
    path("search/", views.search_products, name="search_products"),
]
