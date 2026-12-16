from django.urls import path

from . import views

urlpatterns = [
    path("",views.case_list, name="case_list"),
    path("cases/<int:pk>/", views.case_detail, name="case_detail"),
    path("cases/<int:pk>/markers/", views.case_markers, name="case_markers"),
]