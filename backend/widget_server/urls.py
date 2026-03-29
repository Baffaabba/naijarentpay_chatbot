from django.urls import path
from . import views
urlpatterns = [
    path("chat.js", views.serve_widget_js, name="widget_js"),
    path("demo/", views.widget_demo, name="widget_demo"),
]
