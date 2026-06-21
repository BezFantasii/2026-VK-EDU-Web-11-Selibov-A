import requests
import logging
from celery import shared_task
from django.core.mail import send_mail
from django.core.cache import cache
from django.conf import settings
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta

from .models import Tag, Question, Answer, User

logger = logging.getLogger(__name__)




@shared_task(name='questions.tasks.update_popular_tags_task')
def update_popular_tags_task():
    """Пересчитывает топ-10 популярных тегов за 3 месяца"""
    try:
        three_months_ago = timezone.now() - timedelta(days=90)
        popular_tags = list(
            Tag.objects.annotate(
                question_count=Count('questions', filter=Q(questions__created_at__gte=three_months_ago))
            )
            .filter(question_count__gt=0)
            .order_by('-question_count')[:10]
            .values('id', 'name', 'question_count')
        )
        cache.set('popular_tags', popular_tags, timeout=60 * 15)
        logger.info(f'✅ Popular tags updated: {len(popular_tags)}')
        return popular_tags
    except Exception as e:
        logger.error(f'❌ Error: {e}')
        raise


@shared_task(name='questions.tasks.update_best_members_task')
def update_best_members_task():
    """Пересчитывает топ-10 лучших пользователей за неделю"""
    try:
        week_ago = timezone.now() - timedelta(days=7)
        best_members = list(
            User.objects.annotate(
                total_rating=(
                    Count('questions', filter=Q(questions__created_at__gte=week_ago)) +
                    Count('answers', filter=Q(answers__created_at__gte=week_ago))
                )
            ).order_by('-total_rating')[:10].values('id', 'username', 'total_rating')
        )
        cache.set('best_members', best_members, timeout=60 * 15)
        logger.info(f'✅ Best members updated: {len(best_members)}')
        return best_members
    except Exception as e:
        logger.error(f'❌ Error: {e}')
        raise


@shared_task(name='questions.tasks.send_centrifugo_message_task')
def send_centrifugo_message_task(channel: str, data: dict):
    """Отправляет сообщение в Centrifugo через HTTP API"""
    try:
        url = f"{settings.CENTRIFUGO_HTTP_URL}/api/publish"
        response = requests.post(
            url,
            json={"channel": channel, "data": data},
            headers={"X-API-Key": settings.CENTRIFUGO_API_KEY, "Content-Type": "application/json"},
            timeout=5
        )
        response.raise_for_status()
        logger.info(f'✅ Centrifugo message sent to {channel}')
        return response.json()
    except Exception as e:
        logger.error(f'❌ Centrifugo error: {e}')
        raise


@shared_task(name='questions.tasks.send_new_answer_email_task')
def send_new_answer_email_task(question_id: int, answer_id: int):
    """Отправляет email автору вопроса о новом ответе"""
    try:
        question = Question.objects.select_related('author').get(pk=question_id)
        answer = Answer.objects.select_related('author').get(pk=answer_id)
        
        if question.author == answer.author:
            return
        
        subject = f'Новый ответ на ваш вопрос: "{question.title}"'
        message = (
            f'Здравствуйте, {question.author.username}!\n\n'
            f'Пользователь {answer.author.username} ответил на ваш вопрос:\n'
            f'"{question.title}"\n\n'
            f'Текст ответа:\n{answer.text[:500]}\n\n'
            f'Перейти: http://localhost/question/{question.id}/'
        )
        
        if question.author.email:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[question.author.email],
                fail_silently=False,
            )
            logger.info(f'✅ Email sent to {question.author.email}')
    except Exception as e:
        logger.error(f'❌ Email error: {e}')
        raise


@shared_task(name='questions.tasks.process_new_answer_task')
def process_new_answer_task(question_id: int, answer_id: int):
    """Обработка нового ответа: Centrifugo + Email"""
    try:
        question = Question.objects.select_related('author').get(pk=question_id)
        answer = Answer.objects.select_related('author').get(pk=answer_id)
        
        # Centrifugo
        data = {
            "type": "new_answer",
            "answer": {
                "id": answer.id,
                "author": answer.author.username,
                "author_avatar": (
                    answer.author.profile.avatar.url 
                    if hasattr(answer.author, 'profile') and answer.author.profile.avatar 
                    else None
                ),
                "text": answer.text,
                "rating": answer.rating,
                "is_correct": answer.is_correct,
            }
        }
        send_centrifugo_message_task.delay(f"question_{question_id}", data)
        
        # Email
        send_new_answer_email_task.delay(question_id, answer_id)
        
        logger.info(f'✅ All tasks dispatched for answer #{answer_id}')
    except Exception as e:
        logger.error(f'❌ Error: {e}')
        raise