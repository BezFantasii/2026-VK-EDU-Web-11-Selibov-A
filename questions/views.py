from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.core.cache import cache
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Answer, Question, Tag, User, QuestionLike, AnswerLike
from .forms import AskForm, AnswerForm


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
    
    context = {
        'question': question,
        'answers': page,
        'page_obj': page,
        'answer_form': answer_form,
    }
    context.update(get_sidebar_data())
    return render(request, 'questions/detail.html', context)


@login_required
def ask(request):
    if request.method == 'POST':
        form = AskForm(request.POST, user=request.user)
        if form.is_valid():
            question = form.save()
            return redirect('question', pk=question.pk)
    else:
        form = AskForm(user=request.user)
    
    context = {'form': form}
    context.update(get_sidebar_data())
    return render(request, 'questions/ask.html', context)


# === AJAX: Поиск ===
def search_ajax(request):
    """Полнотекстовый поиск по вопросам (упрощённая версия)"""
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    # Поиск по заголовку и тексту (icontains для совместимости с MySQL/SQLite)
    # Для PostgreSQL можно использовать SearchVector для настоящего полнотекстового поиска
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
    question = get_object_or_404(Question, pk=pk)
    like, created = QuestionLike.objects.get_or_create(user=request.user, question=question)
    if not created:
        like.delete()
        question.rating -= 1
        is_liked = False
    else:
        question.rating += 1
        is_liked = True
    question.save()
    return JsonResponse({'status': 'ok', 'rating': question.rating, 'is_liked': is_liked})


@login_required
@require_POST
def like_answer_ajax(request, pk):
    answer = get_object_or_404(Answer, pk=pk)
    like, created = AnswerLike.objects.get_or_create(user=request.user, answer=answer)
    if not created:
        like.delete()
        answer.rating -= 1
        is_liked = False
    else:
        answer.rating += 1
        is_liked = True
    answer.save()
    return JsonResponse({'status': 'ok', 'rating': answer.rating, 'is_liked': is_liked})


# === AJAX: Правильный ответ ===
@login_required
@require_POST
def mark_correct_ajax(request, pk):
    answer = get_object_or_404(Answer, pk=pk)
    question = answer.question
    if question.author != request.user:
        return JsonResponse({'status': 'error', 'message': 'Только автор вопроса может выбрать правильный ответ'}, status=403)
    Answer.objects.filter(question=question).update(is_correct=False)
    answer.is_correct = True
    answer.save()
    return JsonResponse({'status': 'ok', 'answer_id': answer.id})