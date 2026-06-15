from django.urls import path
from . import views

app_name = 'questions'

urlpatterns = [
    path('', views.index, name='index'),
    path('hot/', views.hot, name='hot'),
    path('tag/<str:tag_name>/', views.tag_questions, name='tag'),
    path('question/<int:pk>/', views.question_detail, name='question'),
    path('ask/', views.ask, name='ask'),
    
    # AJAX endpoints
    path('api/question/<int:pk>/like/', views.like_question_ajax, name='like_question'),
    path('api/answer/<int:pk>/like/', views.like_answer_ajax, name='like_answer'),
    path('api/answer/<int:pk>/correct/', views.mark_correct_ajax, name='mark_correct'),
    path('api/search/', views.search_ajax, name='search'),
]