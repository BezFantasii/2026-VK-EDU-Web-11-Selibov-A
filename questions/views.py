from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.core.cache import cache
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.conf import settings

from .models import Answer, Question, Tag, User, QuestionLike, AnswerLike
from .forms import AskForm, AnswerForm
from questions.utils import generate_centrifugo_token


def paginate(request, objects, per_page=5):
    paginator = Paginator(objects, per_page)
    page_num = request.GET.get('page', 1)
    return paginator.get_page(page_num)


def get_sidebar_data():
    """Получает данные для сайдбара с кэшированием и fallback в БД"""
    try:
        popular_tags = cache.get('popular_tags')
        if popular_tags is None:
            three_months_ago = timezone.now() - timedelta(days=90)
            popular_tags = list(Tag.objects.annotate(
                question_count=Count('questions', filter=Q(questions__created_at__gte=three_months_ago))
            ).order_by('-question_count')[:10].values('id', 'name', 'question_count'))
            cache.set('popular_tags', popular_tags, timeout=600)
    except Exception:
        popular_tags = list(Tag.objects.annotate(question_count=Count('questions'))
                           .order_by('-question_count')[:10].values('id', 'name', 'question_count'))
    
    try:
        best_members = cache.get('best_members')
        if best_members is None:
            week_ago = timezone.now() - timedelta(days=7)
            best_members = list(User.objects.annotate(
                total_rating=Count('questions', filter=Q(questions__created_at__gte=week_ago, questions__rating__gte=1)) + 
                            Count('answers', filter=Q(answers__created_at__gte=week_ago, answers__rating__gte=1))
            ).order_by('-total_rating')[:5].values('id', 'username'))
            cache.set('best_members', best_members, timeout=300)
    except Exception:
        best_members = list(User.objects.all()[:5].values('id', 'username'))
    
    return {'popular_tags': popular_tags, 'best_members': best_members}


def index(request):
    questions = Question.objects.new().with_optimizations()
    page = paginate(request, questions)
    context = {'questions': page, 'page_obj': page}
    context.update(get_sidebar_data())
    return render(request, 'questions/index.html', context)


def hot(request):
    questions = Question.objects.hot().with_optimizations()
    page = paginate(request, questions)
    context = {'questions': page, 'page_obj': page}
    context.update(get_sidebar_data())
    return render(request, 'questions/hot.html', context)


def tag_questions(request, tag_name):
    tag_obj = get_object_or_404(Tag, name=tag_name)
    questions = Question.objects.by_tag(tag_obj).with_optimizations()
    page = paginate(request, questions)
    context = {'questions': page, 'page_obj': page, 'tag_name': tag_name}
    context.update(get_sidebar_data())
    return render(request, 'questions/tag.html', context)


def question_detail(request, pk):
    """Детальная страница вопроса с информацией о лайках пользователя"""
    
    question = get_object_or_404(
        Question.objects.select_related('author', 'author__profile')
                        .prefetch_related('tags', 'answers__author', 'answers__author__profile'),
        pk=pk
    )
    answers = question.answers.all()
    
    answer_form = None
    if request.user.is_authenticated:
        if request.method == 'POST':
            answer_form = AnswerForm(request.POST, user=request.user, question=question)
            if answer_form.is_valid():
                answer = answer_form.save()
                total_answers = question.answers.count()
                per_page = 5
                answer_page = (total_answers - 1) // per_page + 1
                return redirect(f'{question.get_absolute_url()}?page={answer_page}#answer-{answer.id}')
        else:
            answer_form = AnswerForm(user=request.user, question=question)
    
    page = paginate(request, answers, per_page=5)
    
    # === Centrifugo: генерация токена ===
    centrifugo_token = ''
    if request.user.is_authenticated:
        centrifugo_token = generate_centrifugo_token(
            user_id=str(request.user.id),
            channels=[f'question_{pk}']
        )
    
    # === ✅ Получаем информацию о лайках пользователя ===
    user_likes = {
        'question': False,
        'answers': set()
    }
    
    if request.user.is_authenticated:
        # Проверяем, лайкнул ли пользователь вопрос
        user_likes['question'] = QuestionLike.objects.filter(
            user=request.user,
            question=question
        ).exists()
        
        # Получаем ID всех лайкнутых ответов
        liked_answers = AnswerLike.objects.filter(
            user=request.user,
            answer__question=question
        ).values_list('answer_id', flat=True)
        user_likes['answers'] = set(liked_answers)
    
    context = {
        'question': question,
        'answers': page,
        'page_obj': page,
        'answer_form': answer_form,
        'CENTRIFUGO_URL': getattr(settings, 'CENTRIFUGO_URL', 'ws://127.0.0.1:8001'),
        'CENTRIFUGO_TOKEN': centrifugo_token,
        'user_likes': user_likes,  # ← Передаём информацию о лайках
    }
    context.update(get_sidebar_data())
    return render(request, 'questions/detail.html', context)


@login_required
def ask(request):
    if request.method == 'POST':
        form = AskForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            question = form.save()
            return redirect('questions:question', pk=question.pk)
    else:
        form = AskForm(user=request.user)
    
    context = {'form': form}
    context.update(get_sidebar_data())
    return render(request, 'questions/ask.html', context)


# === AJAX: Поиск ===
def search_ajax(request):
    """Полнотекстовый поиск по вопросам"""
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    questions = Question.objects.filter(
        Q(title__icontains=query) | Q(text__icontains=query)
    ).order_by('-rating', '-created_at')[:10].values('id', 'title', 'rating')
    
    results = [
        {'id': q['id'], 'title': q['title'], 'url': f"/question/{q['id']}/"}
        for q in questions
    ]
    return JsonResponse({'results': results})


# === AJAX: Лайки ===
@login_required
@require_POST
def like_question_ajax(request, pk):
    """
    Лайк/дизлайк вопроса.
    Возвращает: {'status': 'ok', 'rating': int, 'is_liked': bool}
    """
    try:
        # Валидация входных данных
        question = get_object_or_404(Question, pk=pk)
        
        # Проверяем, лайкал ли пользователь уже
        like, created = QuestionLike.objects.get_or_create(
            user=request.user,
            question=question
        )
        
        if not created:
            # Лайк уже существует — убираем его
            like.delete()
            question.rating -= 1
            is_liked = False
            message = 'Лайк убран'
        else:
            # Лайк создан — добавляем
            question.rating += 1
            is_liked = True
            message = 'Лайк поставлен'
        
        question.save()
        
        return JsonResponse({
            'status': 'ok',
            'rating': question.rating,
            'is_liked': is_liked,
            'message': message
        })
        
    except Question.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Вопрос не найден'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Ошибка сервера: {str(e)}'
        }, status=500)


@login_required
@require_POST
def like_answer_ajax(request, pk):
    """
    Лайк/дизлайк ответа.
    Возвращает: {'status': 'ok', 'rating': int, 'is_liked': bool}
    """
    try:
        # Валидация входных данных
        answer = get_object_or_404(Answer, pk=pk)
        
        # Проверяем, лайкал ли пользователь уже
        like, created = AnswerLike.objects.get_or_create(
            user=request.user,
            answer=answer
        )
        
        if not created:
            # Лайк уже существует — убираем его
            like.delete()
            answer.rating -= 1
            is_liked = False
            message = 'Лайк убран'
        else:
            # Лайк создан — добавляем
            answer.rating += 1
            is_liked = True
            message = 'Лайк поставлен'
        
        answer.save()
        
        return JsonResponse({
            'status': 'ok',
            'rating': answer.rating,
            'is_liked': is_liked,
            'message': message
        })
        
    except Answer.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Ответ не найден'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Ошибка сервера: {str(e)}'
        }, status=500)


# === AJAX: Правильный ответ ===
@login_required
@require_POST
def mark_correct_ajax(request, pk):
    """
    Отметка правильного ответа.
    Только автор вопроса может выбирать правильный ответ.
    Возвращает: {'status': 'ok', 'answer_id': int}
    """
    try:
        # Валидация входных данных
        answer = get_object_or_404(Answer, pk=pk)
        question = answer.question
        
        # Проверка авторства
        if question.author != request.user:
            return JsonResponse({
                'status': 'error',
                'message': 'Только автор вопроса может выбрать правильный ответ'
            }, status=403)
        
        # Снимаем отметку со всех ответов
        Answer.objects.filter(question=question).update(is_correct=False)
        
        # Устанавливаем правильный ответ
        answer.is_correct = True
        answer.save()
        
        return JsonResponse({
            'status': 'ok',
            'answer_id': answer.id,
            'message': 'Ответ отмечен как правильный'
        })
        
    except Answer.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Ответ не найден'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Ошибка сервера: {str(e)}'
        }, status=500)