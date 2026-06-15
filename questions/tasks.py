from celery import shared_task
from django.core.cache import cache
from django.core.mail import send_mail
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from .models import Question, Answer, Tag, User
import requests
from django.conf import settings

@shared_task
def update_popular_tags():
    """Пересчёт популярных тегов за последние 3 месяца"""
    three_months_ago = timezone.now() - timedelta(days=90)
    tags = Tag.objects.annotate(
        question_count=Count(
            'questions',
            filter=Q(questions__created_at__gte=three_months_ago)
        )
    ).order_by('-question_count')[:10]
    
    result = [{'id': t.id, 'name': t.name, 'count': t.question_count} for t in tags]
    cache.set('popular_tags', result, timeout=600)
    return result

@shared_task
def update_best_members():
    """Пересчёт лучших пользователей за последнюю неделю"""
    week_ago = timezone.now() - timedelta(days=7)
    
    # Пользователи с самыми популярными вопросами
    top_question_authors = User.objects.annotate(
        question_rating=Count(
            'questions',
            filter=Q(
                questions__created_at__gte=week_ago,
                questions__rating__gte=1
            )
        )
    ).order_by('-question_rating')[:5]
    
    # Пользователи с самыми популярными ответами
    top_answer_authors = User.objects.annotate(
        answer_rating=Count(
            'answers',
            filter=Q(
                answers__created_at__gte=week_ago,
                answers__rating__gte=1
            )
        )
    ).order_by('-answer_rating')[:5]
    
    #топ-10 уникальных
    all_users = list(top_question_authors) + list(top_answer_authors)
    seen = set()
    best_members = []
    for u in all_users:
        if u.id not in seen:
            seen.add(u.id)
            best_members.append({'id': u.id, 'username': u.username})
            if len(best_members) >= 10:
                break
    
    cache.set('best_members', best_members, timeout=300)
    return best_members

@shared_task
def send_new_answer_notification(question_id, answer_id):
    """Отправка email автору вопроса о новом ответе"""
    from .models import Question, Answer
    try:
        question = Question.objects.select_related('author').get(id=question_id)
        answer = Answer.objects.get(id=answer_id)
        
        if question.author and question.author.email:
            send_mail(
                subject=f'Новый ответ на ваш вопрос: {question.title}',
                message=f'Пользователь {answer.author.username} ответил на ваш вопрос.\n\nТекст ответа:\n{answer.text[:200]}...\n\nПосмотреть: {question.get_absolute_url()}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[question.author.email],
                fail_silently=True,
            )
    except Exception as e:
        print(f"Email notification failed: {e}")

@shared_task
def notify_centrifugo_question_update(question_id, answer_data):
    """Отправка сообщения в Centrifugo о новом ответе"""
    import json
    url = f"{settings.CENTRIFUGO_URL}/api/publish"
    payload = {
        "channel": f"question_{question_id}",
        "data": {
            "type": "new_answer",
            "answer": answer_data
        }
    }
    headers = {
        "X-API-Key": settings.CENTRIFUGO_API_KEY,
        "Content-Type": "application/json"
    }
    try:
        requests.post(url, json=payload, headers=headers, timeout=5)
    except Exception as e:
        print(f"Centrifugo notification failed: {e}")