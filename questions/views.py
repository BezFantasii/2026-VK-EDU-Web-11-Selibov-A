from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from .models import Question, Tag, User


def paginate(request, objects, per_page=5):
    paginator = Paginator(objects, per_page)
    page_num = request.GET.get('page', 1)
    return paginator.get_page(page_num)


def get_sidebar_data():
    """Данные для сайдбара"""
    return {
        'popular_tags': Tag.objects.all()[:10],
        'best_members': User.objects.all()[:5],
    }


def index(request):
    questions = Question.objects.new().select_related('author').prefetch_related('tags')
    page = paginate(request, questions)
    context = {
        'questions': page,
        'page_obj': page,
    }
    context.update(get_sidebar_data())
    return render(request, 'questions/index.html', context)


def hot(request):
    questions = Question.objects.hot().select_related('author').prefetch_related('tags')
    page = paginate(request, questions)
    context = {
        'questions': page,
        'page_obj': page,
    }
    context.update(get_sidebar_data())
    return render(request, 'questions/hot.html', context)


def tag_questions(request, tag_name):
    tag_obj = get_object_or_404(Tag, name=tag_name)
    questions = Question.objects.filter(tags=tag_obj).select_related('author').prefetch_related('tags')
    page = paginate(request, questions)
    context = {
        'questions': page,
        'page_obj': page,
        'tag_name': tag_name,
    }
    context.update(get_sidebar_data())
    return render(request, 'questions/tag.html', context)


def question_detail(request, pk):
    question = get_object_or_404(
        Question.objects.select_related('author').prefetch_related('tags', 'answers__author'),
        pk=pk
    )
    answers = question.answers.all()
    page = paginate(request, answers, per_page=5)
    context = {
        'question': question,
        'answers': page,
        'page_obj': page,
    }
    context.update(get_sidebar_data())
    return render(request, 'questions/detail.html', context)


def ask(request):
    return render(request, 'questions/ask.html', get_sidebar_data())